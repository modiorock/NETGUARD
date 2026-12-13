import streamlit as st
from datetime import datetime

st.set_page_config(
    page_title="NETGUARD Cloud",
    page_icon="🛡️",
    layout="wide"
)

# Header
st.title("🛡️ NETGUARD")
st.subheader("Network Intelligence & Security Dashboard")

st.caption("Cloud monitoring platform for homes and small businesses.")

st.divider()

# Overview
st.header("System Overview")

col1, col2, col3 = st.columns(3)

col1.metric("Connected Agents", "0")
col2.metric("Active Alerts", "0")
col3.metric("Network Scans", "0")

st.info(
    "NETGUARD Cloud is online. "
    "No desktop agents have connected yet."
)

# Agent section
st.header("🖥️ Device Agents")

st.warning(
    "No agents registered. Install and connect a NETGUARD "
    "desktop agent to begin receiving network information."
)

# Security section
st.header("🔐 Security Monitoring")

security_col1, security_col2 = st.columns(2)

with security_col1:
    st.subheader("Network Security")
    st.write("Waiting for agent telemetry.")

with security_col2:
    st.subheader("Endpoint Protection")
    st.write("Waiting for agent telemetry.")

# Activity section
st.header("📊 Recent Activity")

st.write("No activity has been received yet.")

# Footer
st.divider()

st.caption(
    f"NETGUARD Cloud Prototype | "
    f"Last page refresh: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
)

st.caption(
    "Monitoring data will only be collected from authorized "
    "devices through registered NETGUARD agents."
)