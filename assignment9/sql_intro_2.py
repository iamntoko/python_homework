from pathlib import Path
import sqlite3
import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "db" / "lesson.db"
OUTPUT_CSV = Path(__file__).resolve().parent / "order_summary.csv"

JOIN_QUERY = """
SELECT
    line_items.line_item_id,
    line_items.quantity,
    line_items.product_id,
    products.product_name,
    products.price
FROM line_items
JOIN products ON line_items.product_id = products.product_id
"""


def load_order_items(db_path: Path = DB_PATH) -> pd.DataFrame:
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        return pd.read_sql_query(JOIN_QUERY, conn)
    except sqlite3.Error as exc:
        print(f"SQLite error while reading lesson.db: {exc}")
        raise
    finally:
        if conn is not None:
            conn.close()


def main() -> None:
    df = load_order_items(DB_PATH)
    print("\n--- Joined DataFrame (First 5 Rows) ---")
    print(df.head(5))

    df["total"] = df["quantity"] * df["price"]
    print("\n--- With 'total' Column (First 5 Rows) ---")
    print(df.head(5))

    grouped_df = df.groupby("product_id").agg(
        {
            "line_item_id": "count",
            "total": "sum",
            "product_name": "first",
        }
    )
    print("\n--- Grouped by product_id (First 5 Rows) ---")
    print(grouped_df.head(5))

    sorted_df = grouped_df.sort_values(by="product_name", ascending=True)
    sorted_df.to_csv(OUTPUT_CSV, index=False)
    print(f"\nWrote sorted summary to: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
