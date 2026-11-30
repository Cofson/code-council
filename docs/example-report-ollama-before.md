> **Real run, unedited.** Compare mode on `examples/orders_old.py` → `examples/orders_new.py`, with three reviewers and a judge on a local Qwen2.5-Coder model through Ollama, on a MacBook. This run used the first version of the judge prompt. It showed that the judge listed already-fixed issues under "Fix first" and that no reviewer caught the missing range check in `apply_discount`. The diff-mode judge prompt was rewritten after this run; see [the run after the fix](example-report-ollama-after.md).

# Change review

**Verdict:** new version is better

## Summary
The new version of the code addresses critical security issues, improves readability with type hints, and ensures proper resource management using context managers.

## Fix first
1. **SQL Injection Vulnerability** - Line 7: Use parameterized queries to prevent SQL injection.
2. **Wildcard in SELECT Statement** - Line 8: Explicitly list the columns to select.
3. **Resource Leak** - Line 6: Use a context manager (`with closing(...)`) to ensure the database connection is properly closed.
4. **Inefficient Summation** - Line 11: Use the built-in `sum()` function with a generator expression for better readability and efficiency.

## Disagreements
None.

## Nice to have
- Continue using type hints for clarity and maintainability in other parts of the code.

---

# Reviewer details

## Correctness
Verdict: **better**
The new version fixes SQL injection vulnerabilities and improves code readability with type hints and better practices.

- **[CRITICAL, improved] line 7**: The old code was vulnerable to SQL injection due to string concatenation for SQL queries.
  - Suggestion: Use parameterized queries to prevent SQL injection.
  ```
  conn.execute("SELECT id, user_id, created_at, amount FROM orders WHERE user_id = ?", (user_id,)).fetchall()
  ```
- **[HIGH, improved] line 8**: The old code used a wildcard (*) in the SELECT statement, which can lead to issues if the table structure changes.
  - Suggestion: Explicitly list the columns to select to avoid issues with table schema changes.
  ```
  SELECT id, user_id, created_at, amount FROM orders WHERE user_id = ?
  ```
- **[MEDIUM, improved] line 6**: The old code did not close the database connection, which can lead to resource leaks.
  - Suggestion: Use a context manager to ensure the database connection is properly closed.
  ```
  with closing(sqlite3.connect("shop.db")) as conn:
  ```
- **[LOW, improved] line 11**: The old code used a for loop to calculate the total, which is less readable and concise.
  - Suggestion: Use the built-in sum function with a generator expression for better readability.
  ```
  total = sum(r[3] for r in rows)
  ```
- **[INFO, unchanged] line 15**: The logic of the apply_discount function remains the same and is correct.
  - Suggestion: Consider adding type hints for clarity, which has been done.
  ```
  def apply_discount(price: float, pct: float) -> float:
  ```

## Security
Verdict: **better**
The new version fixes a SQL injection vulnerability and improves code readability and efficiency.

- **[CRITICAL, improved] line 8**: The old code was vulnerable to SQL injection because it directly concatenated user input into the SQL query string.
  - Suggestion: Ensure all user inputs are parameterized to prevent SQL injection.
  ```
  conn.execute("SELECT id, user_id, created_at, amount FROM orders WHERE user_id = ?", (user_id,)).fetchall()
  ```
- **[MEDIUM, improved] line 11**: The old code used a manual loop to sum the order amounts, which can be simplified.
  - Suggestion: Use built-in functions like `sum` for better readability and efficiency.
  ```
  total = sum(r[3] for r in rows)
  ```
- **[LOW, improved] line 5**: The new code includes type hints, which improve code clarity and help with static analysis.
  - Suggestion: Continue using type hints to enhance code maintainability.
  ```
  def get_orders(user_id: int) -> tuple[list[tuple], float]:
  ```

## Maintainability
Verdict: **better**
The new version improves the code by addressing SQL injection, adding type hints, and using a context manager for better resource management.

- **[CRITICAL, improved] line 7**: The old code was vulnerable to SQL injection by directly concatenating user input into the SQL query.
  - Suggestion: Use parameterized queries to prevent SQL injection.
  ```
  rows = conn.execute("SELECT id, user_id, created_at, amount FROM orders WHERE user_id = ?", (user_id,)).fetchall()
  ```
- **[HIGH, improved] line 5**: The old code lacked type hints, making it unclear what types the function expects and returns.
  - Suggestion: Add type hints for better readability and maintainability.
  ```
  def get_orders(user_id: int) -> tuple[list[tuple], float]:
  ```
- **[HIGH, improved] line 15**: The old code lacked type hints for the `apply_discount` function.
  - Suggestion: Add type hints to clarify the function's parameters and return type.
  ```
  def apply_discount(price: float, pct: float) -> float:
  ```
- **[MEDIUM, improved] line 12**: The old code used a for loop to sum the total, which is less Pythonic.
  - Suggestion: Use the built-in `sum()` function for more concise code.
  ```
  total = sum(r[3] for r in rows)
  ```
- **[MEDIUM, improved] line 6**: The old code did not use a context manager, potentially leading to resource leaks.
  - Suggestion: Use `with closing()` to ensure the database connection is properly closed.
  ```
  with closing(sqlite3.connect("shop.db")) as conn:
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
