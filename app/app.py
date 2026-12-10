"""
Small order-tracking web app for the food delivery database.

What it does:
  * Home page  - lists orders that are still in progress, and lets you search an order by ID
  * Order page - shows the dishes, the bill and the status; a button moves the order to the next step
  * New order  - places a new order (customer + restaurant + dish + quantity)

Run:  python app/app.py     then open http://127.0.0.1:5000
"""
import os
import sqlite3
from datetime import datetime

from flask import Flask, redirect, render_template_string, request, url_for

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "food_delivery.db")
STEPS = ["PLACED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]

app = Flask(__name__)


def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


PAGE = """
<!doctype html><html><head><title>Food Order Tracker</title>
<style>
 body{font-family:Arial,sans-serif;max-width:900px;margin:30px auto;color:#222}
 h1{color:#c0392b} a{color:#2c6fbb} table{border-collapse:collapse;width:100%;margin:12px 0}
 th,td{border:1px solid #ccc;padding:6px 10px;text-align:left} th{background:#f3f3f3}
 .tag{padding:2px 8px;border-radius:10px;background:#eee;font-size:13px}
 .steps span{display:inline-block;padding:6px 12px;margin-right:4px;border-radius:4px;background:#eee}
 .steps span.done{background:#27ae60;color:#fff}
 button,input,select{padding:6px 10px;font-size:14px}
 .msg{background:#fdecea;padding:8px;border-radius:4px}
</style></head><body>
<h1>Food Order Tracker</h1>
<p><a href="{{ url_for('home') }}">Home</a> &middot; <a href="{{ url_for('new_order') }}">Place new order</a></p>
{{ body|safe }}
</body></html>
"""


def page(template, **kw):
    return render_template_string(PAGE, body=render_template_string(template, **kw))


@app.route("/")
def home():
    with db() as con:
        live = con.execute("""
            SELECT o.order_id, c.name AS customer, r.name AS restaurant, o.status, o.placed_at
            FROM orders o
            JOIN customer c   ON c.customer_id = o.customer_id
            JOIN restaurant r ON r.restaurant_id = o.restaurant_id
            WHERE o.status NOT IN ('DELIVERED','CANCELLED')
            ORDER BY o.placed_at DESC""").fetchall()
        counts = con.execute("SELECT status, COUNT(*) AS n FROM orders GROUP BY status").fetchall()
    return page("""
      <form action="{{ url_for('find') }}"><input name="id" placeholder="Order ID" required>
      <button>Track order</button></form>
      <p>{% for c in counts %}<span class="tag">{{ c.status }}: {{ c.n }}</span> {% endfor %}</p>
      <h2>Orders in progress ({{ live|length }})</h2>
      <table><tr><th>Order</th><th>Customer</th><th>Restaurant</th><th>Status</th><th>Placed at</th></tr>
      {% for o in live %}<tr><td><a href="{{ url_for('order', order_id=o.order_id) }}">#{{ o.order_id }}</a></td>
      <td>{{ o.customer }}</td><td>{{ o.restaurant }}</td><td>{{ o.status }}</td><td>{{ o.placed_at }}</td></tr>{% endfor %}
      </table>""", live=live, counts=counts)


@app.route("/find")
def find():
    return redirect(url_for("order", order_id=request.args.get("id", "0").strip() or 0))


@app.route("/order/<int:order_id>")
def order(order_id):
    with db() as con:
        o = con.execute("""
            SELECT o.*, c.name AS customer, c.area AS customer_area, r.name AS restaurant,
                   p.name AS partner
            FROM orders o
            JOIN customer c   ON c.customer_id = o.customer_id
            JOIN restaurant r ON r.restaurant_id = o.restaurant_id
            LEFT JOIN delivery_partner p ON p.partner_id = o.partner_id
            WHERE o.order_id = ?""", (order_id,)).fetchone()
        if o is None:
            return page("<p class='msg'>No order with ID {{ i }}.</p>", i=order_id), 404
        items = con.execute("""
            SELECT m.name, oi.quantity, oi.price, oi.quantity * oi.price AS line_total
            FROM order_item oi JOIN menu_item m ON m.item_id = oi.item_id
            WHERE oi.order_id = ?""", (order_id,)).fetchall()
    total = sum(i["line_total"] for i in items)
    done = STEPS.index(o["status"]) if o["status"] in STEPS else -1
    return page("""
      <h2>Order #{{ o.order_id }}</h2>
      <p><b>{{ o.customer }}</b> ({{ o.customer_area }}) ordered from <b>{{ o.restaurant }}</b> at {{ o.placed_at }}</p>
      {% if o.status == 'CANCELLED' %}<p class="msg">This order was cancelled.</p>{% else %}
      <div class="steps">{% for s in steps %}<span class="{{ 'done' if loop.index0 <= done }}">{{ s }}</span>{% endfor %}</div>{% endif %}
      <p>Delivery partner: {{ o.partner or 'not assigned yet' }}
         {% if o.delivered_at %}&middot; Delivered at {{ o.delivered_at }}{% endif %}</p>
      <table><tr><th>Dish</th><th>Qty</th><th>Price</th><th>Amount</th></tr>
      {% for i in items %}<tr><td>{{ i.name }}</td><td>{{ i.quantity }}</td><td>Rs {{ i.price|round|int }}</td><td>Rs {{ i.line_total|round|int }}</td></tr>{% endfor %}
      <tr><th colspan="3">Total</th><th>Rs {{ total|round|int }}</th></tr></table>
      {% if o.status not in ('DELIVERED','CANCELLED') %}
      <form method="post" action="{{ url_for('advance', order_id=o.order_id) }}" style="display:inline">
        <button>Move to next step</button></form>
      <form method="post" action="{{ url_for('cancel', order_id=o.order_id) }}" style="display:inline">
        <button>Cancel order</button></form>{% endif %}
      """, o=o, items=items, total=total, steps=STEPS, done=done)


@app.post("/order/<int:order_id>/advance")
def advance(order_id):
    with db() as con:
        status = con.execute("SELECT status FROM orders WHERE order_id=?", (order_id,)).fetchone()["status"]
        if status in STEPS[:-1]:
            nxt = STEPS[STEPS.index(status) + 1]
            if nxt == "OUT_FOR_DELIVERY":
                # give the order to the partner with the fewest active deliveries
                partner = con.execute("""
                    SELECT p.partner_id FROM delivery_partner p
                    LEFT JOIN orders o ON o.partner_id = p.partner_id AND o.status = 'OUT_FOR_DELIVERY'
                    GROUP BY p.partner_id ORDER BY COUNT(o.order_id), p.partner_id LIMIT 1""").fetchone()[0]
                con.execute("UPDATE orders SET status=?, partner_id=? WHERE order_id=?", (nxt, partner, order_id))
            elif nxt == "DELIVERED":
                con.execute("UPDATE orders SET status=?, delivered_at=? WHERE order_id=?", (nxt, now(), order_id))
            else:
                con.execute("UPDATE orders SET status=? WHERE order_id=?", (nxt, order_id))
    return redirect(url_for("order", order_id=order_id))


@app.post("/order/<int:order_id>/cancel")
def cancel(order_id):
    with db() as con:
        con.execute("UPDATE orders SET status='CANCELLED' WHERE order_id=? AND status NOT IN ('DELIVERED','CANCELLED')",
                    (order_id,))
    return redirect(url_for("order", order_id=order_id))


@app.route("/new", methods=["GET", "POST"])
def new_order():
    with db() as con:
        if request.method == "POST":
            item = con.execute("SELECT item_id, restaurant_id, price FROM menu_item WHERE item_id=?",
                               (request.form["item_id"],)).fetchone()
            cur = con.execute("INSERT INTO orders (customer_id, restaurant_id, status, placed_at) VALUES (?,?,'PLACED',?)",
                              (request.form["customer_id"], item["restaurant_id"], now()))
            con.execute("INSERT INTO order_item (order_id, item_id, quantity, price) VALUES (?,?,?,?)",
                        (cur.lastrowid, item["item_id"], int(request.form["quantity"]), item["price"]))
            return redirect(url_for("order", order_id=cur.lastrowid))
        customers = con.execute("SELECT customer_id, name, area FROM customer ORDER BY name LIMIT 50").fetchall()
        dishes = con.execute("""SELECT m.item_id, m.name, m.price, r.name AS restaurant
                                FROM menu_item m JOIN restaurant r ON r.restaurant_id = m.restaurant_id
                                ORDER BY r.name, m.name""").fetchall()
    return page("""
      <h2>Place a new order</h2>
      <form method="post">
        <p>Customer: <select name="customer_id">{% for c in customers %}
          <option value="{{ c.customer_id }}">{{ c.name }} ({{ c.area }})</option>{% endfor %}</select></p>
        <p>Dish: <select name="item_id">{% for d in dishes %}
          <option value="{{ d.item_id }}">{{ d.restaurant }} - {{ d.name }} (Rs {{ d.price|int }})</option>{% endfor %}</select></p>
        <p>Quantity: <input type="number" name="quantity" value="1" min="1" max="10"></p>
        <button>Place order</button>
      </form>""", customers=customers, dishes=dishes)


if __name__ == "__main__":
    app.run(debug=True)
