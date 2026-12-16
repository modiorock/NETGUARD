"""NETGUARD Desktop Agent: enrollment and 60-second cloud heartbeat."""
import json, os, platform, socket, sys, time, urllib.error, urllib.request
from pathlib import Path
import keyring

SERVICE = "NETGUARD"
BASE = "https://xrkeqhlwjrkuytqhzvxd.supabase.co/functions/v1/"
ENROLL_URL = BASE + "netguard-device-enrollment-index-ts"
HEARTBEAT_URL = BASE + "netguard-agent-heartbeat"
INTERVAL = 60

def load_key():
    key = os.environ.get("NETGUARD_SUPABASE_PUBLISHABLE_KEY")
    if key:
        return key.strip()
    try:
        import tomllib
        p = Path(__file__).resolve().parent / ".streamlit" / "secrets.toml"
        if p.exists():
            with p.open("rb") as f:
                s = tomllib.load(f)
            key = s.get("SUPABASE_PUBLISHABLE_KEY")
            if not key and isinstance(s.get("supabase"), dict):
                key = s["supabase"].get("SUPABASE_PUBLISHABLE_KEY")
            if key:
                return str(key).strip()
    except Exception:
        pass
    raise RuntimeError("Supabase publishable key not found in local secrets or environment.")

def post(url, payload, headers, timeout=20):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", **headers}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

def credentials():
    aid = keyring.get_password(SERVICE, "registered_agent_id")
    return aid, keyring.get_password(SERVICE, aid) if aid else None

def enroll(pubkey):
    code = input("Enter a fresh enrollment code from your dashboard: ").strip()
    if not code:
        print("No code entered.")
        return False
    payload = {
        "enrollment_code": code,
        "agent_name": "NETGUARD Desktop Agent",
        "hostname": socket.gethostname(),
        "operating_system": f"{platform.system()} {platform.release()}",
    }
    try:
        result = post(ENROLL_URL, payload, {"apikey": pubkey})
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read().decode()).get("error", "Request rejected.")
        except Exception:
            msg = "Request rejected."
        print(f"Enrollment failed: {msg} (HTTP {e.code})")
        return False
    except urllib.error.URLError:
        print("Could not reach NETGUARD Cloud.")
        return False
    if not result.get("success"):
        print("Enrollment failed:", result.get("error", "Unknown error"))
        return False
    aid, token = str(result["agent_id"]), str(result["agent_token"])
    try:
        keyring.set_password(SERVICE, aid, token)
        keyring.set_password(SERVICE, "registered_agent_id", aid)
    except Exception as e:
        print("Cloud enrollment succeeded, but secure token storage failed:", type(e).__name__)
        print("Do not enroll again until this is resolved.")
        return False
    print("Enrollment successful. Token saved in Windows Credential Manager.")
    return True

def heartbeat(aid, token, pubkey):
    try:
        result = post(
            HEARTBEAT_URL, {"agent_id": aid},
            {"apikey": pubkey, "x-agent-token": token}
        )
        if result.get("success"):
            print(f"[{time.strftime('%H:%M:%S')}] Cloud heartbeat OK — device online.")
            return
        print(f"[{time.strftime('%H:%M:%S')}] Heartbeat rejected: {result}")
    except urllib.error.HTTPError as e:
        print(f"[{time.strftime('%H:%M:%S')}] Heartbeat HTTP error {e.code}; check function logs.")
    except (urllib.error.URLError, TimeoutError, OSError):
        print(f"[{time.strftime('%H:%M:%S')}] Cloud/network unavailable; will retry.")
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] Heartbeat error: {type(e).__name__}; will retry.")

def main():
    print("\nNETGUARD Desktop Agent")
    pubkey = load_key()
    aid, token = credentials()
    if not aid or not token:
        print("No saved registration found.")
        if not enroll(pubkey):
            return
        aid, token = credentials()
    if not aid or not token:
        raise RuntimeError("Device credentials are missing.")
    print("Registered device:", aid)
    print("Heartbeat every 60 seconds. Press Ctrl+C to stop.")
    while True:
        heartbeat(aid, token, pubkey)
        time.sleep(INTERVAL)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nNETGUARD agent stopped.")
    except Exception as e:
        print(f"Agent startup error: {type(e).__name__}: {e}")
        sys.exit(1)
