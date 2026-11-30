> **Real run, unedited.** The same example as [the first run](example-report-ollama-before.md), on the same local model (Qwen2.5-Coder 32B through Ollama on a MacBook), after the diff-mode judge prompt was rewritten. The report now separates what the change fixed from what is still left, and the remaining `apply_discount` input check is caught. Two weak points remain and are kept on purpose: the suggestion to rename the SELECT columns is not useful (they are the table's real column names), and the "nice to have" advice to use `with sqlite3.connect(...)` instead of `closing(...)` is wrong. A sqlite3 connection used as a context manager commits or rolls back, but it does not close.

# Change review

**Verdict:** new version is better

## Summary
The new version improves the code by addressing SQL injection vulnerabilities, using context managers for resource management, and adding type hints for better readability and maintainability.

## What improved
- The use of parameterized queries in the SQL statement prevents SQL injection.
- The use of a context manager (`with closing(...) as conn:`) ensures that the database connection is properly closed.
- Addition of type hints for function parameters and return types enhances code readability and maintainability.
- The sum calculation in `get_orders` is more concise using a generator expression.

## Still to fix
1. Consider using more descriptive column names in the SELECT statement for clarity (line 8).
2. Consider adding input validation to ensure that `price` and `pct` are non-negative numbers in `apply_discount` (line 15).

## Disagreements
No disagreements were found among reviewers.

## Nice to have
- Use `with sqlite3.connect(...) as conn:` directly instead of `closing` for better readability and performance (line 6).
- Continue adding type hints to all functions and variables where appropriate.

---

# Reviewer details

## Correctness
Verdict: **better**
The new version improves the code by addressing SQL injection, using context managers, and adding type hints.

- **[CRITICAL, improved] line 8**: The old code was vulnerable to SQL injection due to string concatenation. The new code uses parameterized queries to prevent this.
  - Suggestion: Consider using more descriptive column names in the SELECT statement for clarity.
  ```
  SELECT order_id, user_id, order_date, order_amount FROM orders WHERE user_id = ?
  ```
- **[HIGH, improved] line 6**: The old code did not use a context manager to handle the database connection, which could lead to resource leaks. The new code uses `closing` to ensure the connection is properly closed.
  - Suggestion: Use `with sqlite3.connect(...) as conn:` directly instead of `closing` for better readability and performance.
  ```
  with sqlite3.connect("shop.db") as conn:
  ```
- **[LOW, unchanged] line 11**: The logic for calculating the total amount remains the same and is correct, but it could be slightly improved for readability.
  - Suggestion: Keep the current approach or consider using a more descriptive variable name for the total if it improves code readability in a larger context.
  ```
  total_amount = sum(r[3] for r in rows)
  ```
- **[LOW, improved] line 15**: The old code lacked type hints, which can improve code readability and help with static analysis. The new code adds type hints for parameters and return types.
  - Suggestion: Consider adding type hints for all function parameters and return types in the codebase.

## Security
Verdict: **better**
The new version addresses SQL injection by using parameterized queries and adds type hints, but does not introduce any significant security issues.

- **[CRITICAL, improved] line 8**: The old code was vulnerable to SQL injection due to string concatenation of user input. The new code uses parameterized queries to prevent this.
  - Suggestion: Keep using parameterized queries for all database interactions to prevent SQL injection.
  ```
  with closing(sqlite3.connect("shop.db")) as conn:
      rows = conn.execute(
          "SELECT id, user_id, created_at, amount FROM orders WHERE user_id = ?",
          (user_id,),
      ).fetchall()
  ```
- **[LOW, unchanged] line 15**: The function `apply_discount` does not handle invalid input types, which could lead to runtime errors.
  - Suggestion: Consider adding input validation to ensure that `price` and `pct` are non-negative numbers.
  ```
  def apply_discount(price: float, pct: float) -> float:
      if price < 0 or pct < 0:
          raise ValueError("Price and percentage must be non-negative")
      return price - price * pct / 100
  ```
- **[LOW, new] line 5**: The new code adds type hints, which can improve code readability and maintainability but do not directly impact security.
  - Suggestion: Ensure that type hints are consistent and accurate throughout the codebase.
  ```
  def get_orders(user_id: int) -> tuple[list[tuple], float]:
  ```

## Maintainability
Verdict: **better**
The new version improves SQL query safety and code readability with type hints and a more concise sum calculation.

- **[HIGH, improved] line 7**: The old version is vulnerable to SQL injection due to string concatenation for the query. The new version uses parameterized queries to prevent this.
  - Suggestion: Keep using parameterized queries for all SQL operations.
  ```
  conn.execute("SELECT id, user_id, created_at, amount FROM orders WHERE user_id = ?", (user_id,)).fetchall()
  ```
- **[MEDIUM, improved] line 5**: The new version adds type hints, improving code readability and maintainability.
  - Suggestion: Continue adding type hints to all functions and variables where appropriate.
  ```
  def get_orders(user_id: int) -> tuple[list[tuple], float]:
  ```
- **[MEDIUM, improved] line 11**: The new version uses a generator expression with sum(), making the code more concise and potentially faster.
  - Suggestion: Use sum() with generator expressions for summing values in loops.
  ```
  total = sum(r[3] for r in rows)
  ```
- **[MEDIUM, improved] line 6**: The new version uses contextlib.closing to ensure the database connection is closed properly.
  - Suggestion: Use context managers for resource management to ensure proper cleanup.
  ```
  with closing(sqlite3.connect("shop.db")) as conn:
  ```
- **[LOW, unchanged] line 15**: The apply_discount function remains unchanged and is still clear.
  - Suggestion: Consider adding type hints if not already done (already done in the new version).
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
