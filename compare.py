"""
Three simple comparisons for the report. Results go to results/comparison.txt.

  1. Normalised tables vs one flat table  (storage size and how many rows one change touches)
  2. Window function vs the same answer without a window function  (same result? which is faster?)
  3. Queries with vs without indexes  (time)

Run:  python compare.py
"""
import os
import sqlite3
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(ROOT, "food_delivery.db")
OUT = os.path.join(ROOT, "results", "comparison.txt")
lines = []


def say(text=""):
    print(text)
    lines.append(text)


def timed(con, sql, params=(), runs=30):
    """Average time of a query in milliseconds."""
    start = time.perf_counter()
    for _ in range(runs):
        result = con.execute(sql, params).fetchall()
    return (time.perf_counter() - start) / runs * 1000, result


def main():
    con = sqlite3.connect(":memory:")
    sqlite3.connect(DB_PATH).backup(con)           # work on an in-memory copy

    # ---------- 1. Normalised vs flat ----------
    con.execute("""CREATE TABLE flat_orders AS
        SELECT o.order_id, o.placed_at, o.status, o.delivered_at,
               c.name AS customer_name, c.phone AS customer_phone, c.area AS customer_area,
               r.name AS restaurant_name, r.cuisine, r.area AS restaurant_area,
               p.name AS partner_name, p.phone AS partner_phone,
               m.name AS dish, oi.quantity, oi.price
        FROM orders o JOIN customer c ON c.customer_id = o.customer_id
        JOIN restaurant r ON r.restaurant_id = o.restaurant_id
        LEFT JOIN delivery_partner p ON p.partner_id = o.partner_id
        JOIN order_item oi ON oi.order_id = o.order_id
        JOIN menu_item m ON m.item_id = oi.item_id""")

    def text_size(table):
        cols = [r[1] for r in con.execute(f"PRAGMA table_info({table})")]
        expr = " + ".join(f"COALESCE(LENGTH({c}),0)" for c in cols)
        return con.execute(f"SELECT SUM({expr}) FROM {table}").fetchone()[0]

    norm_tables = ["customer", "restaurant", "menu_item", "delivery_partner", "orders", "order_item"]
    norm_size = sum(text_size(t) for t in norm_tables)
    flat_size = text_size("flat_orders")
    copies = con.execute("SELECT COUNT(*) FROM flat_orders WHERE restaurant_name='Biryani Junction'").fetchone()[0]
    say("1. Normalised (3NF) tables vs one flat table")
    say(f"   Stored data, normalised : {norm_size/1024:.0f} KB")
    say(f"   Stored data, flat table : {flat_size/1024:.0f} KB  ({flat_size/norm_size:.1f}x larger)")
    say(f"   Rows to change if 'Biryani Junction' changes its name: normalised = 1, flat = {copies}")
    say()

    # ---------- 2. Window function vs no window function ----------
    window_sql = """
        SELECT restaurant, dish FROM (
          SELECT r.name AS restaurant, m.name AS dish,
                 ROW_NUMBER() OVER (PARTITION BY r.restaurant_id ORDER BY SUM(oi.quantity) DESC) AS rn
          FROM order_item oi JOIN menu_item m ON m.item_id = oi.item_id
          JOIN restaurant r ON r.restaurant_id = m.restaurant_id
          GROUP BY r.restaurant_id, m.item_id) WHERE rn = 1 ORDER BY restaurant"""
    plain_sql = """
        WITH sold AS (SELECT m.restaurant_id, m.item_id, m.name, SUM(oi.quantity) AS units
                      FROM order_item oi JOIN menu_item m ON m.item_id = oi.item_id
                      GROUP BY m.item_id)
        SELECT r.name, s.name FROM sold s JOIN restaurant r ON r.restaurant_id = s.restaurant_id
        WHERE s.units = (SELECT MAX(units) FROM sold s2 WHERE s2.restaurant_id = s.restaurant_id)
        ORDER BY r.name"""
    t_win, r_win = timed(con, window_sql)
    t_plain, r_plain = timed(con, plain_sql)
    say("2. Best-selling dish per restaurant: window function vs sub-query")
    say(f"   Same answer: {'YES' if r_win == r_plain else 'NO'}")
    say(f"   ROW_NUMBER() window : {t_win:.2f} ms")
    say(f"   Correlated sub-query: {t_plain:.2f} ms")
    say()

    # ---------- 3. With vs without indexes ----------
    tests = [
        ("All orders of one customer", "SELECT * FROM orders WHERE customer_id = ?", (25,)),
        ("All orders of one restaurant", "SELECT * FROM orders WHERE restaurant_id = ?", (3,)),
        ("Menu of one restaurant", "SELECT * FROM menu_item WHERE restaurant_id = ?", (5,)),
    ]
    say("3. Query time with and without indexes (average of 300 runs)")
    with_idx = [timed(con, sql, p, runs=300)[0] for _, sql, p in tests]
    for idx in ["idx_orders_customer", "idx_orders_restaurant", "idx_menu_restaurant"]:
        con.execute(f"DROP INDEX {idx}")
    without = [timed(con, sql, p, runs=300)[0] for _, sql, p in tests]
    for (name, _, _), w, wo in zip(tests, with_idx, without):
        say(f"   {name:30s} with index {w:.3f} ms | without {wo:.3f} ms | speed-up {wo/w:.1f}x")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
