> **Real run, unedited.** The same example and model (Qwen2.5-Coder 32B through Ollama on a MacBook), with the stricter reviewer rules and the fact-check pass. The two wrong suggestions from the [previous run](example-report-ollama-after.md) are gone (column renames and replacing `closing(...)`). The raw reviewer notes show they were no longer produced at all, so the stricter reviewer rules did that work. "Still to fix" now holds the one real remaining issue: `apply_discount` doesn't reject negative prices or percentages over 100. Two cosmetic problems remained: that item also appeared under "Nice to have", and "Removed by fact-check" listed things that were simply already done. Both were addressed in the prompts after this run.

# Change review

**Verdict:** new version is better

_This report was fact-checked: each suggestion was checked for technical correctness, and wrong ones were removed._

## Summary
The new version of the code improves security by fixing a SQL injection vulnerability and enhances maintainability by using context managers for resource management and adding type hints.

## What improved
- SQL injection vulnerability is fixed by using parameterized queries.
- Resource management is improved by using a context manager (`with closing`) to ensure the database connection is closed properly.
- Code readability is enhanced by using the built-in `sum` function for summing the total amount.
- Type hints are added to the function signatures for better code clarity and type checking.

## Still to fix
1. The function `apply_discount` still does not handle edge cases like negative prices or percentages over 100. (line 15)

## Disagreements
None

## Nice to have
- Consider adding input validation or handling edge cases in the function `apply_discount`. (line 15)

## Removed by fact-check
- Removed the suggestion to change the return type of `get_orders` to `tuple[list[tuple], float]` as it is already done in the code.
- Removed the suggestion to use parameterized queries in `get_orders` as it is already done in the code.
- Removed the suggestion to use a context manager for resource management in `get_orders` as it is already done in the code.
- Removed the suggestion to add type hints to the function signatures as it is already done in the code.

---

# Reviewer details (raw, before fact-check)

## Correctness
Verdict: **better**
The new version improves the code by fixing a SQL injection vulnerability and using a more robust connection handling mechanism.

- **[CRITICAL, improved] line 7**: The old code was vulnerable to SQL injection due to string concatenation for SQL queries.
  - Suggestion: Use parameterized queries to prevent SQL injection.
  ```
  rows = conn.execute("SELECT id, user_id, created_at, amount FROM orders WHERE user_id = ?", (user_id,)).fetchall()
  ```
- **[MEDIUM, improved] line 6**: The old code did not properly close the database connection.
  - Suggestion: Use a context manager to ensure the database connection is closed properly.
  ```
  with closing(sqlite3.connect("shop.db")) as conn:
  ```
- **[LOW, improved] line 11**: The old code used a loop to sum the total, which can be made more concise.
  - Suggestion: Use the built-in `sum` function for better readability.
  ```
  total = sum(r[3] for r in rows)
  ```
- **[LOW, improved] line 5**: The old code lacked type hints, making the function signature unclear.
  - Suggestion: Add type hints for better code clarity and type checking.
  ```
  def get_orders(user_id: int) -> tuple[list[tuple], float]:
  ```
- **[LOW, improved] line 15**: The old code lacked type hints, making the function signature unclear.
  - Suggestion: Add type hints for better code clarity and type checking.
  ```
  def apply_discount(price: float, pct: float) -> float:
  ```

## Security
Verdict: **better**
The new version improves SQL query safety and code readability.

- **[CRITICAL, improved] line 7**: The old code was vulnerable to SQL injection due to string concatenation in the SQL query.
  - Suggestion: Use parameterized queries to prevent SQL injection.
  ```
  rows = conn.execute("SELECT * FROM orders WHERE user_id = ?", (user_id,)).fetchall()
  ```
- **[LOW, improved] line 11**: The old code used a manual loop to sum the order amounts, which is less efficient and readable than using the built-in sum function.
  - Suggestion: Use the built-in sum function for better readability and performance.
  ```
  total = sum(r[3] for r in rows)
  ```
- **[LOW, unchanged] line 15**: The function `apply_discount` still does not handle edge cases like negative prices or percentages over 100.
  - Suggestion: Consider adding input validation or handling edge cases in the function.

## Maintainability
Verdict: **better**
The new version improves the code by fixing SQL injection, using context managers for resource management, and adding type hints.

- **[CRITICAL, improved] line 7**: SQL injection vulnerability due to string concatenation in the SQL query.
  - Suggestion: Use parameterized queries to prevent SQL injection.
  ```
  conn.execute("SELECT id, user_id, created_at, amount FROM orders WHERE user_id = ?", (user_id,)).fetchall()
  ```
- **[HIGH, improved] line 6**: Lack of resource management; connection is not closed explicitly.
  - Suggestion: Use a context manager to ensure the connection is closed after use.
  ```
  with closing(sqlite3.connect("shop.db")) as conn:
  ```
- **[MEDIUM, improved] line 11**: Redundant loop for summing the total amount.
  - Suggestion: Use the built-in `sum` function with a generator expression for better readability.
  ```
  total = sum(r[3] for r in rows)
  ```
- **[LOW, improved] line 5**: Lack of type hints for function parameters and return type.
  - Suggestion: Add type hints to improve code readability and maintainability.
  ```
  def get_orders(user_id: int) -> tuple[list[tuple], float]:
  ```
- **[LOW, improved] line 15**: Lack of type hints for function parameters and return type.
  - Suggestion: Add type hints to improve code readability and maintainability.
  ```
  def apply_discount(price: float, pct: float) -> float:
  ```

---

# Diff

```diff
--- old
+++ new
@@ -1,16 +1,16 @@
 import sqlite3
+from contextlib import closing
 
 
-def get_orders(user_id):
-    conn = sqlite3.connect("shop.db")
-    cur = conn.cursor()
-    cur.execute("SELECT * FROM orders WHERE user_id = '" + str(user_id) + "'")
-    rows = cur.fetchall()
-    total = 0
-    for r in rows:
-        total = total + r[3]
+def get_orders(user_id: int) -> tuple[list[tuple], float]:
+    with closing(sqlite3.connect("shop.db")) as conn:
+        rows = conn.execute(
+            "SELECT id, user_id, created_at, amount FROM orders WHERE user_id = ?",
+            (user_id,),
+        ).fetchall()
+    total = sum(r[3] for r in rows)
     return rows, total
 
 
-def apply_discount(price, pct):
+def apply_discount(price: float, pct: float) -> float:
     return price - price * pct / 100
```
