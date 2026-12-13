import subprocess
import json


def run_powershell(command):
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            timeout=20
        )

        if result.returncode == 0:
            return result.stdout.strip()

        return None

    except (subprocess.SubprocessError, OSError):
        return None


def get_firewall_status():

    command = (
        "Get-NetFirewallProfile | "
        "Select-Object Name, Enabled | ConvertTo-Json -Compress"
    )

    output = run_powershell(command)

    if not output:
        return []

    try:
        profiles = json.loads(output)

        if isinstance(profiles, dict):
            profiles = [profiles]

        return [
            {
                "Profile": profile.get("Name", "Unknown"),
                "Enabled": profile.get("Enabled", False)
            }
            for profile in profiles
        ]

    except (json.JSONDecodeError, AttributeError):
        return []


def get_defender_status():

    command = (
        "Get-MpComputerStatus | "
        "Select-Object AntivirusEnabled, "
        "RealTimeProtectionEnabled, "
        "AntispywareEnabled | ConvertTo-Json -Compress"
    )

    output = run_powershell(command)

    if not output:
        return {}

    try:
        return json.loads(output)

    except json.JSONDecodeError:
        return {}


def get_security_status():

    return {
        "firewall": get_firewall_status(),
        "defender": get_defender_status()
    }


if __name__ == "__main__":

    print("=" * 50)
    print("NETGUARD - SECURITY INSPECTOR")
    print("=" * 50)

    security = get_security_status()

    print("\nWINDOWS FIREWALL")

    for profile in security["firewall"]:
        status = "ON" if profile["Enabled"] else "OFF"
        print(f'{profile["Profile"]}: {status}')

    print("\nMICROSOFT DEFENDER")

    for setting, value in security["defender"].items():
        print(f"{setting}: {value}")

    print("\nInspection completed.")
    print("No security settings were changed.")

    print("=" * 50)