-- DuckDB. Run from repository root with the seven v1 files in data/raw.
-- Money stays in DECIMAL until allocating each store's fixed cost.
SET TimeZone='Asia/Kolkata';
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/raw/orders.csv',
  types={'created_at':'VARCHAR','gmv':'DECIMAL(14,2)','discount':'DECIMAL(14,2)','delivery_fee':'DECIMAL(14,2)'});
CREATE OR REPLACE TABLE customers AS FROM read_csv_auto('data/raw/customers.csv');
CREATE OR REPLACE TABLE stores AS FROM read_csv_auto('data/raw/stores.csv');
CREATE OR REPLACE TABLE riders AS FROM read_csv_auto('data/raw/riders.csv');
CREATE OR REPLACE TABLE assignments AS FROM read_csv_auto('data/raw/experiment_assignment.csv');
CREATE OR REPLACE TABLE tariffs AS FROM read_csv_auto('data/raw/cost_rider_by_hour.csv');
CREATE OR REPLACE TABLE costs AS FROM read_json_auto('data/raw/cost_sheet.json');
CREATE OR REPLACE TEMP TABLE parsed AS
SELECT o.*,s.city AS clean_city,s.night_enabled,
       CASE WHEN ends_with(created_at,'Z') THEN
         timezone('Asia/Kolkata',created_at::TIMESTAMPTZ)
       ELSE created_at::TIMESTAMP END AS ist,
       created_at[:19]::TIMESTAMP AS wall_clock
FROM raw o LEFT JOIN stores s USING(store_id);

-- A repeated key may have a different spelling and a different clock.
-- Stop if the normalized records disagree on anything substantive.
SELECT CASE WHEN count(*)>0 THEN error('Unresolved event versions') END
FROM (SELECT order_id FROM
       (SELECT DISTINCT * EXCLUDE(city,source_system,created_at,wall_clock) FROM parsed)
      GROUP BY order_id HAVING count(*)>1);
CREATE OR REPLACE TABLE events AS
SELECT * FROM parsed
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system,city,created_at)=1;

CREATE OR REPLACE TABLE credits AS
SELECT regexp_replace(order_id,'-R$','') AS original_id, order_id AS refund_id,
       customer_id, store_id, gmv AS credit, ist AS posted
FROM events WHERE NOT is_test AND status='REFUNDED';
SELECT CASE WHEN count(*)>0 THEN error('Unmatched or non-negative refund') END
FROM credits r LEFT JOIN events d ON r.original_id=d.order_id
WHERE d.order_id IS NULL OR d.status<>'DELIVERED' OR d.is_test OR r.credit>=0
   OR d.customer_id<>r.customer_id OR d.store_id<>r.store_id;

CREATE OR REPLACE TABLE calendar_bounds AS
SELECT min(ist::DATE) AS first_day,max(ist::DATE) AS last_day,
       (SELECT min(assigned_at)::DATE FROM assignments) AS launch
FROM events WHERE NOT is_test AND status IN ('DELIVERED','CANCELLED');

CREATE OR REPLACE TABLE deliveries AS
WITH d AS (
  SELECT e.* EXCLUDE(city),e.clean_city AS city,ist::DATE AS service_date,
         hour(ist) AS hr,coalesce(r.credit,0) AS refund,
         r.refund_id IS NOT NULL AS refunded,r.posted,
         a.experiment_group AS arm,c.signup_date,ist::DATE>=b.launch AS post,
         ((ist::DATE-b.first_day)//7+1)::INTEGER AS wk
  FROM events e CROSS JOIN calendar_bounds b
  LEFT JOIN credits r ON e.order_id=r.original_id
  LEFT JOIN assignments a ON a.customer_id=e.customer_id
  LEFT JOIN customers c ON c.customer_id=e.customer_id
  WHERE NOT e.is_test AND e.status='DELIVERED'
)
SELECT d.*,hr<4 AS night,
       CASE WHEN hr<4 THEN '00-04' WHEN hr<6 THEN '04-06'
            WHEN hr<12 THEN '06-12' WHEN hr<18 THEN '12-18'
            WHEN hr<22 THEN '18-22' ELSE '22-24' END AS band,
       delivered_minutes<=promised_minutes AS on_time,
       gmv-discount+refund AS net_sales
FROM d;

-- Enabled store x calendar night also captures nights with no deliveries.
CREATE OR REPLACE TABLE store_nights AS
WITH schedule AS (
  SELECT s.store_id,s.city,dt::DATE AS service_date,
         k.night_store_cost_per_store_per_night_inr AS fixed
  FROM stores s CROSS JOIN costs k CROSS JOIN calendar_bounds b,
       LATERAL generate_series(b.launch,b.last_day,INTERVAL 1 DAY) cal(dt)
  WHERE s.night_enabled
)
SELECT q.*,count(d.order_id) AS volume,
       CASE WHEN count(d.order_id)=0 THEN q.fixed ELSE 0 END AS unallocated
FROM schedule q LEFT JOIN deliveries d
 ON d.store_id=q.store_id AND d.service_date=q.service_date AND d.night
GROUP BY q.store_id,q.city,q.service_date,q.fixed;

CREATE OR REPLACE TABLE fact AS
WITH x AS (
  SELECT d.*,k.gross_margin_on_goods*net_sales+delivery_fee AS revenue,
         t.rider_cost_per_order AS rider_cost,k.packaging_cost_per_order AS packaging,
         CASE WHEN d.night THEN n.fixed/nullif(n.volume,0) ELSE 0.0 END AS store_cost
  FROM deliveries d CROSS JOIN costs k
  LEFT JOIN tariffs t ON t.hour=d.hr
  LEFT JOIN store_nights n ON d.store_id=n.store_id AND d.service_date=n.service_date
)
SELECT *,revenue-rider_cost-packaging AS variable_cm,
         revenue-rider_cost-packaging-store_cost AS cm FROM x;

-- Fail closed on dropped orders, join expansion or unallocated cost in this release.
SELECT CASE WHEN count(*)<>count(DISTINCT order_id)
   OR count(*)<>(SELECT count(*) FROM events WHERE NOT is_test AND status='DELIVERED')
   OR count(*) FILTER(WHERE city IS NULL OR arm IS NULL OR cm IS NULL OR on_time IS NULL)>0
   OR abs(sum(store_cost)-(SELECT sum(fixed) FROM store_nights))>0.01
   THEN error('Reconcile keys and empty store-nights before publishing') END FROM fact;
