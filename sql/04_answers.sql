-- Analytical questions derived from the project brief. The v1 archive has no question sheet.
-- Each view is directly queryable and exported in the answer table.
-- Q01 | How much launch demand came at night?
CREATE OR REPLACE VIEW q01 AS
SELECT count(*) AS orders,(SELECT count(*) FROM fact WHERE post) AS launch_orders,
       100.0*count(*)/(SELECT count(*) FROM fact WHERE post) AS share_pct,
       sum(gmv) AS gmv,avg(gmv) AS aov FROM fact WHERE night;

-- Q02 | What did each delivery contribute?
CREATE OR REPLACE VIEW q02 AS
SELECT CASE WHEN night THEN 'Night' ELSE 'Day' END AS window_name,
       avg(variable_cm) AS variable_cm,avg(store_cost) AS overhead,
       avg(cm) AS cm_per_order,sum(cm) AS contribution
FROM fact WHERE post GROUP BY 1 ORDER BY 1 DESC;

-- Q03 | Which cities came closest to break-even?
CREATE OR REPLACE VIEW q03 AS
SELECT city,count(*) AS orders,avg(cm) AS cm_per_order,sum(cm) AS contribution
FROM fact WHERE night GROUP BY 1 ORDER BY cm_per_order DESC;

-- Q04 | What nightly volume covers a store?
CREATE OR REPLACE VIEW q04 AS
SELECT count(*)*1.0/(SELECT count(*) FROM store_nights) AS observed,
       (SELECT avg(fixed) FROM store_nights)/avg(variable_cm) AS required,
       100*((SELECT sum(fixed) FROM store_nights)/sum(variable_cm)-1) AS growth_pct
FROM fact WHERE night;

-- Q05 | How often did stores break even?
CREATE OR REPLACE VIEW q05 AS
WITH s AS (SELECT store_id,service_date,city,sum(cm) AS cm FROM fact WHERE night GROUP BY 1,2,3)
SELECT count(*) AS nights,count(*) FILTER(WHERE cm>=0) AS covered,
       count(*) FILTER(WHERE cm>=0 AND city='Bengaluru') AS covered_bengaluru,
       (SELECT count(*) FROM (SELECT store_id FROM s GROUP BY 1 HAVING sum(cm)>=0)) AS profitable_stores FROM s;

-- Q06 | Which hours drove demand?
CREATE OR REPLACE VIEW q06 AS
SELECT hr,count(*) AS orders,avg(cm) AS cm_per_order,100*avg(on_time::INT) AS on_time_pct
FROM fact WHERE night GROUP BY 1 ORDER BY hr;

-- Q07 | How often did buyers return at night?
CREATE OR REPLACE VIEW q07 AS
SELECT sum(converted) AS buyers,count(*) FILTER(WHERE freq>=2) AS repeat_buyers,
       100.0*count(*) FILTER(WHERE freq>=2)/sum(converted) AS repeat_pct FROM outcomes;

-- Q08 | Did deliveries meet the promise?
CREATE OR REPLACE VIEW q08 AS
SELECT promised_minutes,100*avg(on_time::INT) AS on_time_pct,
       100*avg((delivered_minutes<=10)::INT) AS within_ten_pct,avg(delivered_minutes) AS minutes
FROM fact WHERE post GROUP BY 1 ORDER BY 1 DESC;

-- Q09 | What did refunds and promos cost?
CREATE OR REPLACE VIEW q09 AS
SELECT sum(refunded::INT) AS refunded_orders,-sum(refund) AS credits,
       sum((discount>0)::INT) AS discounted_orders,sum(discount) AS discounts,
       sum(-refund+discount)*(SELECT gross_margin_on_goods FROM costs) AS lost_revenue
FROM fact WHERE night;

-- Q10 | How did the fee change buying and margin?
CREATE OR REPLACE VIEW q10 AS
SELECT arm,count(*) AS assigned,100*avg(converted) AS conversion_pct,avg(freq) AS orders_per_user,
       sum(spend)/sum(freq) AS aov,avg(variable_profit) AS variable_per_user,avg(profit) AS full_per_user
FROM outcomes GROUP BY 1 ORDER BY 1;

-- Q11 | Did the frequency lift last?
CREATE OR REPLACE VIEW q11 AS
SELECT arm,avg(early)/2 AS first_two,avg(late)/2 AS last_two FROM outcomes GROUP BY 1 ORDER BY 1;

-- Q12 | Did night buyers also order more by day?
CREATE OR REPLACE VIEW q12 AS
SELECT converted,count(*) AS users,avg(baseline) AS before,avg(daytime) AS after_launch,
       avg(daytime-baseline) AS change FROM outcomes GROUP BY 1 ORDER BY 1;
