# Analyst walkthrough

## Five-minute demo

1. Open Dashboard.html and compare the full path with all purchase sessions. There were 354,970 start events. Deduplicating the user and session pair leaves 354,857 starts. A session ID alone can be shared by different users.
2. Select December and January in turn. View to cart fell 10.73 percentage points. Check whether the add_to_cart tag still fires for quick add, product pages and mobile variants. Compare daily tag counts with back-end cart updates before attributing this to shoppers.
3. Reset and open Segments. Compare referral with paid using starts as the denominator. Repeat on mobile. Avoid a spend recommendation without costs, campaign context and a comparable audience.
4. Open Device mix. For each device multiply its current full-path conversion rate by its November share of starts. Sum over devices. Within-device effect equals this standardised rate less November conversion. Mix effect equals observed less standardised. Multiply by 100 to express differences in percentage points. The two components sum to the observed change versus November.
5. Open Tracking audit and then Checkout test. Select +2 pp. At constant traffic, this gives 106.5 expected extra orders and $7,550.42 modelled gross revenue across the sample window.

## Audit logic

There are 5,692 purchase events in the extract. Of these, 113 lack a matching start. The remaining 5,579 occur in 4,745 distinct started sessions. The purchase audit includes all purchase events in those sessions, regardless of path completion.

- 886 events have missing or masked IDs. The exact excluded strings are in sql/sessions.sql.
- 332 events repeat a usable transaction ID after its first occurrence. IDs are ranked globally across keyed purchases by timestamp, user, session and revenue before restricting the audit to started sessions. Check retry behaviour, duplicate tag firing and obfuscation before assuming duplicate charges.
- Three events have no begin_checkout at or before the purchase in their session. Compare payment redirects and server-side purchase events with client tags. These flags can overlap.
- The priced subset requires a first occurrence, a usable ID, a non-null USD value and a purchase at or after funnel completion. This counts orders. One session can have several orders. Zero values are retained. Masking and excluded identifiers can bias the estimate.

## Scenario assumptions

Average order value equals $196,949 divided by 2,778 priced orders. Multiply eligible checkouts by the absolute lift divided by 100 and cap at the remaining 2,523 incomplete checkouts. Multiply expected incremental orders by unrounded order value. At +1 pp, 53.25 expected orders imply $3,775.21. This assumes one order per incremental completion, constant volume and stable order value. Refunds, margins and implementation costs are outside scope.

## Proposed A/B test

**Hypothesis.** Removing optional checkout fields increases the probability of completing a purchase within 24 hours without materially lowering average order value.

**Eligibility and assignment.** Enrol each identifiable shopper once at the first eligible checkout. Exclude staff, test accounts and bots before randomisation. Persist a 50/50 shopper-level allocation across visits. Keep pricing, shipping, promotions and payment methods constant. Log exposure, assignment, order ID, purchase value and payment errors.

**Decision.** Analyse every assigned shopper in the original arm. Compare the share purchasing within 24 hours using a two-sided 95% confidence interval. Pre-register the minimum worthwhile effect, sample size, end date and acceptable AOV decline with the business. Review revenue per assigned shopper, payment failures and allocation balance. Use shopper-level resampling for the AOV ratio. Ship only if the primary lift is positive with statistical support, the business threshold is met and the AOV lower confidence bound clears the agreed non-inferiority limit.

**Feasibility.** Using 52.62% as an illustrative baseline and a two-point absolute effect, a standard two-proportion approximation at 5% two-sided significance and 80% power needs about 9,800 shoppers per arm. Estimate the actual baseline from live eligible users and separately power the AOV guardrail. This sample has only 5,325 qualifying checkout sessions. It cannot establish a treatment effect. Allow a full 24-hour outcome window after enrolment closes.

## Power BI acceptance checks

- Refresh Conversion.pbip in Power BI Desktop. Confirm 354,857 starts, 2,802 complete paths and 52.62% completion on the first page.
- Choose mobile and confirm 141,079 starts. Clear the filter. On the mix page, verify the January mix effect rounds to -0.000015 pp.
- On the audit page confirm 5,579 purchase hits and 332 repeated IDs. On the last page select a single lift. The default for no selection or multiple selections is 1 pp.
- The Journey import is a snapshot. Refresh reads its embedded CSV. To update the snapshot, regenerate the model from the reviewed aggregate output. Keep original report edits in a separate copy.

## Resume wording supported by this package

- Analysed 354,857 GA4 sessions with SQL and built a five-stage funnel by device and first-user acquisition group. Wrote a BigQuery version using CTEs and UNNEST.
- Identified 1,943 purchase sessions outside the full path and flagged 332 repeated transaction-ID occurrences for review.
- Standardised conversion using November device shares and measured a 10.73 percentage point decline in view-to-cart progression from December to January.
- Built an editable Power BI project and modelled a $3,775 gross revenue opportunity at a one-point checkout lift. Proposed a shopper-level experiment with average order value as a guardrail.

The observed results came from DuckDB on the flattened GA4 sample. Confirm native Power BI behaviour and the BigQuery export separately before describing those executions in an interview.
