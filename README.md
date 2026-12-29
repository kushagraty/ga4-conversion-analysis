# E-commerce conversion and tracking analysis

**Kushagra Tyagi** · Google Merchandise Store · November 2020 through January 2021

Where did the path to purchase break down? The December to January decline appeared mainly before checkout. Product view to cart fell from **30.32% to 19.59%** while checkout completion improved from **52.44% to 54.67%**. Check cart instrumentation, stock and promotions before prioritising a checkout redesign.

[Two-page decision brief](docs/Brief.pdf) · [BigQuery SQL](sql/BigQuery.sql) · [Experiment and interview notes](docs/Walkthrough.md) · [Data provenance](data/SOURCE.md)

![Offline dashboard with the ordered shopping funnel](docs/overview.png)

## Open the project

1. Extract the entire ZIP. Open **Dashboard.html** locally in a browser. All data is embedded. Use the month, device and first-user filters or download the current table. Device mix uses all three months.
2. For the editable Power BI report, open **powerbi/Conversion.pbip** in Power BI Desktop with PBIP and enhanced report format support. Keep both sibling folders together. Select Refresh, check the totals below and save a local copy. The import uses the embedded 45-row CSV. No private credentials or absolute source paths are needed.
3. Read **docs/Brief.pdf** for the decision, evidence and limitations. The images in docs are from the HTML dashboard.

## What counted as conversion?

| Stage | Sessions | Share of starts | Loss from previous step |
|---|---:|---:|---:|
| Session start | 354,857 | 100.00% | — |
| View item | 75,264 | 21.21% | 78.79% |
| Add to cart | 14,892 | 4.20% | 80.21% |
| Begin checkout | 5,325 | 1.50% | 64.24% |
| Purchase | 2,802 | 0.79% | 47.38% |

The SQL keeps the earliest start for each user_pseudo_id and ga_session_id pair. Each following event must occur at or after the previous stage within that pair. This permits batched events. Of the completed paths, 524 have at least one tied timestamp. Their precise order is uncertain. The event horizon can truncate sessions at either boundary. The start date defines the reporting month. No same-item constraint is imposed.

There were 4,745 sessions with any purchase (1.34%). Of these, 1,943 missed at least one required step in sequence. A returning shopper can skip product views or cart additions. Investigate alternate paths before labelling these sessions tracking failures.

## What the segments show

- Mobile completed 1,154 paths from 141,079 starts (0.82%). Desktop completed 1,587 from 205,899 (0.77%). Tablet completed 61 from 7,879 (0.77%).
- Referral had 603 completions from 62,156 starts (0.97%). Paid had 91 from 15,535 (0.59%). First-user medium maps organic to Organic, referral to Referral, (none) to Direct and cpc or ppc to Paid. Remaining values go to Other / unknown. These groups describe initial acquisition. They cannot establish session attribution or advertising return.
- January conversion was 0.702920%. Reweighting device conversion rates with November session shares gives 0.702935%. The mix contribution is negligible. Within-device changes may still reflect holidays, audience shifts or measurement differences.

## Reproduce the analysis

Use a Python 3.11 virtual environment in the project root. The supplied data is sufficient for an offline rebuild after dependency installation.

~~~sh
python -m pip install -r requirements.txt
python scripts/rebuild.py
~~~

The rebuild runs the local DuckDB SQL, edge-case fixtures and independent PyArrow replay, then regenerates the Power BI project, HTML and PDF for this fixed snapshot. Back up manual report edits first. Written interpretations and regression checks are specific to this sample.

For a cloud comparison, run **sql/BigQuery.sql** as a single GoogleSQL script in a US BigQuery query project. Check billing limits first. The script creates temporary tables only. It extracts ga_session_id with UNNEST and shares the downstream CTEs with DuckDB. Export the final results as CSV and run **python scripts/compare.py path/to/export.csv**. Investigate any differences before claiming parity.

## Validation and limits

The actual run used the public flattened export. The BigQuery script passed a dialect parse. Cloud execution remains unverified. The local analysis passed 12 checks in outputs/checks.txt plus fixture cases and independent monthly event replay. The imported CSV matches outputs/funnel.csv byte for byte.

The Power BI project has five report pages. Schema validation covered 47 metadata files and visual field references. Power BI Desktop rendering, refresh and DAX execution remain unverified. PowerQuery.txt and Measures.dax provide readable definitions. The offline dashboard was tested separately in Chromium across 45 combinations, all five views, CSV downloads, scenario selection and a 390-pixel viewport.

Optional checks require an internet connection for schema retrieval and browser installation.

~~~sh
python -m pip install playwright jsonschema referencing
python -m playwright install chromium
python scripts/test_ui.py
python scripts/validate_report.py
~~~

## File guide

- **data** contains the five-event Parquet extract, complete source inventory and provenance.
- **sql** contains the original nested query, shared session and aggregation logic and assembled BigQuery script.
- **outputs** contains the funnel, cohort, device, channel, mix, tracking audit, scenarios and checks. Rates are fractions. The pp field is an absolute percentage point increment.
- **powerbi** contains the report, model, Power Query and DAX definitions. Journey is an aggregate table. Steps and Lift are disconnected selectors.
- **scripts** contains preparation, calculations, generators and tests. The report and dashboard use aggregate results only.
