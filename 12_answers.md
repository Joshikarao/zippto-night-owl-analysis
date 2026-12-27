# Zippto Night Owl — 12 business answers

**Analysis window:** 28 September 2026 to 22 November 2026 (IST), unless stated otherwise.  
**Order definition:** cleaned, non-test, deduplicated, delivered orders.  
**Night:** order timestamp from 00:00 through 03:59 IST.

| # | Business question | Result |
|---|---|---|
| 1 | Delivered orders after cleaning, all 16 weeks | **316,981** |
| 2 | Net GMV by city since launch | Bengaluru **₹32,123,771.74**; Mumbai **₹29,164,027.49**; Gurugram **₹17,017,372.66**; Hyderabad **₹16,815,852.52** |
| 3 | Night share of delivered orders since launch | **16.89%** (29,343 / 173,726) |
| 4 | Average order value, night / day | **₹475.08 / ₹575.30** |
| 5 | On-time delivery, night / day | **80.31% / 66.58%** |
| 6 | Contribution margin per order, night / day | **-₹24.36 / ₹94.88** |
| 7 | City with lowest night contribution margin/order | **Hyderabad: -₹54.67** |
| 8 | Night repeat rate | **85.72%** (7,687 / 8,968 night customers) |
| 9 | Refund rate, night / day | **2.72% / 1.81%** |
| 10 | Duplicate order rows removed | **3,702** |
| 11 | Raw rows stamped in UTC | **102,224** |
| 12 | Night orders per assigned user, free delivery / control | **0.7467 / 0.6501; +14.85% lift** |

## Method notes

- The 3,702 duplicate rows are repeated `order_id` records. The paired rows were checked: core business fields and normalized IST timestamps agree. One record per `order_id` was retained, preferring the app copy where present.
- UTC timestamps (strings ending in `Z`) were converted to IST; naive timestamps were treated as IST as described by the dataset's source-system convention.
- City variants were normalized: BLR/Bangalore → Bengaluru; Bombay → Mumbai; Gurgaon → Gurugram; Hyd → Hyderabad.
- Refund rows ending in `-R` were linked to the original order ID by removing the suffix. Refund GMV was attributed to the original order's city and night/day band.
- Night fixed cost: 16 night-enabled stores × 56 calendar nights × ₹2,300 = **₹20,60,800**, including store-nights with no orders.
- Contribution margin formula: 22% × (GMV − discount − linked refund GMV) + delivery fee − rider cost − ₹7 packaging. Night contribution additionally absorbs the full night-store fixed cost.
- Experiment denominator includes all 42,000 assigned customers, including those with zero night orders. Welch two-sample t-test on per-user night-order counts: p = 1.66e-10; 95% CI for the free-delivery minus control mean difference = 0.0670 to 0.1262 night orders/user.

## Interpretation

Free delivery is associated with a **14.85% increase in night orders per assigned user**, and the difference is statistically significant. However, night contribution margin remains **negative at -₹24.36/order**, compared with **+₹94.88/order** during the day. Night AOV is lower and night refund rate is higher. The current evidence supports improving night unit economics before expanding the offer broadly.

