-- Apply after 01_fact.sql
SELECT status,count(*) AS source_rows,count(DISTINCT order_id) AS keys,
  count(*)-count(DISTINCT order_id) AS excess,
  count(DISTINCT order_id) FILTER(WHERE is_test) AS qa_keys
FROM raw GROUP BY ROLLUP(status);
SELECT count(*) AS n,count(*)-count(DISTINCT raw) AS exact_excess FROM raw;
SELECT city,clean_city,count(*) AS changes FROM parsed
 WHERE city<>clean_city GROUP BY ALL ORDER BY 2,1;
SELECT source_system,ends_with(created_at,'Z') AS z,count(*) AS n,
 count(*) FILTER(WHERE (hour(ist)<4)<>(hour(wall_clock)<4)) AS band_switches
 FROM parsed GROUP BY ALL;
SELECT count(*) FILTER(WHERE source_system='legacy_pos') AS utc,
 count(*) FILTER(WHERE hour(wall_clock)<4 AND NOT night) AS false_nights,
 count(*) FILTER(WHERE hour(wall_clock)>=4 AND night) AS missed_nights,
 count(*) FILTER(WHERE date_trunc('week',wall_clock)<>date_trunc('week',ist)) AS wrong_week,
 count(*) FILTER(WHERE posted IS NOT NULL AND (hour(posted)<4)<>night) AS misattributed_refunds,
 count(*) FILTER(WHERE posted::DATE>(SELECT last_day FROM calendar_bounds)) AS late_refunds,
 count(*) FILTER(WHERE net_sales<0) AS credits_exceed_discounted_value,
 count(*) FILTER(WHERE night AND NOT post) AS prelaunch_nights
 FROM fact;
SELECT count(*) AS scheduled,sum(volume) AS orders,sum(fixed) AS overhead,
 sum(unallocated) AS idle_cost,min(volume) AS min_volume FROM store_nights;
SELECT f.city,count(*) AS n,
 count(*) FILTER(WHERE r.city IS DISTINCT FROM f.city) AS wrong_rider_city,
 count(*) FILTER(WHERE c.city IS DISTINCT FROM f.city) AS wrong_customer_city,
 count(*) FILTER(WHERE signup_date>service_date) AS before_signup
 FROM fact f LEFT JOIN riders r USING(rider_id)
 LEFT JOIN (SELECT customer_id,city FROM customers) c USING(customer_id) GROUP BY 1;
SELECT arm,count(*) AS n,count(*) FILTER(WHERE delivery_fee<>
  CASE WHEN NOT night THEN 15 WHEN arm='control' THEN 25 ELSE 0 END) AS wrong_fee
 FROM fact GROUP BY 1;
