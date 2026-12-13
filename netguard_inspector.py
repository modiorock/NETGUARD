import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "netguard.db")


def get_device_list():
    connection = sqlite3.connect(DATABASE)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT ip_address, hostname, status
            FROM devices
            ORDER BY last_seen DESC
        """)

        return cursor.fetchall()

    finally:
        connection.close()


def inspect_device(ip_address):
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id,
                ip_address,
                mac_address,
                hostname,
                first_seen,
                last_seen,
                status
            FROM devices
            WHERE ip_address = ?
        """, (ip_address,))

        device = cursor.fetchone()

        return dict(device) if device else None

    finally:
        connection.close()


if __name__ == "__main__":
    print("=" * 50)
    print("NETGUARD - DEVICE INSPECTOR")
    print("=" * 50)

    devices = get_device_list()

    if not devices:
        print("No devices recorded.")

    for device in devices:
        print("\nIP:", device[0])
        print("Hostname:", device[1] or "Unknown")
        print("Status:", device[2])

        details = inspect_device(device[0])

        if details:
            print("MAC:", details["mac_address"] or "Unavailable")
            print("First Seen:", details["first_seen"])
            print("Last Seen:", details["last_seen"])

    print("\nInspection completed.")