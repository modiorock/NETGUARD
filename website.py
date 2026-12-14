import streamlit as st

st.set_page_config(
    page_title="NETGUARD | Network Security",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ---------- DESIGN ----------
st.markdown("""
<style>
.stApp {
    background: #07111f;
    color: #ffffff;
}
.block-container {
    padding-top: 2rem;
    max-width: 1200px;
}
.hero {
    padding: 75px 25px;
    text-align: center;
    background: linear-gradient(135deg, #102b49, #07111f);
    border-radius: 22px;
    border: 1px solid #1c4266;
}
.hero h1 {
    font-size: 65px;
    color: #38bdf8;
    font-weight: 900;
}
.hero p {
    font-size: 20px;
    color: #cbd5e1;
}
.feature {
    background: #102238;
    padding: 25px;
    border-radius: 15px;
    border: 1px solid #1e4161;
    min-height: 190px;
}
.feature h3 {
    color: #38bdf8;
}
.footer {
    text-align: center;
    color: #94a3b8;
    padding: 35px;
}
</style>
""", unsafe_allow_html=True)

# ---------- NAVIGATION ----------
logo, nav = st.columns([2, 3])

with logo:
    st.markdown("## 🛡️ NETGUARD")

with nav:
    page = st.radio(
        "Navigation",
        ["Home", "Features", "About", "Pricing", "Contact"],
        horizontal=True,
        label_visibility="collapsed"
    )

st.divider()

# ---------- HOME ----------
if page == "Home":

    st.markdown("""
    <div class="hero">
        <h1>NETGUARD</h1>
        <h2>Take Control of Your Network Security.</h2>
        <p>
        Smarter network visibility and security monitoring
        for homes and small businesses.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    left, right = st.columns(2)

    with left:
        st.subheader("Your network. Your visibility.")
        st.write("""
        NETGUARD is being developed to help individuals
        and small businesses understand their network
        environments, monitor connected devices and
        keep track of security events.
        """)

        st.link_button(
            "Open Customer Dashboard →",
            "https://netguard-cloud.streamlit.app/",
            use_container_width=True
        )

    with right:
        st.markdown("""
        <div class="feature">
            <h3>🛡️ Network Intelligence</h3>
            <p>Understand your network environment.</p>
            <h3>🔍 Device Monitoring</h3>
            <p>Keep track of registered devices.</p>
            <h3>🔔 Security Alerts</h3>
            <p>View reported security events.</p>
        </div>
        """, unsafe_allow_html=True)

    st.divider()

    st.header("Designed for everyday protection")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown("""
        <div class="feature">
        <h3>🏠 Home Users</h3>
        <p>Gain visibility into your home network.</p>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown("""
        <div class="feature">
        <h3>🏢 Small Businesses</h3>
        <p>Monitor registered business devices.</p>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown("""
        <div class="feature">
        <h3>💻 IT Professionals</h3>
        <p>Access network monitoring information.</p>
        </div>
        """, unsafe_allow_html=True)


# ---------- FEATURES ----------
elif page == "Features":

    st.title("NETGUARD Features")
    st.write("Explore the capabilities being developed.")

    features = [
        ("🖥️ Device Management",
         "View and manage registered network devices."),
        ("🔍 Network Monitoring",
         "Review network scan information from authorized agents."),
        ("🔐 Security Alerts",
         "Review security events reported by connected agents."),
        ("📊 Scan Reports",
         "Access historical network monitoring reports."),
        ("☁️ Cloud Dashboard",
         "Access your customer dashboard from anywhere.")
    ]

    for title, description in features:
        with st.container(border=True):
            st.subheader(title)
            st.write(description)


# ---------- ABOUT ----------
elif page == "About":

    st.title("About NETGUARD")

    st.write("""
    NETGUARD is an emerging network intelligence and
    security monitoring platform.

    Our goal is to make network visibility more accessible
    to home users and small businesses.

    We are developing a connected platform consisting of:

    - A cloud-based customer dashboard.
    - A Windows monitoring agent.
    - A security monitoring engine.
    - Secure device registration and management.

    NETGUARD is currently under development.
    """)


# ---------- PRICING ----------
elif page == "Pricing":

    st.title("NETGUARD Pricing")

    st.info("Pricing plans are currently being developed.")

    c1, c2 = st.columns(2)

    with c1:
        with st.container(border=True):
            st.subheader("Home")
            st.title("Coming Soon")
            st.write("For personal and household network monitoring.")

    with c2:
        with st.container(border=True):
            st.subheader("Business")
            st.title("Coming Soon")
            st.write("For small business network monitoring.")


# ---------- CONTACT ----------
elif page == "Contact":

    st.title("Contact NETGUARD")

    st.write("""
    Interested in NETGUARD or want to follow its development?

    Our official support and contact channels are being prepared.
    """)

    st.info("Contact information will be published soon.")


# ---------- FOOTER ----------
st.divider()

st.markdown("""
<div class="footer">
    <h3>🛡️ NETGUARD</h3>
    Network Intelligence & Security
    <br><br>
    © 2026 NETGUARD. All rights reserved.
    <br>
    Currently under development.
</div>
""", unsafe_allow_html=True)