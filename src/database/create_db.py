from pathlib import Path
import sqlite3

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_FILE = PROJECT_ROOT / "src" / "database" / "schema.sql"
DB_FILE = PROJECT_ROOT / "data" / "dele_b1.db"


def main():
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    schema = SCHEMA_FILE.read_text(encoding="utf-8")

    with sqlite3.connect(DB_FILE) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(schema)

        tables = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        ).fetchall()

    print(f"Database created: {DB_FILE}")
    print("Tables:", [row[0] for row in tables])


if __name__ == "__main__":
    main()