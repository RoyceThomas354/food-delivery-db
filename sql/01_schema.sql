-- ============================================================
-- Online Food Delivery Database (normalised to 3NF)
-- Works in SQLite. Same SQL runs in MySQL 8 with small changes.
-- ============================================================
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS order_item;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS delivery_partner;
DROP TABLE IF EXISTS menu_item;
DROP TABLE IF EXISTS restaurant;
DROP TABLE IF EXISTS customer;

-- People who order food
CREATE TABLE customer (
    customer_id INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    phone       TEXT NOT NULL UNIQUE,
    area        TEXT NOT NULL
);

-- Places that cook the food
CREATE TABLE restaurant (
    restaurant_id INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    cuisine       TEXT NOT NULL,
    area          TEXT NOT NULL
);

-- Dishes sold by each restaurant
CREATE TABLE menu_item (
    item_id       INTEGER PRIMARY KEY,
    restaurant_id INTEGER NOT NULL REFERENCES restaurant(restaurant_id),
    name          TEXT    NOT NULL,
    price         REAL    NOT NULL CHECK (price > 0)
);

-- Riders who deliver the food
CREATE TABLE delivery_partner (
    partner_id INTEGER PRIMARY KEY,
    name       TEXT NOT NULL,
    phone      TEXT NOT NULL UNIQUE
);

-- One row per order: customer -> restaurant -> delivery
CREATE TABLE orders (
    order_id      INTEGER PRIMARY KEY,
    customer_id   INTEGER NOT NULL REFERENCES customer(customer_id),
    restaurant_id INTEGER NOT NULL REFERENCES restaurant(restaurant_id),
    partner_id    INTEGER          REFERENCES delivery_partner(partner_id),
    status        TEXT    NOT NULL DEFAULT 'PLACED'
                  CHECK (status IN ('PLACED','PREPARING','OUT_FOR_DELIVERY','DELIVERED','CANCELLED')),
    placed_at     TEXT    NOT NULL,   -- 'YYYY-MM-DD HH:MM:SS'
    delivered_at  TEXT                -- empty until delivered
);

-- The dishes inside each order (an order can have many dishes)
CREATE TABLE order_item (
    order_id INTEGER NOT NULL REFERENCES orders(order_id),
    item_id  INTEGER NOT NULL REFERENCES menu_item(item_id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    price    REAL    NOT NULL,        -- price paid at the time of the order
    PRIMARY KEY (order_id, item_id)
);

CREATE INDEX idx_orders_restaurant ON orders(restaurant_id);
CREATE INDEX idx_orders_customer   ON orders(customer_id);
CREATE INDEX idx_menu_restaurant   ON menu_item(restaurant_id);
