import subprocess
import socket
import re
import ipaddress

from netguard_storage import save_device

NETWORK = ipaddress.ip_network("192.168.100.0/24")


def get_arp_table():
    devices = {}

    try:
        result = subprocess.run(
            ["arp", "-a"],
            capture_output=True,
            text=True,
            timeout=10
        )

        for line in result.stdout.splitlines():
            match = re.search(
                r"(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F:-]{17})",
                line
            )

            if match:
                ip = match.group(1)
                mac = match.group(2).replace("-", ":").lower()
                devices[ip] = mac

    except (subprocess.SubprocessError, OSError) as error:
        print("ARP error:", error)

    return devices


def identify_device(ip, arp_table):
    mac = arp_table.get(ip)

    try:
        hostname = socket.gethostbyaddr(ip)[0]
    except (socket.herror, socket.gaierror, OSError):
        hostname = None

    return {
        "IP": ip,
        "MAC": mac,
        "HOSTNAME": hostname
    }


def identify_devices(targets):
    arp_table = get_arp_table()
    identified = []

    for target in targets:
        try:
            ip_obj = ipaddress.ip_address(target)

            if ip_obj not in NETWORK:
                continue

            ip = str(ip_obj)

        except ValueError:
            continue

        device = identify_device(ip, arp_table)

        save_device(
            device["IP"],
            device["MAC"],
            device["HOSTNAME"]
        )

        identified.append(device)

    return identified


if __name__ == "__main__":
    print("=" * 55)
    print("NETGUARD - DEVICE IDENTIFICATION")
    print("=" * 55)

    targets = ["192.168.100.1"]

    results = identify_devices(targets)

    for device in results:
        print("-" * 45)
        print("IP ADDRESS :", device["IP"])
        print("MAC ADDRESS:", device["MAC"] or "Not available")
        print("HOSTNAME   :", device["HOSTNAME"] or "Unknown")

    print("\nIDENTIFICATION COMPLETE")