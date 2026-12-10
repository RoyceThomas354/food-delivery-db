"""
Tests for the database, the queries and the app.
Run:  python -m pytest -v
(Run python data/generate_data.py first so food_delivery.db exists.)
"""
import os
import shutil
import sqlite3
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from run_queries import load_queries  # noqa: E402


@pytest.fixture
def con(tmp_path):
    """A fresh copy of the database for each test, so tests never change the real one."""
    copy = tmp_path / "test.db"
    shutil.copy(os.path.join(ROOT, "food_delivery.db"), copy)
    c = sqlite3.connect(copy)
    c.execute("PRAGMA foreign_keys = ON")
    yield c
    c.close()


# ---------- 1. Constraints reject bad data ----------
def test_price_must_be_positive(con):
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("INSERT INTO menu_item (restaurant_id, name, price) VALUES (1, 'Free Dosa', 0)")


def test_unknown_status_rejected(con):
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("UPDATE orders SET status = 'LOST' WHERE order_id = 1")


def test_order_needs_existing_customer(con):
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("INSERT INTO orders (customer_id, restaurant_id, placed_at) VALUES (9999, 1, '2026-11-01 12:00:00')")


def test_phone_is_unique(con):
    phone = con.execute("SELECT phone FROM customer LIMIT 1").fetchone()[0]
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("INSERT INTO customer (name, phone, area) VALUES ('Copy', ?, 'Jayanagar')", (phone,))


# ---------- 2. The sample data makes sense ----------
def test_every_order_has_items(con):
    empty = con.execute("SELECT COUNT(*) FROM orders WHERE order_id NOT IN (SELECT order_id FROM order_item)").fetchone()[0]
    assert empty == 0


def test_delivered_after_placed(con):
    bad = con.execute("SELECT COUNT(*) FROM orders WHERE status='DELIVERED' AND delivered_at <= placed_at").fetchone()[0]
    assert bad == 0


def test_delivered_orders_have_partner_and_time(con):
    bad = con.execute("SELECT COUNT(*) FROM orders WHERE status='DELIVERED' AND (partner_id IS NULL OR delivered_at IS NULL)").fetchone()[0]
    assert bad == 0


def test_line_price_matches_menu(con):
    bad = con.execute("""SELECT COUNT(*) FROM order_item oi JOIN menu_item m ON m.item_id = oi.item_id
                         WHERE oi.price <> m.price""").fetchone()[0]
    assert bad == 0


# ---------- 3. The queries give correct answers ----------
def test_all_queries_run_and_return_rows(con):
    queries = load_queries()
    assert len(queries) >= 15
    for num, title, sql in queries:
        assert con.execute(sql).fetchall(), f"{num} returned no rows"


def test_running_total_ends_at_total_orders(con):
    sql = dict((n, s) for n, _, s in load_queries())["Q12"]
    last = con.execute(sql).fetchall()[-1]
    assert last[2] == con.execute("SELECT COUNT(*) FROM orders").fetchone()[0]


def test_rank_query_matches_simple_group_by(con):
    """Q7 (window function) and a plain GROUP BY must agree on the top restaurant."""
    sql = dict((n, s) for n, _, s in load_queries())["Q7"]
    top_window = con.execute(sql).fetchone()[0]
    top_plain = con.execute("""
        SELECT r.name FROM restaurant r JOIN orders o ON o.restaurant_id = r.restaurant_id
        JOIN order_item oi ON oi.order_id = o.order_id WHERE o.status = 'DELIVERED'
        GROUP BY r.restaurant_id ORDER BY SUM(oi.quantity * oi.price) DESC LIMIT 1""").fetchone()[0]
    assert top_window == top_plain


def test_revenue_shares_add_to_100(con):
    sql = dict((n, s) for n, _, s in load_queries())["Q17"]
    total = sum(r[2] for r in con.execute(sql).fetchall())
    assert abs(total - 100) < 0.5


# ---------- 4. The app works end to end ----------
def test_app_order_flow(tmp_path, monkeypatch):
    copy = tmp_path / "app.db"
    shutil.copy(os.path.join(ROOT, "food_delivery.db"), copy)
    sys.path.insert(0, os.path.join(ROOT, "app"))
    import app as tracker
    monkeypatch.setattr(tracker, "DB_PATH", str(copy))
    client = tracker.app.test_client()

    assert client.get("/").status_code == 200
    resp = client.post("/new", data={"customer_id": 1, "item_id": 1, "quantity": 2})
    order_id = int(resp.headers["Location"].rstrip("/").split("/")[-1])
    for _ in range(3):                       # PLACED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED
        client.post(f"/order/{order_id}/advance")
    c = sqlite3.connect(copy)
    status, partner, delivered = c.execute(
        "SELECT status, partner_id, delivered_at FROM orders WHERE order_id=?", (order_id,)).fetchone()
    assert status == "DELIVERED" and partner is not None and delivered is not None
    assert client.get("/order/999999").status_code == 404
