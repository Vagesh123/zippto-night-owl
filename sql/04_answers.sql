-- Official v1.1 order and definitions in questions.md. Amounts in INR.
-- Q01 | Delivered orders after cleaning across all 16 weeks
CREATE OR REPLACE VIEW q01 AS
SELECT count(*) AS delivered FROM fact;

-- Q02 | Net GMV by city since launch, ranked
CREATE OR REPLACE VIEW q02 AS
SELECT rank() OVER (ORDER BY sum(gmv+refund) DESC) AS position,
       city,sum(gmv+refund) AS net_gmv
FROM fact WHERE post GROUP BY city ORDER BY position;

-- Q03 | Night share of launch deliveries
CREATE OR REPLACE VIEW q03 AS
SELECT count(*) FILTER(WHERE night) AS nights,count(*) AS deliveries,
       100*avg(night::INT) AS night_pct FROM fact WHERE post;

-- Q04 | Gross AOV by service window since launch
CREATE OR REPLACE VIEW q04 AS
SELECT CASE WHEN night THEN 'Night' ELSE 'Day' END AS period,avg(gmv) AS aov
FROM fact WHERE post GROUP BY 1 ORDER BY 1 DESC;

-- Q05 | On-time percentage against each promise since launch
CREATE OR REPLACE VIEW q05 AS
SELECT CASE WHEN night THEN 'Night' ELSE 'Day' END AS period,
       100*avg((delivered_minutes<=promised_minutes)::INT) AS on_time_pct
FROM fact WHERE post GROUP BY 1 ORDER BY 1 DESC;

-- Q06 | Contribution per delivery including all scheduled nights
CREATE OR REPLACE VIEW q06 AS
WITH bills AS (SELECT sum(fixed) AS total FROM store_nights)
SELECT CASE WHEN night THEN 'Night' ELSE 'Day' END AS period,
       (sum(variable_cm)-IF(night,max(total),0))/count(*) AS cm_per_order,
       (sum(variable_cm-0.22*refund)-IF(night,max(total),0))/count(*) AS before_refunds
FROM fact CROSS JOIN bills WHERE post GROUP BY night ORDER BY night DESC;

-- Q07 | Lowest night contribution per delivery since launch
CREATE OR REPLACE VIEW q07 AS
WITH bills AS (SELECT city,sum(fixed) AS bill FROM store_nights GROUP BY city)
SELECT city,(sum(variable_cm)-max(bill))/count(*) AS cm_per_order,
       (sum(variable_cm-0.22*refund)-max(bill))/count(*) AS before_refunds
FROM fact JOIN bills USING(city) WHERE post AND night GROUP BY city
ORDER BY cm_per_order LIMIT 1;

-- Q08 | Night buyers who ordered at least twice since launch
CREATE OR REPLACE VIEW q08 AS
SELECT count(*) AS buyers,count(*) FILTER(WHERE freq>=2) AS repeat_buyers,
       100*avg((freq>=2)::INT) AS repeat_pct FROM outcomes WHERE freq>0;

-- Q09 | Refunds as a percentage of gross GMV since launch
CREATE OR REPLACE VIEW q09 AS
SELECT CASE WHEN night THEN 'Night' ELSE 'Day' END AS period,
       -100.0*sum(refund)/sum(gmv) AS refund_pct
FROM fact WHERE post GROUP BY 1 ORDER BY 1 DESC;

-- Q10 | Duplicate rows removed across the raw ledger
CREATE OR REPLACE VIEW q10 AS
SELECT count(*)-count(DISTINCT order_id) AS duplicates FROM raw;

-- Q11 | UTC timestamps across all raw rows
CREATE OR REPLACE VIEW q11 AS
SELECT count(*) AS utc_rows FROM raw WHERE ends_with(created_at,'Z');

-- Q12 | Night orders per assigned user and relative lift
CREATE OR REPLACE VIEW q12 AS
WITH rates AS (
 SELECT avg(freq) FILTER(WHERE arm='free_delivery') AS free_delivery,
        avg(freq) FILTER(WHERE arm='control') AS control FROM outcomes
)
SELECT *,100*(free_delivery/control-1) AS lift_pct FROM rates;
