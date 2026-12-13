import sqlite3
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "netguard.db")


def save_device(ip, mac=None, hostname=None):
    """Save or update a discovered network device."""

    now = datetime.now().isoformat(timespec="seconds")

    # Treat missing information consistently.
    mac = mac if mac and mac.lower() != "unavailable" else None
    hostname = (
        hostname
        if hostname and hostname.lower() not in ("unknown", "unavailable")
        else None
    )

    with sqlite3.connect(DATABASE) as connection:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO devices (
                ip_address,
                mac_address,
                hostname,
                first_seen,
                last_seen,
                status
            )
            VALUES (?, ?, ?, ?, ?, 'ONLINE')

            ON CONFLICT(ip_address) DO UPDATE SET
                mac_address = COALESCE(
                    excluded.mac_address,
                    devices.mac_address
                ),
                hostname = COALESCE(
                    excluded.hostname,
                    devices.hostname
                ),
                last_seen = excluded.last_seen,
                status = 'ONLINE'
        """, (ip, mac, hostname, now, now))


def get_database_path():
    """Return the NETGUARD database location."""
    return DATABASE


if __name__ == "__main__":
    print("NETGUARD DEVICE STORAGE")
    print("Database:", DATABASE)
    print("Storage module ready.")