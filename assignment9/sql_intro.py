from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().parent.parent / "db" / "magazines.db"

CREATE_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS publishers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS magazines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    publisher_id INTEGER NOT NULL,
    FOREIGN KEY (publisher_id) REFERENCES publishers (id)
);

CREATE TABLE IF NOT EXISTS subscribers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    address TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS subscriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subscriber_id INTEGER NOT NULL,
    magazine_id INTEGER NOT NULL,
    expiration_date TEXT NOT NULL,
    FOREIGN KEY (subscriber_id) REFERENCES subscribers (id),
    FOREIGN KEY (magazine_id) REFERENCES magazines (id)
);
"""


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = 1")
    return conn


def create_tables(conn: sqlite3.Connection) -> None:
    try:
        cursor = conn.cursor()
        cursor.executescript(CREATE_TABLES_SQL)
    except sqlite3.Error as exc:
        print(f"Error creating tables: {exc}")
        raise


def add_publisher(conn: sqlite3.Connection, name: str) -> int | None:
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM publishers WHERE name = ?", (name,))
        row = cursor.fetchone()
        if row:
            return row[0]
        cursor.execute("INSERT INTO publishers (name) VALUES (?)", (name,))
        return cursor.lastrowid
    except sqlite3.Error as exc:
        print(f"Error adding publisher '{name}': {exc}")
        return None


def add_magazine(conn: sqlite3.Connection, name: str, publisher_id: int) -> int | None:
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM magazines WHERE name = ?", (name,))
        row = cursor.fetchone()
        if row:
            return row[0]
        cursor.execute(
            "INSERT INTO magazines (name, publisher_id) VALUES (?, ?)",
            (name, publisher_id),
        )
        return cursor.lastrowid
    except sqlite3.Error as exc:
        print(f"Error adding magazine '{name}': {exc}")
        return None


def add_subscriber(conn: sqlite3.Connection, name: str, address: str) -> int | None:
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM subscribers WHERE name = ? AND address = ?",
            (name, address),
        )
        row = cursor.fetchone()
        if row:
            return row[0]
        cursor.execute(
            "INSERT INTO subscribers (name, address) VALUES (?, ?)",
            (name, address),
        )
        return cursor.lastrowid
    except sqlite3.Error as exc:
        print(f"Error adding subscriber '{name}': {exc}")
        return None


def add_subscription(
    conn: sqlite3.Connection,
    subscriber_id: int,
    magazine_id: int,
    expiration_date: str,
) -> int | None:
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id FROM subscriptions
            WHERE subscriber_id = ? AND magazine_id = ? AND expiration_date = ?
            """,
            (subscriber_id, magazine_id, expiration_date),
        )
        row = cursor.fetchone()
        if row:
            return row[0]
        cursor.execute(
            """
            INSERT INTO subscriptions (subscriber_id, magazine_id, expiration_date)
            VALUES (?, ?, ?)
            """,
            (subscriber_id, magazine_id, expiration_date),
        )
        return cursor.lastrowid
    except sqlite3.Error as exc:
        print(f"Error adding subscription: {exc}")
        return None


def seed_sample_data(conn: sqlite3.Connection) -> None:
    pub1_id = add_publisher(conn, "Horizon Media Group")
    pub2_id = add_publisher(conn, "Atlas Science Press")
    pub3_id = add_publisher(conn, "Harbor Lifestyle Publishing")

    if not all([pub1_id, pub2_id, pub3_id]):
        raise RuntimeError("Failed to create or retrieve all publishers.")

    mag1_id = add_magazine(conn, "Tech Frontier", pub1_id)
    mag2_id = add_magazine(conn, "Cosmos & Lab", pub2_id)
    mag3_id = add_magazine(conn, "Coastal Living Today", pub3_id)

    if not all([mag1_id, mag2_id, mag3_id]):
        raise RuntimeError("Failed to create or retrieve all magazines.")

    sub1_id = add_subscriber(conn, "Jordan Taylor", "101 Oak St, Austin, TX")
    sub2_id = add_subscriber(conn, "Jordan Taylor", "402 Pine Ave, Seattle, WA")
    sub3_id = add_subscriber(conn, "Maya Lin", "88 Elm Rd, Denver, CO")

    if not all([sub1_id, sub2_id, sub3_id]):
        raise RuntimeError("Failed to create or retrieve all subscribers.")

    add_subscription(conn, sub1_id, mag1_id, "2027-06-30")
    add_subscription(conn, sub2_id, mag2_id, "2027-09-15")
    add_subscription(conn, sub3_id, mag3_id, "2027-12-01")


def fetch_all_subscribers(conn: sqlite3.Connection) -> list[tuple]:
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, address FROM subscribers")
        return cursor.fetchall()
    except sqlite3.Error as exc:
        print(f"Error querying subscribers: {exc}")
        return []


def fetch_magazines_sorted_by_name(conn: sqlite3.Connection) -> list[tuple]:
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, name, publisher_id FROM magazines ORDER BY name ASC"
        )
        return cursor.fetchall()
    except sqlite3.Error as exc:
        print(f"Error querying magazines sorted by name: {exc}")
        return []


def fetch_magazines_by_publisher(
    conn: sqlite3.Connection, publisher_name: str
) -> list[tuple]:
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT m.id, m.name, p.name AS publisher_name
            FROM magazines m
            JOIN publishers p ON m.publisher_id = p.id
            WHERE p.name = ?
            ORDER BY m.name ASC
            """,
            (publisher_name,),
        )
        return cursor.fetchall()
    except sqlite3.Error as exc:
        print(f"Error querying magazines for publisher '{publisher_name}': {exc}")
        return []


def run_queries(conn: sqlite3.Connection) -> None:
    print("\n--- All Subscribers ---")
    for row in fetch_all_subscribers(conn):
        print(row)

    print("\n--- All Magazines (Sorted by Name) ---")
    for row in fetch_magazines_sorted_by_name(conn):
        print(row)

    target_publisher = "Horizon Media Group"
    print(f"\n--- Magazines for Publisher: {target_publisher} ---")
    for row in fetch_magazines_by_publisher(conn, target_publisher):
        print(row)


def main() -> None:
    conn = None
    try:
        conn = get_connection(DB_PATH)
        create_tables(conn)
        seed_sample_data(conn)
        conn.commit()
        run_queries(conn)
    except sqlite3.Error as exc:
        print(f"SQLite transaction error: {exc}")
        if conn is not None:
            conn.rollback()
    finally:
        if conn is not None:
            conn.close()
            print("Database connection closed.")


if __name__ == "__main__":
    main()