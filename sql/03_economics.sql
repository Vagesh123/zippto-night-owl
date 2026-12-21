-- All six bands, both the 16-week view and a like-for-like post-launch comparison.
CREATE OR REPLACE VIEW economics AS
WITH windows AS (
  SELECT 'All' AS period, * FROM fact
  UNION ALL SELECT 'Launch' AS period, * FROM fact WHERE post
)
SELECT period,coalesce(city,'All') AS market,coalesce(band,'All') AS hours,
 count(*) AS orders,sum(gmv) AS gmv,sum(discount) AS discounts,-sum(refund) AS refunds,
 sum(net_sales) AS net_sales,sum(delivery_fee) AS fees,sum(revenue) AS net_revenue,
 sum(rider_cost) AS riders,sum(packaging) AS packs,sum(store_cost) AS fixed,
 sum(variable_cm) AS before_stores,sum(cm) AS contribution,avg(cm) AS cm_per_order,
 avg(gmv) AS aov,avg(on_time::INT) AS on_time_rate,
 count(DISTINCT customer_id) AS buyers
FROM windows GROUP BY GROUPING SETS ((period,city,band),(period,band),(period,city),(period));
SELECT market,hours,orders,round(cm_per_order,3) AS cm FROM economics
 WHERE period='Launch' ORDER BY market,hours;

-- All assigned customers, with no-purchase outcomes set to zero.
CREATE OR REPLACE TABLE outcomes AS
SELECT a.customer_id,a.experiment_group AS arm,c.city,
       a.assigned_at::DATE-c.signup_date::DATE AS tenure,
       count(f.order_id) FILTER(WHERE NOT post) AS baseline,
       coalesce(sum(gmv) FILTER(WHERE NOT post),0) AS baseline_spend,
       count(f.order_id) FILTER(WHERE post AND NOT night) AS daytime,
       count(f.order_id) FILTER(WHERE NOT night AND wk>=13) AS late_daytime,
       count(f.order_id) FILTER(WHERE night) AS freq,
       (count(f.order_id) FILTER(WHERE night)>0)::INT AS converted,
       coalesce(sum(gmv) FILTER(WHERE night),0) AS spend,
       coalesce(sum(cm) FILTER(WHERE night),0) AS profit,
       coalesce(sum(variable_cm) FILTER(WHERE night),0) AS variable_profit,
       count(f.order_id) FILTER(WHERE night AND wk<=10) AS early,
       count(f.order_id) FILTER(WHERE night AND wk>=15) AS late,
       count(f.order_id) FILTER(WHERE night AND wk<=12) AS adopted
FROM assignments a JOIN customers c USING(customer_id)
LEFT JOIN fact f USING(customer_id)
GROUP BY a.customer_id,a.experiment_group,c.city,a.assigned_at,c.signup_date;
SELECT arm,count(*) AS assigned,sum(converted),sum(freq),avg(freq),avg(profit),
   sum(spend)/sum(freq) AS aov,sum(profit)/sum(freq) AS cm_per_order,
   avg(variable_profit) AS pre_fixed_cm
FROM outcomes GROUP BY 1;
