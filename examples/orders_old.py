import sqlite3


def get_orders(user_id):
    conn = sqlite3.connect("shop.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM orders WHERE user_id = '" + str(user_id) + "'")
    rows = cur.fetchall()
    total = 0
    for r in rows:
        total = total + r[3]
    return rows, total


def apply_discount(price, pct):
    return price - price * pct / 100
