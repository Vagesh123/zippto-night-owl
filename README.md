# Zippto Night Owl

**Should Zippto keep midnight delivery and waive the fee?**  
Keep a smaller paid pilot. The 29,343 night deliveries generated ₹13.46 lakh before store costs but lost **₹7.15 lakh** once every enabled store-night was charged. The fee experiment measures the effect of a waiver. It cannot tell us what would happen if night service closed.

[Google Data Studio dashboard](https://datastudio.google.com/reporting/502d93da-29ef-4fb5-84f6-00e368e94a76/page/hRtFG) · [Streamlit drill-down](https://share.stlite.net/#https://github.com/Vagesh123/zippto-night-owl/blob/main/streamlit_app.py) · [Read the CFO memo and report](results/Night-Owl.pdf) · [See the 12 answers and SQL](results/answers.csv) · [Check the build](https://github.com/Vagesh123/zippto-night-owl/actions)

**Google Data Studio (Looker Studio)** opens on launch nights. Select City, Period, Hours and Assignment to compare rows. The headline and decision notes always describe the full launch. Each table row is a separate segment. All cities includes every city, so never add it to individual city rows. The same rule applies to overlapping periods, hours and assignments. See [the CSV generator](tools/looker.py). Run `python tools/looker.py` from the repository root to reproduce the 1,860-row upload. The Google report uses a static CSV snapshot. Replace it manually if data change.

The interactive companion runs Streamlit in the browser using Stlite. It loads the Python runtime on the first visit. No account or API key is required. Keep the full URL including the fragment after `#`. If GitHub's document preview is slow, [open the PDF directly](https://raw.githubusercontent.com/Vagesh123/zippto-night-owl/main/results/Night-Owl.pdf).

## Decisions

| Decision | Evidence | What to test |
|---|---|---|
| End the broad waiver | Free delivery added 0.0966 orders per assigned user, but cost ₹12.73 per user before fixed costs. | Test a minimum basket threshold against the paid fee. |
| Focus the next test on Bengaluru | ₹4.69 loss per order versus ₹53.49 in Gurugram and ₹54.67 in Hyderabad. | Compare paid catchments with current vs reduced coverage. |
| Confirm avoidable costs before closing | A store needs 50.1 orders per night at current unit economics. It averaged 32.7. | Monitor incremental CM, refunds, travel time, customer retention and daytime CM. |

## Explore the evidence

1. Start in **Explore**. The initial view covers midnight to 04:00 IST during study weeks 9–16. Select Mumbai, then SMUM02. Counts should change from 29,343 to 8,973 to 2,311. The export reflects the current grouping.
2. Open **Fee experiment**. Compare the two different margin estimates and the weekly effect. These are full-sample estimates so that small filter selections cannot silently change the experiment.
3. Try a cheaper shift in **Break-even** and review the validation errors in **Forecast**. Both assume a stable operating mix.
4. In **Ask the data**, try “Margin per order in Mumbai at night”, “Orders in week 16 for control” or “Q5”. This is a bounded, local language interface over computed results. It does not send data to an LLM or execute user SQL.
5. **Evidence** shows the calculation for each question.

## Source coverage

The [official v1.1 archive](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) adds the [12 questions](questions.md) to the same seven data inputs as v1. The [answer table](results/answers.csv) follows the organizer’s order. Each row contains an executable query against the prepared tables. [Validation](validation.py) recomputes all twelve answers directly from CSVs with pandas, using customer cities, the last equivalent event copy and an independent calendar bill. SQL uses store cities and allocated costs.

**Sensitivity.** The cost sheet says 22% of GMV less discounts plus fees. The main ledger treats linked credits as a reduction in merchandise. Before that adjustment, night CM is −₹21.52 versus +₹97.17 by day. After credits it is −₹24.36 versus +₹94.88. Hyderabad ranks last either way. Q06 and Q07 expose both.

**Decision test.** Open Break-even to change demand, shift cost and avoidable share. With no substitution, ending all shifts would need to save 65.3% of the fixed bill to offset lost variable contribution.

## How the numbers work

| Measure | Definition |
|---|---|
| Delivery | One unique, non-test delivered order. Refunds link back to that order. A credited order still used a rider and a package. |
| Local time | UTC timestamps ending in Z move to Asia/Kolkata. Unmarked app timestamps are IST. The service window is 00:00 inclusive to 04:00 exclusive. |
| Time periods | Monday 3 Aug through Sunday 22 Nov 2026. Launch and random assignment on 28 Sep. Study W9 is experiment W1. |
| GMV and AOV | Gross delivered basket value before credits and discounts. AOV is GMV divided by deliveries. |
| Revenue | 22% × (gross GMV − discounts + signed credits) + fees collected. |
| Contribution | Revenue less hourly rider tariff, ₹7 packaging and ₹2,300 divided by all deliveries at that store on that night. Allocation precedes dashboard filters. No daytime store cost was specified. |
| Repeat | Distinct buyers with ≥2 deliveries divided by buyers with ≥1 within the current filters. Anonymous buyer codes let the dashboard recompute this across stores and weeks. |
| Service | Delivered minutes ≤ promised minutes. A separate fixed ten-minute comparison prevents confusion between daytime and night promises. |
| Causal effect | Free minus paid using all 42,000 assignments. Use contribution before shared fixed costs for incremental fee economics. Use fully allocated CM to judge the current footprint. |

## Reproduce

Python 3.12 is used in CI. To run the app with the published results, use the following commands from the repository root.

```bash
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

To rebuild from the original contest archive, run the following in an isolated environment.

```bash
python -m pip install -r requirements-analysis.txt
python prepare.py /path/to/zippto_night_owl_v1.1.zip
python export.py
python report.py
python tests/app_check.py
```

Use `python prepare.py --official` to fetch v1.1. CI uses `--mirror` for the earlier archive. Both routes verify the SHA-256 of every input against the supplied v1.1 files before extraction. To run only the SQL after extraction, use `python run.py`. The PDF needs DejaVu Sans and DejaVu Sans Bold. Outside Linux, set `NIGHT_OWL_FONTS` to a directory containing both TTF files. Dashboard tests also require the Streamlit dependency above.

## Evidence map

| Review area | Implementation | Inspectable output |
|---|---|---|
| Data quality | [Event normalization](sql/01_fact.sql) · [Audit SQL](sql/02_audit.sql) | [Checks, treatments and SQL](results/audit.csv) |
| Unit economics | [Cost ledger and cohorts](sql/03_economics.sql) | [City and hour ledger](results/economics.csv) · [896 store-nights](results/store_nights.csv) |
| Business questions | [Twelve views](sql/04_answers.sql) | [Question, result and query](results/answers.csv) |
| Experiment | [Inference and sensitivity](inference.py) | [Intervals, p-values and balance](results/experiment.csv) |
| Demand | [Rolling validation](inference.py) | [Four-week projection](results/forecast.csv) · [Model comparison](results/backtest.csv) |
| Dashboard | [Streamlit](streamlit_app.py) · [Exporter](export.py) | [Widget tests](tests/app_check.py) · [Anonymous browser checks](tests/browser_check.py) |
| Decision and verification | [Report builder](report.py) · [Regression checks](validation.py) | [Report](results/Night-Owl.pdf) · [Method notes](METHODS.md) |

## AI disclosure

AI assisted the implementation, analysis, tests, writing and debugging. The first grouped store-night query failed in DuckDB because it mixed the fixed charge with an aggregate without grouping the charge. Explicit grouping and reconciliation to ₹20,60,800 fixed it. Independent event-level arithmetic, SQL, customer-level uncertainty checks and a fresh browser run were used to verify the result. See page 9 of the report for scope and limitations. Generated snapshots are committed by GitHub Actions.
