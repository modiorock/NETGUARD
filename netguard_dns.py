import socket
import time


WEBSITES = [
    "google.com",
    "microsoft.com",
    "openai.com"
]


def inspect_domain(website):
    try:
        start_time = time.perf_counter()

        addresses = socket.getaddrinfo(website, None)

        end_time = time.perf_counter()

        unique_ips = sorted({
            result[4][0] for result in addresses
        })

        elapsed = (end_time - start_time) * 1000

        return {
            "Domain": website,
            "Status": "SUCCESS",
            "IP Addresses": unique_ips,
            "Lookup Time (ms)": round(elapsed, 2)
        }

    except socket.gaierror:
        return {
            "Domain": website,
            "Status": "FAILED",
            "IP Addresses": [],
            "Lookup Time (ms)": None
        }


def inspect_domains(websites=None):
    if websites is None:
        websites = WEBSITES

    return [
        inspect_domain(website)
        for website in websites
    ]


if __name__ == "__main__":
    print("=" * 45)
    print("NETGUARD - DNS INSPECTOR")
    print("=" * 45)

    results = inspect_domains()

    for result in results:
        print(f"\nTesting: {result['Domain']}")
        print("DNS Status:", result["Status"])

        for ip in result["IP Addresses"]:
            print("IP Address:", ip)

        if result["Lookup Time (ms)"] is not None:
            print(
                "Lookup time:",
                result["Lookup Time (ms)"],
                "ms"
            )

    print("\nDNS inspection completed.")