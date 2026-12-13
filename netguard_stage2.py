import subprocess
import ipaddress
import platform
import time
import socket
import psutil
import sqlite3
import os

from concurrent.futures import ThreadPoolExecutor, as_completed
from netguard_storage import save_device


# Scanner settings
MAX_THREADS = 50
MAX_NETWORK_SIZE = 1024

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "netguard.db")


def get_local_networks():
    """Detect the private IPv4 network associated with the best default route."""

    try:
        result = subprocess.run(
            ["route", "print", "-4"],
            capture_output=True,
            text=True,
            timeout=10
        )

        routes = []

        for line in result.stdout.splitlines():
            parts = line.split()

            if (
                len(parts) >= 5
                and parts[0] == "0.0.0.0"
                and parts[1] == "0.0.0.0"
            ):
                try:
                    interface_ip = ipaddress.IPv4Address(parts[3])
                    metric = int(parts[4])

                    if interface_ip.is_private:
                        routes.append((metric, str(interface_ip)))

                except ValueError:
                    continue

        if not routes:
            return []

        routes.sort(key=lambda route: route[0])

        for metric, interface_ip in routes:

            for interface, addresses in psutil.net_if_addrs().items():

                stats = psutil.net_if_stats().get(interface)

                if not stats or not stats.isup:
                    continue

                for address in addresses:

                    if address.family != socket.AF_INET:
                        continue

                    if address.address != interface_ip:
                        continue

                    if not address.netmask:
                        continue

                    network = ipaddress.ip_interface(
                        f"{address.address}/{address.netmask}"
                    ).network

                    if network.is_private:
                        return [network]

        return []

    except (subprocess.SubprocessError, OSError):
        return []


def check_device(ip):
    """Check whether a device responds to a ping request."""

    try:
        if platform.system().lower() == "windows":
            command = ["ping", "-n", "1", "-w", "500", str(ip)]
        else:
            command = ["ping", "-c", "1", "-W", "1", str(ip)]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=3
        )

        if result.returncode == 0:
            return str(ip)

    except (subprocess.TimeoutExpired, OSError):
        pass

    return None


def update_network_status(network, online_devices):
    """
    Update saved devices belonging to the scanned subnet.

    Devices that responded are ONLINE.
    Previously saved devices that did not respond are OFFLINE.
    """

    online_devices = set(online_devices)

    with sqlite3.connect(DB_PATH) as connection:

        cursor = connection.cursor()

        cursor.execute("SELECT ip_address FROM devices")
        saved_devices = cursor.fetchall()

        for row in saved_devices:

            saved_ip = row[0]

            try:
                address = ipaddress.ip_address(saved_ip)

                if address not in network:
                    continue

                if saved_ip in online_devices:
                    status = "ONLINE"
                else:
                    status = "OFFLINE"

                cursor.execute(
                    """
                    UPDATE devices
                    SET status = ?
                    WHERE ip_address = ?
                    """,
                    (status, saved_ip)
                )

            except ValueError:
                continue


def scan_network():
    """Scan the detected private network and update device statuses."""

    print("\n================================")
    print("       NETGUARD SCANNER")
    print("================================")

    print("\nDetecting local network...")

    networks = get_local_networks()

    if not networks:
        print("No suitable private network detected.")
        return []

    all_online_devices = []

    start_time = time.time()

    for network in networks:

        print(f"\nDetected network: {network}")

        if network.num_addresses > MAX_NETWORK_SIZE:
            print("Network is too large for automatic scanning.")
            continue

        print("Scanning for responding devices...\n")

        online_devices = []

        with ThreadPoolExecutor(
            max_workers=MAX_THREADS
        ) as executor:

            futures = {
                executor.submit(check_device, ip): ip
                for ip in network.hosts()
            }

            for future in as_completed(futures):

                try:
                    result = future.result()

                    if result:
                        online_devices.append(result)
                        all_online_devices.append(result)

                        save_device(result)

                        print(f"[ONLINE] {result}")

                except Exception as error:
                    print(f"[ERROR] {error}")

        update_network_status(network, online_devices)

        print("\nNetwork status updated.")

    all_online_devices = sorted(
        set(all_online_devices),
        key=ipaddress.ip_address
    )

    elapsed = time.time() - start_time

    print("\n================================")
    print("         SCAN COMPLETE")
    print("================================")

    print(f"Online devices: {len(all_online_devices)}")
    print(f"Time taken: {elapsed:.2f} seconds")

    if all_online_devices:
        print("\nResponding devices:")

        for device in all_online_devices:
            print(f" - {device}")

    else:
        print("\nNo responding devices found.")

    print("\n================================")

    return all_online_devices


if __name__ == "__main__":
    scan_network()