import ipaddress
import sqlite3
import os
import subprocess
import socket
import psutil

# ==========================================
# NETGUARD DEVICE INTELLIGENCE 2.0
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "netguard.db")


def get_default_gateway():
    """Identify the Windows default gateway."""

    try:
        result = subprocess.run(
            ["route", "print", "-4"],
            capture_output=True,
            text=True,
            timeout=10
        )

        gateways = []

        for line in result.stdout.splitlines():
            parts = line.split()

            if (
                len(parts) >= 5
                and parts[0] == "0.0.0.0"
                and parts[1] == "0.0.0.0"
            ):
                try:
                    gateway = str(ipaddress.IPv4Address(parts[2]))
                    metric = int(parts[-1])
                    gateways.append((metric, gateway))

                except ValueError:
                    continue

        if gateways:
            return min(gateways)[1]

    except (subprocess.SubprocessError, OSError):
        pass

    return None


def get_local_addresses():
    """Collect IPv4 addresses assigned to this computer."""

    addresses = {}

    try:
        for interface, interface_addresses in psutil.net_if_addrs().items():

            stats = psutil.net_if_stats().get(interface)

            if not stats or not stats.isup:
                continue

            for address in interface_addresses:

                if address.family != socket.AF_INET:
                    continue

                try:
                    ip = ipaddress.IPv4Address(address.address)

                    if ip.is_loopback:
                        continue

                    addresses[str(ip)] = interface

                except ValueError:
                    continue

    except Exception:
        pass

    return addresses


def resolve_hostname(ip):
    """Attempt to discover a device hostname using reverse DNS."""

    try:
        hostname = socket.gethostbyaddr(ip)[0]

        if hostname:
            return hostname

    except (socket.herror, socket.gaierror, OSError):
        pass

    return None


def classify_device(ip, mac=None, hostname=None):
    """Classify a device using available identification evidence."""

    device_type = "Unknown"
    manufacturer = "Unknown"
    confidence = "Low"
    reason = "Insufficient identification data"

    try:
        address = ipaddress.ip_address(ip)

        if address.is_loopback:
            return {
                "type": "This computer",
                "manufacturer": "Local device",
                "confidence": "High",
                "reason": "Loopback IP address"
            }

    except ValueError:
        return {
            "type": "Unknown",
            "manufacturer": "Unknown",
            "confidence": "Low",
            "reason": "Invalid IP address"
        }

    # Check whether this IP belongs to this computer.
    local_addresses = get_local_addresses()

    if ip in local_addresses:
        interface = local_addresses[ip]

        return {
            "type": "This computer / Network adapter",
            "manufacturer": "Local device",
            "confidence": "High",
            "reason": f"IP assigned to local interface: {interface}"
        }

    # Identify the default gateway.
    gateway = get_default_gateway()

    if gateway and ip == gateway:
        return {
            "type": "Router / Gateway",
            "manufacturer": "Unknown",
            "confidence": "High",
            "reason": "Matches Windows default gateway"
        }

    # Analyse hostname evidence.
    host = (hostname or "").lower()

    if any(word in host for word in ["iphone", "ipad"]):
        device_type = "Apple mobile device"
        confidence = "Medium"
        reason = "Hostname suggests an Apple mobile device"

    elif any(word in host for word in [
        "android", "samsung", "redmi", "xiaomi"
    ]):
        device_type = "Android device"
        confidence = "Medium"
        reason = "Hostname suggests an Android device"

    elif any(word in host for word in [
        "router", "gateway"
    ]):
        device_type = "Router / Gateway"
        confidence = "Medium"
        reason = "Hostname suggests network equipment"

    elif host:
        device_type = "Computer / Other"
        confidence = "Low"
        reason = "Hostname discovered but device type uncertain"

    return {
        "type": device_type,
        "manufacturer": manufacturer,
        "confidence": confidence,
        "reason": reason
    }


def get_saved_devices():
    """Retrieve saved devices from the NETGUARD database."""

    with sqlite3.connect(DATABASE) as connection:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                ip_address,
                mac_address,
                hostname,
                first_seen,
                last_seen,
                status
            FROM devices
            ORDER BY last_seen DESC
        """)

        return cursor.fetchall()


def analyze_saved_devices():
    """Analyse saved devices and generate intelligence reports."""

    devices = get_saved_devices()
    results = []

    for ip, mac, hostname, first_seen, last_seen, status in devices:

        # Attempt hostname discovery if none is saved.
        if not hostname or hostname.lower() == "unknown":
            discovered_hostname = resolve_hostname(ip)

            if discovered_hostname:
                hostname = discovered_hostname

        intelligence = classify_device(ip, mac, hostname)

        results.append({
            "IP": ip,
            "MAC": mac or "Unavailable",
            "Hostname": hostname or "Unknown",
            "Type": intelligence["type"],
            "Manufacturer": intelligence["manufacturer"],
            "Confidence": intelligence["confidence"],
            "Reason": intelligence["reason"],
            "Status": status,
            "First Seen": first_seen,
            "Last Seen": last_seen
        })

    return results


if __name__ == "__main__":

    print("=" * 55)
    print("       NETGUARD DEVICE INTELLIGENCE 2.0")
    print("=" * 55)

    devices = analyze_saved_devices()

    if not devices:
        print("No saved devices found.")

    for device in devices:

        print("\nIP:", device["IP"])
        print("MAC:", device["MAC"])
        print("Hostname:", device["Hostname"])
        print("Type:", device["Type"])
        print("Manufacturer:", device["Manufacturer"])
        print("Confidence:", device["Confidence"])
        print("Status:", device["Status"])
        print("Reason:", device["Reason"])

    print("\nAnalysis completed.")
    print("=" * 55)