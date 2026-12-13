
import subprocess

gateway = "192.168.100.1"

print("NETGUARD - CONNECTIVITY TEST")
print("-" * 35)

print(f"Testing router: {gateway}")

result = subprocess.run(
    ["ping", "-n", "2", gateway],
    capture_output=True,
    text=True
)

if result.returncode == 0:
    print("STATUS: Router is reachable")
else:
    print("STATUS: No ping response")

print("\nTest completed.")
