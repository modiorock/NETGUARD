import hashlib
import secrets
from datetime import datetime, timedelta, timezone

import streamlit as st
from supabase import Client, create_client


st.set_page_config(
    page_title="NETGUARD Cloud",
    page_icon="🛡️",
    layout="wide",
)

# Create a separate Supabase client for this Streamlit session.
# Never place a Supabase service-role/secret key in this application.
def get_supabase() -> Client:
    return create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_PUBLISHABLE_KEY"],
    )


try:
    supabase = get_supabase()
except Exception as exc:
    st.error(f"Connection error: {type(exc).__name__}: {exc}")
    st.stop()


# ---------------------------------------------------------------------
# SESSION STATE
# ---------------------------------------------------------------------
if "ng_access_token" not in st.session_state:
    st.session_state.ng_access_token = None

if "ng_refresh_token" not in st.session_state:
    st.session_state.ng_refresh_token = None


# ---------------------------------------------------------------------
# HEADER
# ---------------------------------------------------------------------
st.title("🛡️ NETGUARD")
st.subheader("Network Intelligence & Security Dashboard")
st.caption("Cloud monitoring for homes and small businesses.")
st.divider()


# ---------------------------------------------------------------------
# AUTHENTICATION
# ---------------------------------------------------------------------
if not st.session_state.ng_access_token:
    st.header("Welcome to NETGUARD")

    login_tab, signup_tab = st.tabs(["Login", "Create Account"])

    with login_tab:
        st.subheader("Sign in")

        with st.form("login_form"):
            email = st.text_input("Email address")
            password = st.text_input("Password", type="password")
            login_button = st.form_submit_button("Login")

        if login_button:
            if not email.strip() or not password:
                st.warning("Enter your email address and password.")
            else:
                try:
                    response = supabase.auth.sign_in_with_password(
                        {"email": email.strip(), "password": password}
                    )

                    if response.session:
                        st.session_state.ng_access_token = (
                            response.session.access_token
                        )
                        st.session_state.ng_refresh_token = (
                            response.session.refresh_token
                        )
                        st.success("Login successful.")
                        st.rerun()
                    else:
                        st.error("Login unsuccessful. Please try again.")
                except Exception:
                    # Avoid displaying authentication internals to customers.
                    st.error(
                        "Login failed. Check your details and verify "
                        "your email address if email confirmation is enabled."
                    )

    with signup_tab:
        st.subheader("Create your NETGUARD account")

        with st.form("signup_form"):
            full_name = st.text_input("Full name")
            new_email = st.text_input("Email address")
            new_password = st.text_input(
                "Create password", type="password"
            )
            confirm_password = st.text_input(
                "Confirm password", type="password"
            )
            account_type = st.selectbox(
                "Account type",
                [
                    "home_user",
                    "small_business",
                    "it_professional",
                    "network_administrator",
                    "student",
                ],
            )
            signup_button = st.form_submit_button("Create Account")

        if signup_button:
            if not full_name.strip() or not new_email.strip() or not new_password:
                st.warning("Please complete all required fields.")
            elif new_password != confirm_password:
                st.error("Your passwords do not match.")
            elif len(new_password) < 8:
                st.error("Your password must contain at least 8 characters.")
            else:
                try:
                    supabase.auth.sign_up(
                        {
                            "email": new_email.strip(),
                            "password": new_password,
                            "options": {
                                "data": {
                                    "full_name": full_name.strip(),
                                    "account_type": account_type,
                                }
                            },
                        }
                    )
                    st.success(
                        "Registration submitted. Check your email for a "
                        "verification link before logging in."
                    )
                except Exception:
                    st.error(
                        "Registration failed. Check your details and try again."
                    )

    st.divider()
    st.caption("NETGUARD | Secure network intelligence")
    st.stop()


# ---------------------------------------------------------------------
# RESTORE AUTHENTICATED SESSION
# ---------------------------------------------------------------------
try:
    supabase.auth.set_session(
        st.session_state.ng_access_token,
        st.session_state.ng_refresh_token,
    )
    user_response = supabase.auth.get_user()
    user = user_response.user

    if user is None:
        raise RuntimeError("No authenticated user was returned.")

except Exception:
    st.session_state.ng_access_token = None
    st.session_state.ng_refresh_token = None
    st.warning("Your session expired. Please log in again.")
    st.rerun()


# ---------------------------------------------------------------------
# CUSTOMER HEADER / LOGOUT
# ---------------------------------------------------------------------
welcome_col, logout_col = st.columns([5, 1])
with welcome_col:
    st.success(f"Welcome to NETGUARD, {user.email}!")
with logout_col:
    if st.button("Logout", use_container_width=True):
        try:
            supabase.auth.sign_out()
        except Exception:
            pass

        st.session_state.ng_access_token = None
        st.session_state.ng_refresh_token = None
        st.rerun()


st.divider()


# ---------------------------------------------------------------------
# FETCH CUSTOMER DATA
# ---------------------------------------------------------------------
st.header("System Overview")

try:
    # Customer-scoped queries plus Supabase Row Level Security.
    agents_response = (
        supabase.table("agents")
        .select(
            "id, agent_name, hostname, operating_system, "
            "status, last_seen, created_at"
        )
        .eq("user_id", user.id)
        .order("created_at", desc=True)
        .execute()
    )

    reports_response = (
        supabase.table("scan_reports")
        .select(
            "id, scan_status, devices_found, alerts_found, "
            "started_at, completed_at, agent_id"
        )
        .eq("user_id", user.id)
        .order("started_at", desc=True)
        .execute()
    )

    alerts_response = (
        supabase.table("security_alerts")
        .select(
            "id, alert_type, severity, message, "
            "status, created_at, resolved_at"
        )
        .eq("user_id", user.id)
        .order("created_at", desc=True)
        .execute()
    )

    agents = agents_response.data or []
    reports = reports_response.data or []
    alerts = alerts_response.data or []

except Exception as exc:
    st.error(
        "Unable to retrieve dashboard data: "
        f"{type(exc).__name__}: {exc}"
    )
    st.stop()


# ---------------------------------------------------------------------
# DASHBOARD METRICS
# ---------------------------------------------------------------------
online_agents = sum(
    1 for agent in agents if agent.get("status") == "online"
)
active_alerts = sum(
    1 for alert in alerts if alert.get("status") == "open"
)
total_scans = len(reports)

metric1, metric2, metric3 = st.columns(3)
metric1.metric("Online Agents", online_agents)
metric2.metric("Active Alerts", active_alerts)
metric3.metric("Network Scans", total_scans)


st.divider()


# ---------------------------------------------------------------------
# ADD DEVICE / ENROLLMENT
# ---------------------------------------------------------------------
st.header("➕ Add a Device")
st.write(
    "Generate a one-time enrollment code for a NETGUARD desktop agent "
    "running on a device you own or are authorized to manage."
)
st.info(
    "Enrollment codes expire after 10 minutes and can be redeemed only once. "
    "The desktop agent enrollment service must be deployed before a code "
    "can complete device registration."
)

with st.form("create_device_enrollment_form"):
    create_code_button = st.form_submit_button(
        "Generate enrollment code",
        type="primary",
    )

if create_code_button:
    # The raw code is shown to the customer once. Only its SHA-256 hash
    # is sent to the database; the database function binds it to auth.uid().
    enrollment_code = secrets.token_urlsafe(24)
    code_hash = hashlib.sha256(
        enrollment_code.encode("utf-8")
    ).hexdigest()

    try:
        supabase.rpc(
            "create_device_enrollment",
            {"p_code_hash": code_hash},
        ).execute()

        st.session_state["ng_new_enrollment_code"] = enrollment_code
        st.session_state["ng_new_enrollment_created_at"] = (
            datetime.now(timezone.utc).isoformat()
        )
        st.success("Enrollment code created.")
    except Exception:
        st.error(
            "Could not create an enrollment code. Confirm that the "
            "create_device_enrollment database function exists, is executable "
            "by authenticated users, and that your session is valid."
        )

if st.session_state.get("ng_new_enrollment_code"):
    st.success("Your new enrollment code")
    st.code(st.session_state["ng_new_enrollment_code"], language=None)
    st.warning(
        "Copy this code into your NETGUARD desktop agent. It is displayed "
        "here only for this Streamlit session. Do not share it with anyone "
        "you do not trust."
    )
    st.caption("The code expires 10 minutes after it was generated.")
    if st.button("Hide enrollment code"):
        st.session_state.pop("ng_new_enrollment_code", None)
        st.session_state.pop("ng_new_enrollment_created_at", None)
        st.rerun()


st.divider()


# ---------------------------------------------------------------------
# DEVICE AGENTS
# ---------------------------------------------------------------------
st.header("🖥️ Device Agents")

if agents:
    st.dataframe(
        agents,
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info(
        "No registered devices yet. Your authorized NETGUARD desktop "
        "agents will appear here after completing enrollment."
    )


st.divider()


# ---------------------------------------------------------------------
# SECURITY ALERTS
# ---------------------------------------------------------------------
st.header("🔐 Security Monitoring")

if alerts:
    st.dataframe(
        alerts[:10],
        use_container_width=True,
        hide_index=True,
    )
else:
    st.success("No security alerts have been received.")


st.divider()


# ---------------------------------------------------------------------
# NETWORK SCAN HISTORY
# ---------------------------------------------------------------------
st.header("📊 Network Scan History")

if reports:
    st.dataframe(
        reports[:10],
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("No network scans have been received yet.")


st.divider()


# ---------------------------------------------------------------------
# FOOTER
# ---------------------------------------------------------------------
st.caption(
    "NETGUARD Cloud | Monitoring is limited to devices you own "
    "or are authorized to manage."
)
