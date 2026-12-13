
import subprocess
import ipaddress
import platform

print("=" * 45)
print("       NETGUARD - DEVICE SCANNER")
print("=" * 45)

network = ipaddress.ip_network(
    "192.168.100.0/24",
    strict=False
)

print(f"\nScanning network: {network}")
print("Checking devices responding to ping...\n")

online_devices = []

for ip in network.hosts():
    result = subprocess.run(
        ["ping", "-n", "1", "-w", "500", str(ip)],
        capture_output=True,
        text=True
    )

    if result.returncode == 0:
        online_devices.append(str(ip))
        print(f"[ONLINE] {ip}")

print("\n" + "=" * 45)
print(f"Scan completed.")
print(f"Devices responding: {len(online_devices)}")
print("=" * 45)
