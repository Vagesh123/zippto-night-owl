# How to verify the analysis

The question has two different decisions. The store footprint determines the nightly bill. The waiver changes a customer's delivery price. Reading the two together is useful, but only the second was randomized.

## 1. Check the clock before grouping orders

Two channels record the same local event differently. A terminal value ending in `Z` is a UTC instant. An app value without an offset is local wall time. For example, 18:45 UTC on Monday is 00:15 IST on Tuesday. Reading the first clock as local would move a delivery out of the Tuesday night window. Adding 5½ hours to both channels would move valid app rows a second time.

Use [the normalization step](sql/01_fact.sql) and [the audit results](results/audit.csv). After normalizing, duplicate versions of a key must agree in timestamp, identity, economics, status and service times before one is retained. For a duplicate that differs only in display fields, the app record sorts first. The number of retained legacy records therefore depends on the tie-breaker. **Revenue and delivery counts must not depend on it.**

To examine a small example after loading the fact table, run the following inside DuckDB.

```sql
SELECT order_id, source_system, created_at, ist, city, clean_city
FROM parsed
WHERE order_id IN (
  SELECT order_id FROM parsed
  GROUP BY 1 HAVING count(DISTINCT source_system)>1
  ORDER BY 1 LIMIT 3
)
ORDER BY order_id, source_system;
```

Of the 316,981 delivered orders, 6,715 would be false night orders and 8,769 true nights would be missed if the original clock text were grouped directly under the canonical tie-breaker. The net difference conceals thousands of errors in both directions.

## 2. Trace ₹46.32 of loss to one order

```sql
SELECT order_id, store_id, ist, gmv, discount, refund, posted, delivery_fee,
       revenue, rider_cost, packaging, store_cost, cm
FROM fact WHERE order_id = 'O0168340';
```

| Step | Calculation | Result |
|---|---|---:|
| Discounted merchandise after refund | ₹412.34 − ₹61.85 − ₹136.07 | ₹214.42 |
| Platform revenue | 22% × ₹214.42 + ₹25 collected fee | ₹72.1724 |
| Before fixed charge | ₹72.1724 − ₹58 − ₹7 | ₹7.1724 |
| Allocated charge | ₹2,300 / 43 at the same store on that date | ₹53.4884 |
| Contribution | Variable contribution less that charge | **−₹46.32** |

The refund's negative GMV has already reversed part of the sale. The rider and package were consumed once. Preserve the fee in the record because the credit has no fee reversal. No refund row creates a new delivery. If a credit were an actual cash compensation paid entirely by Zippto instead of a merchandise reversal, Finance would need to supply who bears the cost.

The 16 enabled stores ran for 56 nights. Joining the schedule to deliveries prevents a silent reduction of overhead when service has no demand. No such night occurred here. If it occurred in a future release the current build would halt before publishing so that the idle charge could stay visible at footprint level.

## 3. Check the causal claim

- **Randomization unit** is a customer. Control has 20,902 assignments and free has 21,098. The 50/50 count test uses the two-sided normal approximation to the binomial. A p-value of 0.339 gives no strong mismatch signal. It cannot prove the assignment was random.
- **Exposure** is the assigned offer, regardless of buying. Conversion is any night delivery. Frequency is night orders per assigned user. Dropping zeroes would condition on a behavior the offer itself can change.
- **Inference** uses independent, customer-level outcomes. For a mean, the variance of a between-arm difference is the sum of the two within-arm sample variances divided by their respective arm sizes. The 95% interval uses 1.96 standard errors. Small p-values are reported as less than 0.001.
- **Ratios** such as AOV are total buyer GMV divided by total deliveries. For each customer let Y be their GMV, N their order count and r the arm ratio. Use (Y − r × N) / mean(N) for the customer influence value. This preserves correlation among orders. AOV still describes a potentially different basket mix in each arm.
- **Margin** before fixed costs is the preferred incremental outcome. The −₹12.73 estimate has a 95% interval of −₹14.35 to −₹11.12. Fully allocated CM differs by −₹19.43 per user. Its interval conditions on the shared observed cost allocation. The total store bill remains the same while the same locations stay open.
- **Robustness** uses pre-launch orders, gross spend, tenure and city. The adjusted variable contribution change is −₹12.73. City and tenure are pre-treatment measures. Variables observed after assignment are excluded from adjustment.
- **Novelty** uses one paired contrast per user. Subtract their mean weekly orders in weeks 1–2 from their mean in weeks 7–8. Compare those changes by assignment. The time gap shrank by 0.0222 orders per user per week. Weekly tests are exploratory and share customers.
- **What could still be wrong** includes shared rider capacity, incomplete late refunds, multiple outcomes, spillovers across users and a short observation window. No group was denied access to night service. A catchment or store-level service test is needed to estimate the effect of opening.

## 4. Challenge the growth story

The 85.72% repeat rate is conditional on ever buying at night. It does not imply that 85.72% of eligible customers formed a new habit. Compare daytime behavior before and after launch using [the two daytime contrasts](inference.py). The association between night adoption and the change in day orders was −0.053, with a 95% interval from −0.114 to +0.008.

To reduce overlap, classify early adopters using only night activity in launch weeks 1–4. Compare daytime purchases in launch weeks 5–8 with half of the eight-week pre-period count. The difference in changes is −0.003 (95% interval −0.043 to +0.037). This remains an association. The randomized waiver's impact on day orders is also uncertain.

## 5. Test the forecast and the dashboard

The [forecast](results/forecast.csv) starts just after the last observed Sunday. The last-week baseline, three-week mean and expanding mean were each fit using only earlier observations. Four rolling one-step errors selected the simplest model. The last four weeks were also predicted as one block from the first four. Reusing a tiny history for selection and scoring makes the error estimate optimistic. A different price or store policy requires a new forecast.

A practical check is to select launch W9–16, night, all cities and both groups in [Streamlit](https://share.stlite.net/#https://github.com/Vagesh123/zippto-night-owl/blob/main/streamlit_app.py). Match order count, gross basket value, AOV and margin with the launch / All / 00-04 row of [economics.csv](results/economics.csv). Select one store and change assignment. The store charge per delivery should still reflect all of that store's deliveries on its service date.

## 6. Known limits

The [official questions](questions.md) define GMV after refunds for Q02 and gross GMV for Q04 and Q09. For Q06 and Q07 the main ledger reduces merchandise by credits. The alternative omits credits, so it adds back 22% of the positive refunded amount. Neither convention reverses the decision. There are no idle nights in this release. The SQL calculates Q06 and Q07 from the complete calendar bill even when volume is zero on a shift. A future idle shift would trigger an allocation review before publishing the detailed dashboard. Item mix and promo funding cannot be estimated from these inputs.
