import sqlite3
from contextlib import closing


def get_orders(user_id: int) -> tuple[list[tuple], float]:
    with closing(sqlite3.connect("shop.db")) as conn:
        rows = conn.execute(
            "SELECT id, user_id, created_at, amount FROM orders WHERE user_id = ?",
            (user_id,),
        ).fetchall()
    total = sum(r[3] for r in rows)
    return rows, total


def apply_discount(price: float, pct: float) -> float:
    return price - price * pct / 100
