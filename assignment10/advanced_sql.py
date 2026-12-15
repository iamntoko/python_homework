import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "db" / "lesson.db"


def main() -> None:
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("PRAGMA foreign_keys = 1")
        cursor = conn.cursor()

        # Task 1: Complex JOINs with Aggregation
        
        task1_query = """
            SELECT o.order_id, SUM(p.price * li.quantity) AS total_price
            FROM orders o
            JOIN line_items li ON o.order_id = li.order_id
            JOIN products p ON li.product_id = p.product_id
            GROUP BY o.order_id
            ORDER BY o.order_id
            LIMIT 5;
        """
        task1_rows = cursor.execute(task1_query).fetchall()
        print("--- Task 1: First 5 Orders Total Price ---")
        for order_id, total_price in task1_rows:
            print(f"Order {order_id}: ${total_price:.2f}")

        # Task 2: Understanding Subqueries
        
        task2_query = """
            SELECT c.customer_name, AVG(sub.total_price) AS average_total_price
            FROM customers c
            LEFT JOIN (
                SELECT o.customer_id AS customer_id_b, SUM(p.price * li.quantity) AS total_price
                FROM orders o
                JOIN line_items li ON o.order_id = li.order_id
                JOIN products p ON li.product_id = p.product_id
                GROUP BY o.order_id
            ) sub ON c.customer_id = sub.customer_id_b
            GROUP BY c.customer_id;
        """
        task2_rows = cursor.execute(task2_query).fetchall()
        print("\n--- Task 2: Average Order Price per Customer ---")
        for customer_name, avg_price in task2_rows:
            if avg_price is None:
                print(f"{customer_name}: No orders")
            else:
                print(f"{customer_name}: ${avg_price:.2f}")
        
        # Task 3: An Insert Transaction Based on Data
        
        with conn:
            customer_row = cursor.execute(
                "SELECT customer_id FROM customers WHERE customer_name = ?;",
                ("Perez and Sons",),
            ).fetchone()
            if customer_row is None:
                raise ValueError("Customer 'Perez and Sons' not found.")
            customer_id = customer_row[0]

            employee_row = cursor.execute(
                "SELECT employee_id FROM employees WHERE first_name = ? AND last_name = ?;",
                ("Miranda", "Harris"),
            ).fetchone()
            if employee_row is None:
                raise ValueError("Employee 'Miranda Harris' not found.")
            employee_id = employee_row[0]

            cheapest_products = cursor.execute(
                "SELECT product_id FROM products ORDER BY price ASC LIMIT 5;"
            ).fetchall()
            if len(cheapest_products) < 5:
                raise ValueError("Fewer than 5 products found in products table.")

            new_order_row = cursor.execute(
                """
                INSERT INTO orders (customer_id, employee_id)
                VALUES (?, ?)
                RETURNING order_id;
                """,
                (customer_id, employee_id),
            ).fetchone()
            order_id = new_order_row[0]

            line_item_rows = [(order_id, row[0], 10) for row in cheapest_products]
            cursor.executemany(
                "INSERT INTO line_items (order_id, product_id, quantity) VALUES (?, ?, ?);",
                line_item_rows,
            )

        task3_query = """
            SELECT li.line_item_id, li.quantity, p.product_name
            FROM line_items li
            JOIN products p ON li.product_id = p.product_id
            WHERE li.order_id = ?
            ORDER BY li.line_item_id;
        """
        task3_rows = cursor.execute(task3_query, (order_id,)).fetchall()
        print(f"\n--- Task 3: Line Items for Order {order_id} ---")
        for line_item_id, quantity, product_name in task3_rows:
            print(f"Line Item {line_item_id}: {quantity} x {product_name}")
            
        # Task 4: Aggregation with HAVING

        task4_query = """
            SELECT e.employee_id, e.first_name, e.last_name, COUNT(o.order_id) AS order_count
            FROM employees e
            JOIN orders o ON e.employee_id = o.employee_id
            GROUP BY e.employee_id
            HAVING COUNT(o.order_id) > 5;
        """
        task4_rows = cursor.execute(task4_query).fetchall()
        print("\n--- Task 4: Employees with More Than 5 Orders ---")
        for employee_id, first_name, last_name, order_count in task4_rows:
            print(f"Employee {employee_id} ({first_name} {last_name}): {order_count} orders")
            
    finally:
        conn.close()


if __name__ == "__main__":
    main()
