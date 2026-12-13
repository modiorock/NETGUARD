
import psutil
import socket

print("=" * 40)
print("       NETGUARD - NETWORK INSPECTOR")
print("=" * 40)

interfaces = psutil.net_if_addrs()

for interface, addresses in interfaces.items():
    print(f"\nNetwork interface: {interface}")

    for address in addresses:
        if address.family == socket.AF_INET:
            print(f"IP Address: {address.address}")
            print(f"Subnet Mask: {address.netmask}")

print("\nNetwork inspection completed.")
