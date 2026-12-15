"""
NETGUARD Desktop Agent — initial enrollment client.
This first version securely enrolls this Windows device with NETGUARD Cloud.
It does not yet upload scans or security telemetry.
"""
import json
import os
import platform
import socket
import sys
import urllib.error
import urllib.request
from pathlib import Path

import keyring

SERVICE_NAME = "NETGUARD"
ENROLLMENT_URL = (
    "https://xrkeqhlwjrkuytqhzvxd.supabase.co/"
    "functions/v1/netguard-device-enrollment-index-ts"
)


def load_publishable_key() -> str:
    key = os.environ.get("NETGUARD_SUPABASE_PUBLISHABLE_KEY")
    if key:
        return key.strip()

    try:
        import tomllib

        secrets_file = Path(__file__).resolve().parent / ".streamlit" / "secrets.toml"
        if secrets_file.exists():
            with secrets_file.open("rb") as file:
                secrets = tomllib.load(file)
            key = secrets.get("SUPABASE_PUBLISHABLE_KEY")
            if not key and isinstance(secrets.get("supabase"), dict):
                key = secrets["supabase"].get("SUPABASE_PUBLISHABLE_KEY")
            if key:
                return str(key).strip()
    except Exception:
        pass

    raise RuntimeError(
        "Supabase publishable key not found. Check .streamlit/secrets.toml "
        "or set NETGUARD_SUPABASE_PUBLISHABLE_KEY."
    )


def enroll_device() -> None:
    print("\nNETGUARD — Device Enrollment")
    print("----------------------------")
    publishable_key = load_publishable_key()
    enrollment_code = input("Enter the fresh enrollment code from your dashboard: ").strip()

    if not enrollment_code:
        print("No enrollment code entered. Nothing was sent.")
        return

    payload = {
        "enrollment_code": enrollment_code,
        "agent_name": "NETGUARD Desktop Agent",
        "hostname": socket.gethostname(),
        "operating_system": f"{platform.system()} {platform.release()}",
    }
    request = urllib.request.Request(
        ENROLLMENT_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "apikey": publishable_key},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        try:
            details = json.loads(error.read().decode("utf-8"))
            message = details.get("error", "Enrollment request was rejected.")
        except Exception:
            message = "Enrollment request was rejected."
        print(f"\nEnrollment failed: {message} (HTTP {error.code})")
        return
    except urllib.error.URLError:
        print("\nCould not reach NETGUARD Cloud. Check your internet connection.")
        return

    if not result.get("success"):
        print(f"\nEnrollment failed: {result.get('error', 'Unknown error')}")
        return

    agent_id = str(result["agent_id"])
    agent_token = str(result["agent_token"])
    try:
        keyring.set_password(SERVICE_NAME, agent_id, agent_token)
        keyring.set_password(SERVICE_NAME, "registered_agent_id", agent_id)
    except Exception as error:
        print(
            "\nCloud enrollment succeeded, but Windows Credential Manager "
            f"could not store the token ({type(error).__name__})."
        )
        print("Do not close this window until we resolve secure token storage.")
        return

    print("\nSUCCESS — this device is enrolled with NETGUARD Cloud.")
    print(f"Device ID: {agent_id}")
    print("Agent token: stored in Windows Credential Manager (not displayed).")
    print("\nThis completes enrollment. Scan/alert syncing is the next build.")


if __name__ == "__main__":
    try:
        enroll_device()
    except KeyboardInterrupt:
        print("\nEnrollment cancelled.")
        sys.exit(1)
    except Exception as error:
        print(f"\nSetup error: {error}")
        sys.exit(1)
