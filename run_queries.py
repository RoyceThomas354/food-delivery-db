"""
Runs every query in sql/02_queries.sql, prints the results and saves each
result as a CSV file in results/.

Run:  python run_queries.py
"""
import csv
import os
import re
import sqlite3

ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(ROOT, "food_delivery.db")
OUT_DIR = os.path.join(ROOT, "results")


def load_queries():
    """Split the SQL file into (number, title, sql) using the '-- Qn: title' lines."""
    text = open(os.path.join(ROOT, "sql", "02_queries.sql")).read()
    parts = re.split(r"^-- (Q\d+): (.*)$", text, flags=re.M)
    return [(parts[i], parts[i + 1].strip(), parts[i + 2].strip()) for i in range(1, len(parts), 3)]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    for num, title, sql in load_queries():
        cur = con.execute(sql)
        cols = [c[0] for c in cur.description]
        rows = cur.fetchall()
        print(f"\n{num}: {title}")
        print("  " + " | ".join(cols))
        for row in rows[:10]:
            print("  " + " | ".join(str(v) for v in row))
        if len(rows) > 10:
            print(f"  ... ({len(rows)} rows)")
        with open(os.path.join(OUT_DIR, f"{num}.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
    con.close()


if __name__ == "__main__":
    main()
