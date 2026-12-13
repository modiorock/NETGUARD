
import sqlite3
from datetime import datetime

DATABASE = "netguard.db"

def create_database():

    connection = sqlite3.connect(DATABASE)

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ip_address TEXT NOT NULL,
            mac_address TEXT,
            hostname TEXT,
            first_seen TEXT NOT NULL,
            last_seen TEXT NOT NULL,
            status TEXT DEFAULT 'ONLINE'
        )
    """)

    connection.commit()
    connection.close()

    print("[SUCCESS] NETGUARD database created.")
    print("[SUCCESS] Device table initialized.")

if __name__ == "__main__":
    create_database()