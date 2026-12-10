"""
Draws the charts used in the report from the query results.
Run after run_queries.py:   python make_charts.py
Charts are saved in results/charts/.
"""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "results")
OUT = os.path.join(RES, "charts")
BLUE, ORANGE, GRAY, TEXT = "#257de0", "#f47230", "#666666", "#191919"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#bbbbbb",
    "axes.labelcolor": TEXT, "xtick.color": GRAY, "ytick.color": GRAY,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.8, "axes.axisbelow": True,
})


def read(name):
    with open(os.path.join(RES, f"{name}.csv")) as f:
        return list(csv.DictReader(f))


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=200)
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)

    # 1. Orders by hour of the day
    rows = sorted(read("Q2"), key=lambda r: int(r["hour_of_day"]))
    hours = [int(r["hour_of_day"]) for r in rows]
    orders = [int(r["orders"]) for r in rows]
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.bar(hours, orders, color=BLUE, width=0.75)
    ax.set_xticks(hours, [f"{h}:00" for h in hours], rotation=45, ha="right")
    ax.set_ylabel("Orders")
    ax.grid(axis="x", visible=False)
    for h, n in zip(hours, orders):
        if n == max(orders):
            ax.annotate(f"{n} orders", (h, n), xytext=(0, 3), textcoords="offset points", ha="center", color=TEXT)
    save(fig, "orders_by_hour.png")

    # 2. Average delivery time by hour
    rows = read("Q5")
    hours = [int(r["hour_of_day"]) for r in rows]
    mins = [float(r["avg_delivery_min"]) for r in rows]
    fig, ax = plt.subplots(figsize=(7, 3.0))
    ax.plot(hours, mins, color=BLUE, linewidth=2, marker="o", markersize=5)
    ax.set_xticks(hours, [f"{h}:00" for h in hours], rotation=45, ha="right")
    ax.set_ylabel("Average minutes")
    ax.set_ylim(0, max(mins) * 1.2)
    save(fig, "delivery_time_by_hour.png")

    # 3. Revenue by restaurant
    rows = list(reversed(read("Q7")))
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.barh([r["name"] for r in rows], [float(r["revenue"]) / 1000 for r in rows], color=BLUE, height=0.7)
    ax.set_xlabel("Revenue (Rs thousand), delivered orders, Nov 2026")
    ax.grid(axis="y", visible=False)
    save(fig, "revenue_by_restaurant.png")

    # 4. Daily orders and 7-day moving average
    rows = read("Q13")
    days = [r["order_date"][-2:] for r in rows]
    fig, ax = plt.subplots(figsize=(7, 3.0))
    ax.bar(days, [int(r["orders"]) for r in rows], color="#b9d4f5", label="Orders per day")
    ax.plot(days, [float(r["moving_avg_7d"]) for r in rows], color=ORANGE, linewidth=2, label="7-day moving average")
    ax.set_xlabel("Day of November 2026")
    ax.set_ylabel("Orders")
    ax.tick_params(axis="x", labelsize=8)
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, loc="upper right", ncol=2)
    ax.set_ylim(0, 175)
    save(fig, "daily_orders.png")
    print("Charts saved in", OUT)


if __name__ == "__main__":
    main()
