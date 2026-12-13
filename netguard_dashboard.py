import os
import socket
import sqlite3
import ipaddress

import pandas as pd
import psutil
import streamlit as st

# ============================================================
# NETGUARD - NETWORK INTELLIGENCE & SECURITY DASHBOARD
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "netguard.db")
os.chdir(BASE_DIR)

from netguard_stage2 import scan_network, get_local_networks
from netguard_identify import identify_devices
from netguard_inspector import get_device_list, inspect_device
from netguard_dns import inspect_domains
from netguard_intelligence import analyze_saved_devices
from netguard_risk import (
    initialize_alerts,
    get_known_ips,
    run_risk_assessment,
    get_alerts,
    get_open_alert_count,
)
from security import get_security_status
from privacy import get_privacy_status

st.set_page_config(page_title="NETGUARD", page_icon="🛡️", layout="wide")
st.title("🛡️ NETGUARD")
st.caption("Network Intelligence & Security Dashboard")
initialize_alerts()


def get_local_interfaces():
    """Return local IPv4 addresses mapped to their interface names."""
    interfaces = {}
    try:
        for interface, addresses in psutil.net_if_addrs().items():
            for address in addresses:
                if address.family == socket.AF_INET:
                    try:
                        ipaddress.ip_address(address.address)
                        interfaces[address.address] = interface
                    except ValueError:
                        continue
    except Exception:
        pass
    return interfaces


def classify_device_interface(ip):
    interfaces = get_local_interfaces()
    if ip not in interfaces:
        return "Network Device"
    interface = interfaces[ip]
    virtual_keywords = (
        "virtual", "vethernet", "vmware", "virtualbox",
        "memu", "hyper-v", "wsl",
    )
    if any(word in interface.lower() for word in virtual_keywords):
        return "This Computer - Virtual Adapter"
    return "This Computer - Local Adapter"


def get_devices():
    with sqlite3.connect(DB_PATH) as connection:
        rows = connection.execute("""
            SELECT ip_address, mac_address, hostname, last_seen, status
            FROM devices
            ORDER BY last_seen DESC
        """).fetchall()
    return pd.DataFrame(
        rows,
        columns=["IP Address", "MAC Address", "Hostname", "Last Seen", "Status"],
    )


def get_network_information():
    try:
        networks = get_local_networks()
        if networks:
            return ", ".join(str(network) for network in networks)
        return "No private network detected"
    except Exception as error:
        return f"Network detection unavailable: {error}"


def prepare_device_table(devices):
    if devices.empty:
        return devices.copy()
    display = devices.copy()
    display["Device Type"] = display["IP Address"].apply(classify_device_interface)

    def display_status(status):
        if status == "ONLINE":
            return "🟢 ONLINE"
        if status == "OFFLINE":
            return "🟡 NO PING RESPONSE"
        return "⚪ UNKNOWN"

    display["Status"] = display["Status"].apply(display_status)
    display["MAC Address"] = display["MAC Address"].fillna("Unavailable")
    display["Hostname"] = display["Hostname"].fillna("Unknown")
    display["Last Seen"] = display["Last Seen"].fillna("Not recorded")
    return display[[
        "IP Address", "MAC Address", "Hostname", "Device Type", "Last Seen", "Status",
    ]]


def show_device_table(devices):
    if devices.empty:
        st.info("No devices have been recorded yet.")
    else:
        st.dataframe(prepare_device_table(devices), width="stretch", hide_index=True)


def show_alert_table(alerts, limit=None):
    if not alerts:
        st.success("No security alerts recorded.")
        return
    columns = [
        "ID", "IP Address", "Alert Type", "Severity",
        "Message", "Created At", "Status",
    ]
    frame = pd.DataFrame(alerts, columns=columns)
    if limit is not None:
        frame = frame.head(limit)
    st.dataframe(frame, width="stretch", hide_index=True)


def show_value(label, value):
    if value is True:
        st.success(f"{label}: ON")
    elif value is False:
        st.error(f"{label}: OFF")
    else:
        st.info(f"{label}: {value}")


# SIDEBAR NAVIGATION
st.sidebar.title("🛡️ NETGUARD")
st.sidebar.caption("Network monitoring and local security tools")
page = st.sidebar.radio(
    "Select Module",
    [
        "Overview", "Device Scanner", "Device Identification",
        "Device Intelligence", "Device Inspector", "Device History",
        "DNS Inspector", "Security Centre", "Privacy Monitor",
    ],
)
st.sidebar.divider()
st.sidebar.caption("NETGUARD runs local checks on this computer.")


# 1. NETWORK OVERVIEW
if page == "Overview":
    st.header("Network Overview")
    devices = get_devices()
    total = len(devices)
    online = int((devices["Status"] == "ONLINE").sum()) if total else 0
    no_ping = int((devices["Status"] == "OFFLINE").sum()) if total else 0
    unknown = total - online - no_ping

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Recorded Devices", total)
    c2.metric("🟢 Responding", online)
    c3.metric("🟡 No Ping Response", no_ping)
    c4.metric("🚨 Open Alerts", get_open_alert_count())

    st.subheader("Detected Local Network")
    st.info(get_network_information())
    st.subheader("Device Availability")
    a, b, c = st.columns(3)
    a.metric("Responding", online)
    b.metric("No Ping Response", no_ping)
    c.metric("Unknown", unknown)

    st.subheader("Recorded Devices")
    show_device_table(devices)
    st.subheader("Recent Security Alerts")
    show_alert_table(get_alerts(), limit=10)
    st.caption(
        "A device marked 'No Ping Response' may still be connected. Some devices "
        "or firewalls block ICMP ping. This is not proof that a device is disconnected."
    )


# 2. DEVICE SCANNER
elif page == "Device Scanner":
    st.header("Network Device Scanner")
    st.write("**Detected network:**", get_network_information())
    st.caption(
        "Scans the detected local network using ping. Use only on networks "
        "you are authorised to monitor."
    )

    if st.button("🛡️ Scan Network", type="primary"):
        with st.spinner("Scanning your authorised local network..."):
            try:
                previous_ips = get_known_ips()
                results = scan_network()
                assessment = run_risk_assessment(previous_ips)
                st.success(f"Scan completed. {len(results)} device(s) responded to ping.")

                current = get_devices()
                online_count = int((current["Status"] == "ONLINE").sum()) if not current.empty else 0
                no_ping_count = int((current["Status"] == "OFFLINE").sum()) if not current.empty else 0
                c1, c2, c3 = st.columns(3)
                c1.metric("Responding This Scan", len(results))
                c2.metric("Online Records", online_count)
                c3.metric("New Alerts", assessment.get("alerts_created", 0))

                if results:
                    st.subheader("Responding IP Addresses")
                    st.dataframe(
                        pd.DataFrame(results, columns=["IP Address"]),
                        width="stretch", hide_index=True,
                    )
                else:
                    st.warning("No devices responded to ping.")
                st.caption(
                    f"{no_ping_count} saved device record(s) currently have no ping response. "
                    "That does not necessarily mean they are disconnected."
                )
            except Exception as error:
                st.error(f"Scanner or risk assessment error: {error}")

    st.divider()
    st.subheader("Security Alerts")
    st.metric("Open Alerts", get_open_alert_count())
    show_alert_table(get_alerts())
    st.caption("Alerts are investigation prompts. An unidentified device is not automatically malicious.")
    st.divider()
    st.subheader("Previously Recorded Devices")
    show_device_table(get_devices())


# 3. DEVICE IDENTIFICATION
elif page == "Device Identification":
    st.header("Device Identification")
    st.info("Review available IP, MAC-address and hostname information for devices saved in NETGUARD.")
    if st.button("Identify Recorded Devices", type="primary"):
        devices = get_devices()
        if devices.empty:
            st.warning("No recorded devices are available.")
        else:
            targets = devices["IP Address"].dropna().tolist()
            with st.spinner("Identifying recorded devices..."):
                try:
                    results = identify_devices(targets)
                    if results:
                        st.success(f"Processed {len(results)} identification result(s).")
                        st.dataframe(pd.DataFrame(results), width="stretch", hide_index=True)
                    else:
                        st.warning("No identification details were returned.")
                except Exception as error:
                    st.error(f"Identification error: {error}")


# 4. DEVICE INTELLIGENCE
elif page == "Device Intelligence":
    st.header("🧠 Device Intelligence")
    st.write("Analyse saved devices using available network information, hostnames and identification evidence.")
    if st.button("Run Intelligence Analysis", type="primary"):
        with st.spinner("Analysing recorded devices..."):
            try:
                results = analyze_saved_devices()
                if not results:
                    st.warning("No saved devices are available for analysis.")
                else:
                    frame = pd.DataFrame(results)
                    st.success(f"Analysis completed for {len(frame)} record(s).")
                    if "Confidence" in frame.columns:
                        high = int((frame["Confidence"] == "High").sum())
                        medium = int((frame["Confidence"] == "Medium").sum())
                        low = int((frame["Confidence"] == "Low").sum())
                        c1, c2, c3 = st.columns(3)
                        c1.metric("High Confidence", high)
                        c2.metric("Medium Confidence", medium)
                        c3.metric("Low Confidence", low)
                    st.subheader("Device Intelligence Report")
                    st.dataframe(frame, width="stretch", hide_index=True)
                    if "Type" in frame.columns:
                        st.subheader("Device Classification")
                        counts = frame["Type"].value_counts().rename_axis("Device Type").reset_index(name="Count")
                        st.dataframe(counts, width="stretch", hide_index=True)
                        unknown_devices = frame[frame["Type"] == "Unknown"]
                        st.subheader("Unidentified Devices")
                        if unknown_devices.empty:
                            st.success("No devices classified as Unknown.")
                        else:
                            st.warning(f"{len(unknown_devices)} device(s) need further identification.")
                            st.dataframe(unknown_devices, width="stretch", hide_index=True)
                    st.caption("Confidence describes the strength of identification evidence; it is not a security-risk score.")
            except Exception as error:
                st.error(f"Intelligence analysis error: {error}")


# 5. DEVICE INSPECTOR
elif page == "Device Inspector":
    st.header("Device Inspector")
    devices = get_device_list()
    if not devices:
        st.warning("No devices are recorded in the database.")
    else:
        device_ips = [device[0] for device in devices]
        selected_ip = st.selectbox("Select a device to inspect", device_ips)
        if st.button("Inspect Device", type="primary"):
            try:
                details = inspect_device(selected_ip)
                if not details:
                    st.error("Device not found.")
                else:
                    st.success("Device inspection completed.")
                    c1, c2 = st.columns(2)
                    c1.metric("IP Address", details.get("ip_address", selected_ip))
                    status = details.get("status", "UNKNOWN")
                    if status == "ONLINE":
                        c2.success("🟢 ONLINE")
                    elif status == "OFFLINE":
                        c2.warning("🟡 NO PING RESPONSE")
                    else:
                        c2.info(f"⚪ {status}")
                    st.subheader("Device Information")
                    info = {
                        "MAC Address": details.get("mac_address") or "Unavailable",
                        "Hostname": details.get("hostname") or "Unknown",
                        "First Seen": details.get("first_seen") or "Not recorded",
                        "Last Seen": details.get("last_seen") or "Not recorded",
                    }
                    st.dataframe(pd.DataFrame([info]), width="stretch", hide_index=True)
                    st.caption("No ping response does not prove the device is disconnected.")
            except Exception as error:
                st.error(f"Inspection error: {error}")


# 6. DEVICE HISTORY
elif page == "Device History":
    st.header("Device History")
    devices = get_devices()
    if devices.empty:
        st.info("No device records are available yet.")
    else:
        st.subheader("Recorded Network Devices")
        show_device_table(devices)
        st.caption("This shows the latest stored record per IP address, not a complete historical scan log.")
        st.info("Status is based on the latest scan of the relevant subnet. Devices on other networks may retain an older status.")


# 7. DNS INSPECTOR
elif page == "DNS Inspector":
    st.header("DNS Inspector")
    st.write("Test domain resolution and measure DNS lookup time.")
    st.caption("The default test checks google.com, microsoft.com and openai.com.")
    if st.button("Run DNS Inspection", type="primary"):
        with st.spinner("Inspecting domains..."):
            try:
                results = inspect_domains()
                if results:
                    frame = pd.DataFrame(results)
                    successful = int((frame["Status"] == "SUCCESS").sum())
                    failed = len(frame) - successful
                    c1, c2, c3 = st.columns(3)
                    c1.metric("Domains Tested", len(frame))
                    c2.metric("Successful", successful)
                    c3.metric("Failed", failed)
                    st.subheader("DNS Inspection Results")
                    st.dataframe(frame, width="stretch", hide_index=True)
                    for result in results:
                        with st.expander(f"{result['Domain']} — {result['Status']}"):
                            ips = result.get("IP Addresses") or []
                            st.write("Resolved IP addresses:", ", ".join(ips) if ips else "None")
                            lookup = result.get("Lookup Time (ms)")
                            st.write("Lookup time:", f"{lookup} ms" if lookup is not None else "Unavailable")
                else:
                    st.warning("The DNS inspector returned no results.")
            except Exception as error:
                st.error(f"DNS inspection error: {error}")


# 8. SECURITY CENTRE
elif page == "Security Centre":
    st.header("🛡️ Security Centre")
    st.write("Read the Windows Firewall and Microsoft Defender status on this computer. NETGUARD only reports these settings; it does not change them.")
    if st.button("Refresh Security Status", type="primary"):
        st.rerun()
    try:
        security = get_security_status()
        firewall = security.get("firewall", [])
        defender = security.get("defender", {})
        st.subheader("Windows Firewall")
        if firewall:
            firewall_frame = pd.DataFrame(firewall)
            firewall_frame["Status"] = firewall_frame["Enabled"].apply(lambda enabled: "🟢 ON" if enabled else "🔴 OFF")
            st.dataframe(firewall_frame[["Profile", "Status"]], width="stretch", hide_index=True)
        else:
            st.warning("Firewall information is unavailable. PowerShell may not have returned the profile details.")
        st.subheader("Microsoft Defender")
        if defender:
            labels = {
                "AntivirusEnabled": "Antivirus",
                "RealTimeProtectionEnabled": "Real-time Protection",
                "AntispywareEnabled": "Antispyware",
            }
            for key, label in labels.items():
                if key in defender:
                    value = defender[key]
                    if value is True:
                        st.success(f"{label}: ON")
                    elif value is False:
                        st.error(f"{label}: OFF")
                    else:
                        st.info(f"{label}: {value}")
            with st.expander("Raw Defender status"):
                st.json(defender)
        else:
            st.warning("Defender status is unavailable. The required Windows security command may be unavailable or access may be restricted.")
    except Exception as error:
        st.error(f"Security status error: {error}")
    st.caption("This is an informational report. NETGUARD does not change Windows security settings.")


# 9. PRIVACY MONITOR
elif page == "Privacy Monitor":
    st.header("🔐 Privacy Monitor")
    st.write("Review local Wi-Fi interface information and network-adapter MAC-address information.")
    if st.button("Refresh Privacy Audit", type="primary"):
        st.rerun()
    try:
        audit = get_privacy_status()
        st.subheader("Wi-Fi Interface Information")
        wifi = audit.get("wifi")
        if wifi:
            st.code(wifi, language="text")
        else:
            st.info("Wi-Fi interface information is unavailable.")
        st.subheader("Network Adapter MAC Information")
        mac = audit.get("mac")
        if mac:
            st.code(mac, language="text")
        else:
            st.info("MAC-address information is unavailable.")
        st.subheader("Privacy Reminder")
        st.info(audit.get("reminder", "Review your device and Wi-Fi privacy settings."))
        st.caption("This is a read-only local audit. It does not hide the computer, change its MAC address, or make it invisible to a network.")
    except Exception as error:
        st.error(f"Privacy audit error: {error}")


st.divider()
st.caption("NETGUARD | Local Network Intelligence & Security Dashboard")
