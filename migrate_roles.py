
import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).resolve().parent / "trustvault.db"

connection = sqlite3.connect(DATABASE_PATH)

try:
    cursor = connection.cursor()

    cursor.execute("PRAGMA table_info(users)")
    columns = [column[1] for column in cursor.fetchall()]

    if "role" not in columns:
        cursor.execute(
            "ALTER TABLE users ADD COLUMN role VARCHAR(20) NOT NULL DEFAULT 'user'"
        )
        connection.commit()
        print("SUCCESS: Role column added.")
    else:
        print("INFO: Role column already exists. No changes needed.")

    cursor.execute("SELECT COUNT(*) FROM users")
    print("Existing user accounts:", cursor.fetchone()[0])

    cursor.execute("SELECT role, COUNT(*) FROM users GROUP BY role")
    print("Account roles:", cursor.fetchall())

except Exception:
    connection.rollback()
    raise

finally:
    connection.close()
