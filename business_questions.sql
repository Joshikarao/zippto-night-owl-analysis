
-- Zippto Night Owl SQL answer queries (DuckDB)
-- Run src_analysis.py first. It creates the cleaned CSVs under results/.
CREATE OR REPLACE VIEW delivered_all AS
SELECT * FROM read_csv_auto('results/cleaned_delivered_all_weeks.csv', header=true);
CREATE OR REPLACE VIEW delivered_since AS
SELECT * FROM read_csv_auto('results/cleaned_delivered_since_launch.csv', header=true);
CREATE OR REPLACE VIEW linked_refunds AS
SELECT * FROM read_csv_auto('results/linked_refunds_since_launch.csv', header=true);
CREATE OR REPLACE VIEW assignments AS
SELECT * FROM read_csv_auto('data/raw/experiment_assignment.csv', header=true);
CREATE OR REPLACE VIEW raw_orders AS
SELECT * FROM read_csv_auto('data/raw/orders.csv', header=true);

-- Q1. Cleaned delivered orders, all 16 weeks.
SELECT COUNT(*) AS delivered_orders FROM delivered_all;

-- Q2. Net GMV by city since launch (refunds joined to original order).
WITH refunds AS (
  SELECT city_clean_order AS city, SUM(-gmv_refund) AS refunded_gmv
  FROM linked_refunds GROUP BY 1
)
SELECT d.city_clean AS city,
       SUM(d.gmv) - COALESCE(MAX(r.refunded_gmv), 0) AS net_gmv_inr
FROM delivered_since d
LEFT JOIN refunds r ON r.city = d.city_clean
GROUP BY 1 ORDER BY net_gmv_inr DESC;

-- Q3. Night-order share of delivered orders since launch.
SELECT 100.0 * COUNT(*) FILTER (WHERE is_night) / COUNT(*) AS night_order_share_pct
FROM delivered_since;

-- Q4. Average GMV per order, night vs day.
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       AVG(gmv) AS average_order_value_inr
FROM delivered_since GROUP BY 1;

-- Q5. On-time percentage, night vs day.
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_pct
FROM delivered_since GROUP BY 1;

-- Q6. Contribution margin/order.
-- Formula: 22% * (GMV - discount - linked refunds) + delivery fee
--          - rider cost - packaging. Night also absorbs all night-enabled
--          store-night fixed costs, including store-nights with zero orders.
WITH night_cost AS (
  SELECT COUNT(*) * 56 * 2300.0 AS total_fixed_cost
  FROM read_csv_auto('data/raw/stores.csv', header=true)
  WHERE night_enabled = TRUE
),
period_totals AS (
  SELECT is_night,
         SUM(0.22 * (gmv - discount - refund_gmv) + delivery_fee - rider_cost - 7.0) AS variable_contribution,
         COUNT(*) AS order_count
  FROM delivered_since GROUP BY 1
)
SELECT CASE WHEN p.is_night THEN 'Night' ELSE 'Day' END AS period,
       (p.variable_contribution - CASE WHEN p.is_night THEN n.total_fixed_cost ELSE 0 END)
        / p.order_count AS contribution_margin_per_order_inr
FROM period_totals p CROSS JOIN night_cost n;

-- Q7. City with the lowest night contribution margin/order.
-- City-specific fixed cost = enabled stores in city * 56 nights * INR 2,300.
WITH city_variable AS (
  SELECT city_clean AS city,
         COUNT(*) AS night_orders,
         SUM(0.22 * (gmv - discount - refund_gmv) + delivery_fee - rider_cost - 7.0) AS variable_contribution
  FROM delivered_since WHERE is_night GROUP BY 1
),
city_fixed AS (
  SELECT city, COUNT(*) * 56 * 2300.0 AS fixed_cost
  FROM read_csv_auto('data/raw/stores.csv', header=true)
  WHERE night_enabled = TRUE GROUP BY 1
)
SELECT v.city,
       (v.variable_contribution - f.fixed_cost) / v.night_orders AS cm_per_night_order_inr
FROM city_variable v JOIN city_fixed f USING(city)
ORDER BY cm_per_night_order_inr ASC LIMIT 1;

-- Q8. Night repeat rate.
WITH customer_nights AS (
  SELECT customer_id, COUNT(*) AS night_order_count
  FROM delivered_since WHERE is_night GROUP BY 1
)
SELECT 100.0 * COUNT(*) FILTER (WHERE night_order_count >= 2) / COUNT(*) AS night_repeat_rate_pct
FROM customer_nights;

-- Q9. Refund rate by night/day. Refunds are attributed to the original order's band.
WITH refund_rates AS (
  SELECT is_night_order AS is_night, SUM(-gmv_refund) AS refunded_gmv
  FROM linked_refunds GROUP BY 1
),
gmv_totals AS (
  SELECT is_night, SUM(gmv) AS gmv FROM delivered_since GROUP BY 1
)
SELECT CASE WHEN g.is_night THEN 'Night' ELSE 'Day' END AS period,
       100.0 * COALESCE(r.refunded_gmv, 0) / g.gmv AS refund_rate_pct
FROM gmv_totals g LEFT JOIN refund_rates r USING(is_night);

-- Q10. Number of duplicate order rows removed (raw rows minus distinct order IDs).
SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_rows_removed
FROM raw_orders;

-- Q11. Raw rows with UTC timestamps (Z suffix).
SELECT COUNT(*) AS raw_utc_rows
FROM raw_orders WHERE ends_with(created_at, 'Z');

-- Q12. Night orders per assigned user and percentage lift.
-- All assigned customers remain in denominator, including zero-night-order users.
WITH night_counts AS (
  SELECT customer_id, COUNT(*) AS night_orders
  FROM delivered_since WHERE is_night GROUP BY 1
),
per_user AS (
  SELECT a.customer_id, a.experiment_group,
         COALESCE(n.night_orders, 0) AS night_orders
  FROM assignments a LEFT JOIN night_counts n USING(customer_id)
),
group_means AS (
  SELECT experiment_group, COUNT(*) AS assigned_users,
         SUM(night_orders) AS night_orders,
         AVG(night_orders) AS night_orders_per_user
  FROM per_user GROUP BY 1
)
SELECT *,
       100.0 * (
         MAX(CASE WHEN experiment_group='free_delivery' THEN night_orders_per_user END) OVER ()
         / MAX(CASE WHEN experiment_group='control' THEN night_orders_per_user END) OVER () - 1
       ) AS lift_pct
FROM group_means;
