# AI Use & Judgement

## Where AI helped
AI assistance was used to structure the analysis workflow, draft Python/SQL, identify likely data-quality checks, explain experiment statistics, and organize the dashboard and CFO memo.

## How the output was verified
- The pipeline was run against the supplied v1.1 files.
- Duplicate order IDs were checked for agreement in key business fields and normalized IST timestamps before retaining one row.
- Refund records were linked to their original delivered order by removing the `-R` suffix from the refund `order_id`.
- Key counts, city totals, margin calculations and experiment metrics were reviewed against the cleaned output tables.
- The experiment denominator includes all assigned customers, including zero-order customers.

## Example of an AI error and correction
An early draft grouped refund rows by their refund transaction ID (`...-R`) and attempted to match those IDs directly to delivered-order IDs. That would fail to attach refunds to the original orders. The join was corrected by stripping the `-R` suffix and joining the resulting base order ID to the delivered `order_id`. The corrected pipeline links 10,005 refund rows and uses the original order's city and night/day classification.

## Human judgement
A statistically significant increase in night-order frequency does not automatically mean the experiment is profitable. The final recommendation considers contribution margin, delivery-fee revenue, fixed night-store costs, refunds and city-level differences rather than relying on order lift alone.
