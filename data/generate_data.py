"""
Creates the sample data for the project and loads it into food_delivery.db.

The data is made up by the team (no real people or restaurants).
A fixed random seed means everyone who runs this gets the same data.

Run:  python data/generate_data.py
"""
import csv
import os
import random
import sqlite3
from datetime import datetime, timedelta

random.seed(42)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "food_delivery.db")
CSV_DIR = os.path.join(ROOT, "data", "csv")

AREAS = ["Indiranagar", "Koramangala", "Whitefield", "Jayanagar", "HSR Layout", "Malleshwaram"]
FIRST = ["Aarav", "Diya", "Rohan", "Ananya", "Kabir", "Meera", "Arjun", "Isha", "Vikram", "Sneha",
         "Rahul", "Priya", "Aditya", "Neha", "Karthik", "Pooja", "Siddharth", "Riya", "Manoj", "Kavya"]
LAST = ["Sharma", "Rao", "Nair", "Reddy", "Iyer", "Menon", "Gowda", "Patel", "Das", "Singh"]

# (restaurant name, cuisine, area, [(dish, price), ...])
RESTAURANTS = [
    ("Spice Route Kitchen", "North Indian", "Indiranagar", [("Paneer Butter Masala", 240), ("Dal Makhani", 190), ("Butter Naan", 45), ("Jeera Rice", 140)]),
    ("Dosa Corner", "South Indian", "Jayanagar", [("Masala Dosa", 90), ("Idli Vada", 70), ("Rava Dosa", 100), ("Filter Coffee", 40)]),
    ("Biryani Junction", "Biryani", "Koramangala", [("Chicken Biryani", 280), ("Veg Biryani", 210), ("Mutton Biryani", 360), ("Raita", 50)]),
    ("Dragon Wok", "Chinese", "HSR Layout", [("Veg Hakka Noodles", 180), ("Chilli Chicken", 240), ("Fried Rice", 170), ("Manchurian", 190)]),
    ("Pizza Piazza", "Italian", "Whitefield", [("Margherita Pizza", 250), ("Farmhouse Pizza", 340), ("Garlic Bread", 130), ("Pasta Alfredo", 290)]),
    ("Burger Barn", "Fast Food", "Indiranagar", [("Veg Burger", 120), ("Chicken Burger", 170), ("French Fries", 90), ("Cold Coffee", 110)]),
    ("Malabar Coast", "Kerala", "Malleshwaram", [("Appam with Stew", 180), ("Fish Curry Meals", 260), ("Parotta", 40), ("Payasam", 80)]),
    ("Tandoor Nights", "North Indian", "Whitefield", [("Tandoori Chicken", 320), ("Paneer Tikka", 260), ("Garlic Naan", 60), ("Lassi", 70)]),
    ("Green Bowl", "Healthy", "HSR Layout", [("Quinoa Salad", 230), ("Fruit Bowl", 150), ("Smoothie", 140), ("Grilled Paneer Wrap", 190)]),
    ("Chaat Street", "Street Food", "Jayanagar", [("Pani Puri", 60), ("Pav Bhaji", 120), ("Bhel Puri", 70), ("Samosa", 30)]),
    ("Sweet Tooth", "Desserts", "Koramangala", [("Chocolate Cake Slice", 140), ("Gulab Jamun", 80), ("Brownie Sundae", 190), ("Ice Cream Tub", 220)]),
    ("Andhra Spice", "Andhra", "Malleshwaram", [("Andhra Meals", 200), ("Gongura Chicken", 290), ("Pesarattu", 110), ("Buttermilk", 30)]),
]
# How popular each restaurant is (higher = more orders). Made up to give a realistic spread.
POPULARITY = [9, 8, 14, 7, 6, 10, 4, 6, 3, 7, 5, 4]

NUM_CUSTOMERS = 200
NUM_PARTNERS = 15
NUM_ORDERS = 3000
START = datetime(2026, 11, 1)
DAYS = 30

# Chance of an order in each hour of the day (lunch and dinner peaks)
HOUR_WEIGHT = {8: 2, 9: 3, 10: 2, 11: 4, 12: 10, 13: 12, 14: 7, 15: 3, 16: 3, 17: 4,
               18: 6, 19: 11, 20: 14, 21: 12, 22: 7, 23: 3}


def phone(n):
    return "9" + str(800000000 + n * 7919)[-9:]


def main():
    customers = [(i, f"{random.choice(FIRST)} {random.choice(LAST)}", phone(i), random.choice(AREAS))
                 for i in range(1, NUM_CUSTOMERS + 1)]
    restaurants, menu = [], []
    item_id = 1
    for rid, (name, cuisine, area, dishes) in enumerate(RESTAURANTS, start=1):
        restaurants.append((rid, name, cuisine, area))
        for dish, price in dishes:
            menu.append((item_id, rid, dish, price))
            item_id += 1
    partners = [(i, f"{random.choice(FIRST)} {random.choice(LAST)}", phone(1000 + i))
                for i in range(1, NUM_PARTNERS + 1)]

    hours, weights = list(HOUR_WEIGHT), list(HOUR_WEIGHT.values())
    all_days = [START + timedelta(days=d) for d in range(DAYS)]
    day_weights = [1.4 if d.weekday() >= 5 else 1.0 for d in all_days]  # weekends are busier
    orders, order_items = [], []
    for oid in range(1, NUM_ORDERS + 1):
        cust = random.choice(customers)
        rest = random.choices(restaurants, weights=POPULARITY)[0]
        day = random.choices(all_days, weights=day_weights)[0]
        hour = random.choices(hours, weights=weights)[0]
        placed = day.replace(hour=hour, minute=random.randrange(60), second=random.randrange(60))

        # Delivery time: base cooking + travel, slower in peak hours,
        # faster when the customer is in the same area as the restaurant.
        minutes = random.gauss(28, 6)
        if hour in (12, 13, 19, 20, 21):
            minutes += random.uniform(6, 14)
        if cust[3] == rest[3]:
            minutes -= 8
        minutes = max(12, minutes)

        r = random.random()
        if r < 0.05:
            status, partner, delivered = "CANCELLED", None, None
        else:
            status = "DELIVERED"
            partner = random.choice(partners)[0]
            delivered = (placed + timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M:%S")
        orders.append((oid, cust[0], rest[0], partner, status, placed.strftime("%Y-%m-%d %H:%M:%S"), delivered))

        dishes = [m for m in menu if m[1] == rest[0]]
        # The first dish on each menu is the "signature" dish and sells the most
        chosen = set()
        for _ in range(random.choice([1, 1, 2, 2, 3])):
            chosen.add(random.choices(range(len(dishes)), weights=[5, 3, 2, 1])[0])
        for dish in (dishes[i] for i in sorted(chosen)):
            order_items.append((oid, dish[0], random.choice([1, 1, 1, 2, 2, 3]), dish[3]))

    # Leave the 10 newest orders "in progress" so the tracking app has live orders
    orders.sort(key=lambda o: o[5])
    for i, st in zip(range(len(orders) - 10, len(orders)),
                     ["PLACED"] * 3 + ["PREPARING"] * 4 + ["OUT_FOR_DELIVERY"] * 3):
        o = list(orders[i])
        o[4], o[6] = st, None
        o[3] = random.choice(partners)[0] if st == "OUT_FOR_DELIVERY" else None
        orders[i] = tuple(o)
    orders.sort(key=lambda o: o[0])

    # Save CSV copies (so the data can be viewed without SQL)
    os.makedirs(CSV_DIR, exist_ok=True)
    tables = {
        "customer": (["customer_id", "name", "phone", "area"], customers),
        "restaurant": (["restaurant_id", "name", "cuisine", "area"], restaurants),
        "menu_item": (["item_id", "restaurant_id", "name", "price"], menu),
        "delivery_partner": (["partner_id", "name", "phone"], partners),
        "orders": (["order_id", "customer_id", "restaurant_id", "partner_id", "status", "placed_at", "delivered_at"], orders),
        "order_item": (["order_id", "item_id", "quantity", "price"], order_items),
    }
    for name, (cols, rows) in tables.items():
        with open(os.path.join(CSV_DIR, f"{name}.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)

    # Build the database
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    con = sqlite3.connect(DB_PATH)
    with open(os.path.join(ROOT, "sql", "01_schema.sql")) as f:
        con.executescript(f.read())
    for name, (cols, rows) in tables.items():
        marks = ",".join("?" * len(cols))
        con.executemany(f"INSERT INTO {name} ({','.join(cols)}) VALUES ({marks})", rows)
    con.commit()
    for name in tables:
        print(f"{name:18s} {con.execute(f'SELECT COUNT(*) FROM {name}').fetchone()[0]:>6} rows")
    con.close()
    print(f"Database ready: {DB_PATH}")


if __name__ == "__main__":
    main()
