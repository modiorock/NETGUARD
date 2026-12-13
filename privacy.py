import subprocess


def run_command(command):
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=15
        )

        if result.returncode == 0:
            return result.stdout.strip()

        return result.stderr.strip() or "Information unavailable."

    except (subprocess.SubprocessError, OSError) as error:
        return f"Error: {error}"


def get_wifi_information():
    return run_command([
        "netsh", "wlan", "show", "interfaces"
    ])


def get_mac_information():
    return run_command([
        "getmac", "/v"
    ])


def get_privacy_status():
    return {
        "wifi": get_wifi_information(),
        "mac": get_mac_information(),
        "reminder": (
            "Random hardware addresses can reduce tracking "
            "across different Wi-Fi networks. Your router "
            "can still see your active connection."
        )
    }


if __name__ == "__main__":
    print("=" * 45)
    print("NETGUARD - PRIVACY AUDIT")
    print("=" * 45)

    audit = get_privacy_status()

    print("\n[1] NETWORK INTERFACES")
    print(audit["wifi"] or "No Wi-Fi details available.")

    print("\n[2] MAC ADDRESS INFORMATION")
    print(audit["mac"] or "No MAC information available.")

    print("\n[3] PRIVACY REMINDER")
    print(audit["reminder"])

    print("\nAudit completed.")
    print("=" * 45)