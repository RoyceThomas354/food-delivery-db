-- ============================================================
-- Analysis queries (16). Run all with:  python run_queries.py
-- Each query starts with a line "-- Qn: title".
-- ============================================================

-- Q1: Total orders, delivered orders and cancelled orders
SELECT COUNT(*)                                            AS total_orders,
       SUM(CASE WHEN status = 'DELIVERED' THEN 1 ELSE 0 END) AS delivered,
       SUM(CASE WHEN status = 'CANCELLED' THEN 1 ELSE 0 END) AS cancelled
FROM orders;

-- Q2: Peak hours - number of orders in each hour of the day
SELECT CAST(strftime('%H', placed_at) AS INTEGER) AS hour_of_day,
       COUNT(*)                                 AS orders
FROM orders
GROUP BY hour_of_day
ORDER BY orders DESC;

-- Q3: Orders on weekdays vs weekends (average per day)
SELECT CASE WHEN strftime('%w', placed_at) IN ('0','6') THEN 'Weekend' ELSE 'Weekday' END AS day_type,
       COUNT(*)                                                  AS orders,
       COUNT(DISTINCT date(placed_at))                           AS days,
       ROUND(COUNT(*) * 1.0 / COUNT(DISTINCT date(placed_at)), 1) AS orders_per_day
FROM orders
GROUP BY day_type;

-- Q4: Average delivery time in minutes (delivered orders only)
SELECT ROUND(AVG((julianday(delivered_at) - julianday(placed_at)) * 24 * 60), 1) AS avg_delivery_min,
       ROUND(MIN((julianday(delivered_at) - julianday(placed_at)) * 24 * 60), 1) AS fastest_min,
       ROUND(MAX((julianday(delivered_at) - julianday(placed_at)) * 24 * 60), 1) AS slowest_min
FROM orders
WHERE status = 'DELIVERED';

-- Q5: Average delivery time by hour (are peak hours slower?)
SELECT CAST(strftime('%H', placed_at) AS INTEGER)                                AS hour_of_day,
       ROUND(AVG((julianday(delivered_at) - julianday(placed_at)) * 24 * 60), 1) AS avg_delivery_min
FROM orders
WHERE status = 'DELIVERED'
GROUP BY hour_of_day
ORDER BY hour_of_day;

-- Q6: Top restaurants by number of orders (JOIN)
SELECT r.name, r.cuisine, COUNT(o.order_id) AS orders
FROM restaurant r
JOIN orders o ON o.restaurant_id = r.restaurant_id
GROUP BY r.restaurant_id
ORDER BY orders DESC
LIMIT 5;

-- Q7: Revenue of each restaurant, ranked (JOIN + RANK window function)
SELECT r.name,
       ROUND(SUM(oi.quantity * oi.price), 0)                         AS revenue,
       RANK() OVER (ORDER BY SUM(oi.quantity * oi.price) DESC)       AS revenue_rank
FROM restaurant r
JOIN orders o      ON o.restaurant_id = r.restaurant_id
JOIN order_item oi ON oi.order_id = o.order_id
WHERE o.status = 'DELIVERED'
GROUP BY r.restaurant_id
ORDER BY revenue_rank;

-- Q8: Average delivery time per restaurant (JOIN)
SELECT r.name,
       COUNT(*)                                                                   AS delivered_orders,
       ROUND(AVG((julianday(o.delivered_at) - julianday(o.placed_at)) * 24 * 60), 1) AS avg_delivery_min
FROM orders o
JOIN restaurant r ON r.restaurant_id = o.restaurant_id
WHERE o.status = 'DELIVERED'
GROUP BY r.restaurant_id
ORDER BY avg_delivery_min;

-- Q9: Same area vs different area delivery time (JOIN customer + restaurant)
SELECT CASE WHEN c.area = r.area THEN 'Same area' ELSE 'Different area' END AS distance,
       COUNT(*)                                                                    AS orders,
       ROUND(AVG((julianday(o.delivered_at) - julianday(o.placed_at)) * 24 * 60), 1) AS avg_delivery_min
FROM orders o
JOIN customer c   ON c.customer_id = o.customer_id
JOIN restaurant r ON r.restaurant_id = o.restaurant_id
WHERE o.status = 'DELIVERED'
GROUP BY distance;

-- Q10: Best-selling dish in each restaurant (ROW_NUMBER window function)
SELECT restaurant, dish, units_sold
FROM (
    SELECT r.name AS restaurant,
           m.name AS dish,
           SUM(oi.quantity) AS units_sold,
           ROW_NUMBER() OVER (PARTITION BY r.restaurant_id ORDER BY SUM(oi.quantity) DESC) AS rn
    FROM order_item oi
    JOIN menu_item m  ON m.item_id = oi.item_id
    JOIN restaurant r ON r.restaurant_id = m.restaurant_id
    GROUP BY r.restaurant_id, m.item_id
)
WHERE rn = 1
ORDER BY units_sold DESC;

-- Q11: Most popular cuisine
SELECT r.cuisine, COUNT(*) AS orders
FROM orders o
JOIN restaurant r ON r.restaurant_id = o.restaurant_id
GROUP BY r.cuisine
ORDER BY orders DESC;

-- Q12: Daily orders with a running total (SUM window function)
SELECT order_date,
       orders,
       SUM(orders) OVER (ORDER BY order_date) AS running_total
FROM (SELECT date(placed_at) AS order_date, COUNT(*) AS orders
      FROM orders GROUP BY order_date)
ORDER BY order_date;

-- Q13: 7-day moving average of daily orders (AVG window with a frame)
SELECT order_date,
       orders,
       ROUND(AVG(orders) OVER (ORDER BY order_date
                               ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 1) AS moving_avg_7d
FROM (SELECT date(placed_at) AS order_date, COUNT(*) AS orders
      FROM orders GROUP BY order_date)
ORDER BY order_date;

-- Q14: Top 5 customers by money spent (JOIN + DENSE_RANK)
SELECT name, area, orders, spent, spend_rank
FROM (
    SELECT c.name, c.area,
           COUNT(DISTINCT o.order_id)              AS orders,
           ROUND(SUM(oi.quantity * oi.price), 0)   AS spent,
           DENSE_RANK() OVER (ORDER BY SUM(oi.quantity * oi.price) DESC) AS spend_rank
    FROM customer c
    JOIN orders o      ON o.customer_id = c.customer_id
    JOIN order_item oi ON oi.order_id = o.order_id
    WHERE o.status = 'DELIVERED'
    GROUP BY c.customer_id
)
WHERE spend_rank <= 5;

-- Q15: Days between a customer's orders (LAG window function)
SELECT ROUND(AVG(gap_days), 1) AS avg_days_between_orders
FROM (
    SELECT julianday(placed_at)
           - julianday(LAG(placed_at) OVER (PARTITION BY customer_id ORDER BY placed_at)) AS gap_days
    FROM orders
)
WHERE gap_days IS NOT NULL;

-- Q16: Delivery partner leaderboard (JOIN + RANK)
SELECT p.name,
       COUNT(*)                                                                    AS deliveries,
       ROUND(AVG((julianday(o.delivered_at) - julianday(o.placed_at)) * 24 * 60), 1) AS avg_delivery_min,
       RANK() OVER (ORDER BY COUNT(*) DESC)                                        AS rank_by_deliveries
FROM orders o
JOIN delivery_partner p ON p.partner_id = o.partner_id
WHERE o.status = 'DELIVERED'
GROUP BY p.partner_id
ORDER BY rank_by_deliveries
LIMIT 5;

-- Q17: Share of each restaurant in total revenue (percentage using SUM() OVER ())
SELECT r.name,
       ROUND(SUM(oi.quantity * oi.price), 0) AS revenue,
       ROUND(100.0 * SUM(oi.quantity * oi.price) / SUM(SUM(oi.quantity * oi.price)) OVER (), 1) AS pct_of_total
FROM restaurant r
JOIN orders o      ON o.restaurant_id = r.restaurant_id
JOIN order_item oi ON oi.order_id = o.order_id
WHERE o.status = 'DELIVERED'
GROUP BY r.restaurant_id
ORDER BY revenue DESC;

-- Q18: Orders that are still on the way (used by the tracking app)
SELECT o.order_id, c.name AS customer, r.name AS restaurant, o.status, o.placed_at
FROM orders o
JOIN customer c   ON c.customer_id = o.customer_id
JOIN restaurant r ON r.restaurant_id = o.restaurant_id
WHERE o.status NOT IN ('DELIVERED', 'CANCELLED')
ORDER BY o.placed_at;
