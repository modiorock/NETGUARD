import os
import sqlite3
from datetime import datetime

from netguard_intelligence import analyze_saved_devices


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "netguard.db")


def get_connection():
    return sqlite3.connect(DB_PATH)


def initialize_alerts():
    """Create permanent security alert storage."""

    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS security_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ip_address TEXT NOT NULL,
                alert_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT DEFAULT 'OPEN',
                UNIQUE(ip_address, alert_type)
            )
        """)


def get_known_ips():
    """Return IP addresses already recorded before a scan."""

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT ip_address FROM devices
        """).fetchall()

    return {row[0] for row in rows}


def create_alert(ip, alert_type, severity, message):
    """Create an alert without duplicating existing alerts."""

    now = datetime.now().isoformat(timespec="seconds")

    with get_connection() as connection:

        cursor = connection.execute("""
            INSERT OR IGNORE INTO security_alerts (
                ip_address,
                alert_type,
                severity,
                message,
                created_at,
                status
            )
            VALUES (?, ?, ?, ?, ?, 'OPEN')
        """, (ip, alert_type, severity, message, now))

        return cursor.rowcount == 1


def run_risk_assessment(previous_ips=None):
    """Assess recorded devices and generate security alerts."""

    initialize_alerts()

    previous_ips = set(previous_ips or [])

    devices = analyze_saved_devices()

    alerts_created = 0

    for device in devices:

        ip = device.get("IP", "Unknown")
        device_type = device.get("Type", "Unknown")
        confidence = device.get("Confidence", "Low")

        if not ip or ip == "Unknown":
            continue

        # Detect newly discovered devices.
        if ip not in previous_ips:

            created = create_alert(
                ip,
                "NEW_DEVICE",
                "INFO",
                f"New device discovered on the network: {ip}"
            )

            alerts_created += int(created)

        # Flag unidentified devices.
        if device_type == "Unknown":

            created = create_alert(
                ip,
                "UNIDENTIFIED_DEVICE",
                "LOW",
                f"Device identity could not be established: {ip}"
            )

            alerts_created += int(created)

        # Flag weak identification evidence.
        elif confidence == "Low":

            created = create_alert(
                ip,
                "LOW_CONFIDENCE",
                "LOW",
                f"Identification evidence is limited for device: {ip}"
            )

            alerts_created += int(created)

    return {
        "devices_assessed": len(devices),
        "alerts_created": alerts_created,
        "open_alerts": get_open_alert_count()
    }


def get_open_alert_count():
    initialize_alerts()

    with get_connection() as connection:

        result = connection.execute("""
            SELECT COUNT(*)
            FROM security_alerts
            WHERE status = 'OPEN'
        """).fetchone()

    return result[0]


def get_alerts():
    initialize_alerts()

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT
                id,
                ip_address,
                alert_type,
                severity,
                message,
                created_at,
                status
            FROM security_alerts
            ORDER BY created_at DESC
        """).fetchall()

    return rows


if __name__ == "__main__":

    initialize_alerts()

    print("=================================")
    print("       NETGUARD RISK ENGINE")
    print("=================================")

    print("Alert storage initialized.")
    print("Open alerts:", get_open_alert_count())
    print("Risk engine ready.")