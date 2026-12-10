# Online Food Delivery Database

AMCAT Winter Training, December 2026. Final Year (2023 batch), CSE A, Alliance School of Advanced Computing.
Class in-charge: Dr. Prasanth T.

## Problem

A food delivery app moves every order through three parties: the **customer** who orders, the
**restaurant** that cooks and the **delivery partner** who brings it. We:

1. Studied how an order flows from customer to restaurant to delivery.
2. Identified the entities and normalised the design to **Third Normal Form (3NF)**.
3. Answered business questions with **18 SQL queries** (joins and window functions):
   peak hours, top restaurants and average delivery time.
4. Built a **small order-tracking web app** on the same database.

## Team

| Member | Role |
|---|---|
| Royce Biju Thomas | Database design (ER diagram, 3NF schema), sample data generator, SQL analysis queries |
| Nitin Hanumantha Rao | Order-tracking app, testing and comparisons, charts, report and presentation |

## Folder layout

```
food-delivery-db/
├── sql/01_schema.sql        6 tables in 3NF, with keys and checks
├── sql/02_queries.sql       18 analysis queries (Q1 to Q18)
├── data/generate_data.py    makes the sample data and builds food_delivery.db
├── data/csv/                the same sample data as CSV files
├── run_queries.py           runs every query, saves results/Q*.csv
├── make_charts.py           draws the charts in results/charts/
├── compare.py               3 comparisons (3NF vs flat, window vs sub-query, index vs no index)
├── app/app.py               order-tracking web app (Flask)
├── tests/test_database.py   13 automated tests
└── docs/                    ER diagram and app screenshots
```

## How to run

Needs Python 3.10 or later. SQLite comes with Python.

```bash
pip install -r requirements.txt

python data/generate_data.py   # 1. build the database with sample data
python run_queries.py          # 2. run all 18 queries
python make_charts.py          # 3. draw the charts
python compare.py              # 4. run the comparisons
python -m pytest -v            # 5. run the tests
python app/app.py              # 6. start the app, open http://127.0.0.1:5000
```

To look at the tables yourself, open `food_delivery.db` in **DB Browser for SQLite** or run
`sqlite3 food_delivery.db`.

## Data

The data is **sample data created by the team** (`data/generate_data.py`, fixed seed 42, so everyone
gets the same numbers). No real people or restaurants are used.

| Table | Rows |
|---|---|
| customer | 200 |
| restaurant | 12 |
| menu_item | 48 |
| delivery_partner | 15 |
| orders | 3,000 (November 2026) |
| order_item | 4,503 |

## Sample output

```
Q2: Peak hours - number of orders in each hour of the day
  hour_of_day | orders
  20 | 432
  21 | 348
  19 | 332
  13 | 324

Q4: Average delivery time in minutes (delivered orders only)
  avg_delivery_min | fastest_min | slowest_min
  32.3 | 12.0 | 57.2

Q7: Revenue of each restaurant, ranked (JOIN + RANK window function)
  name | revenue | revenue_rank
  Biryani Junction | 303290.0 | 1
  Spice Route Kitchen | 149680.0 | 2
  Pizza Piazza | 139020.0 | 3
```

## Main findings

- **Peak hours:** dinner (7 to 10 pm) is the busiest time, with lunch (12 to 2 pm) second.
  8 pm alone has 432 orders.
- **Delivery time:** 32.3 minutes on average. It rises to about 36 minutes in peak hours,
  and orders from a restaurant in the customer's own area arrive about 8 minutes sooner.
- **Top restaurant:** Biryani Junction has the most orders (508) and 24.3% of all revenue.
- **Weekends** are busier: about 123 orders a day against 90 on weekdays.

## Using MySQL instead of SQLite

The schema and queries are standard SQL. For MySQL 8, change `INTEGER PRIMARY KEY` to
`INT AUTO_INCREMENT PRIMARY KEY`, `TEXT` to `VARCHAR(100)`, remove the `PRAGMA` line, and replace the
SQLite date functions (`strftime`, `julianday`) with `HOUR()`, `DATE()` and `TIMESTAMPDIFF(MINUTE, ...)`.
