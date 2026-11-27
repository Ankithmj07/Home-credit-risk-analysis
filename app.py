import streamlit as st
import runpy
from pathlib import Path
# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Home Credit Analytics",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================================================
# CUSTOM CSS
# =====================================================

st.markdown("""
<style>

/* Application background */
.stApp {
    background:
        radial-gradient(ellipse at 55% 0%,
        rgba(57, 65, 160, 0.17), transparent 55%),
        #080A16;
    color: #F5F5FA;
}

/* Main content */
[data-testid="stMain"] {
    background: transparent;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1600px;
}

/* Hide default header background */
header[data-testid="stHeader"] {
    background: transparent;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #0D0F1D;
    border-right: 1px solid #20243A;
}

[data-testid="stSidebar"] > div:first-child {
    padding: 0.5rem 1rem 1.2rem 1rem;
}

/* Remove the empty header space at the top of the sidebar.
   The collapse button is kept, but floated to the top-right corner. */
[data-testid="stSidebarHeader"] {
    position: absolute;
    top: 0.5rem;
    right: 0.5rem;
    height: auto;
    min-height: 0;
    padding: 0;
    margin: 0;
    z-index: 10;
}

[data-testid="stSidebarUserContent"] {
    padding-top: 0.5rem !important;
    margin-top: 0 !important;
}

/* Remove top gap of the first element inside the sidebar */
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 0.5rem;
}

/* Sidebar branding */
.brand {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 28px;
}

.brand-icon {
    background: linear-gradient(135deg, #635BFF, #A855F7);
    padding: 10px;
    border-radius: 12px;
    font-size: 22px;
}

.brand-name {
    color: #FFFFFF;
    font-size: 20px;
    font-weight: 750;
}

.brand-subtitle {
    color: #777D99;
    font-size: 10px;
    letter-spacing: 1.5px;
}

/* Welcome card */
.welcome-card {
    background: #171A2B;
    border: 1px solid #252941;
    border-radius: 16px;
    padding: 17px;
    margin-bottom: 25px;
}

.welcome-date {
    font-size: 10px;
    color: #858BA7;
    letter-spacing: 1px;
    margin-bottom: 12px;
}

.welcome-title {
    color: #FFFFFF;
    font-size: 18px;
    font-weight: 700;
}

.welcome-subtitle {
    color: #9298B2;
    font-size: 12px;
    margin-top: 5px;
}

/* Sidebar section heading */
[data-testid="stSidebar"] h3 {
    color: #858BA7;
    font-size: 11px;
    letter-spacing: 1.5px;
    font-weight: 700;
}

/* Radio navigation */
[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 5px;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    width: 100%;
    cursor: pointer;
    padding: 10px 12px;
    border-radius: 9px;
    transition: background 0.2s ease;
    color: #AEB3CA;
    font-size: 13px;
    font-weight: 500;
}

/* Hover state (no circle to hint at interactivity) */
[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    width: 250px;
    background: rgba(99, 91, 255, 0.10);
}

/* Active navigation */
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    width: 250px;
    background: linear-gradient(
        90deg,
        rgba(99, 91, 255, 0.24),
        rgba(99, 91, 255, 0.07)
    );
    border: 1px solid rgba(99, 91, 255, 0.35);
    color: #FFFFFF;
}

/* Hide radio circles (works across Streamlit versions).
   The hidden <input> is left alone so clicking and the
   :has(input:checked) active state keep working. */
[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child,
[data-testid="stSidebar"] [role="radiogroup"] label[data-baseweb="radio"] > div:first-child,
[data-testid="stSidebar"] [role="radiogroup"] label > span:first-child {
    display: none !important;
}

/* Remove extra margin on nav text */
[data-testid="stSidebar"] [data-testid="stRadio"] label p {
    margin: 0;
}

/* Sidebar footer */
.sidebar-footer {
    background: linear-gradient(135deg, #202D70, #362477);
    border: 1px solid #454A9B;
    border-radius: 14px;
    padding: 15px;
    margin-top: 25px;
}

.sidebar-footer-title {
    font-size: 13px;
    font-weight: 700;
    color: white;
}

.sidebar-footer-text {
    font-size: 11px;
    color: #C2C7F2;
    margin-top: 5px;
}

/* Main header */
.top-label {
    color: #858BA7;
    font-size: 11px;
    letter-spacing: 1.5px;
    font-weight: 600;
}

.main-heading {
    color: #FFFFFF;
    font-size: 29px;
    font-weight: 750;
    margin-top: 8px;
    margin-bottom: 5px;
}

.main-description {
    color: #858BA7;
    font-size: 13px;
}

/* Dashboard cards */
.dashboard-card {
    background: linear-gradient(145deg, #15182A, #101323);
    border: 1px solid #262A40;
    border-radius: 17px;
    padding: 22px;
    min-height: 150px;
    transition: border 0.2s ease;
}

.dashboard-card:hover {
    border-color: #635BFF;
}

.card-label {
    color: #9298B2;
    font-size: 12px;
    font-weight: 500;
}

.card-value {
    color: #FFFFFF;
    font-size: 23px;
    font-weight: 750;
    margin-top: 18px;
}

.card-description {
    color: #777F9B;
    font-size: 11px;
    margin-top: 8px;
}

/* Feature panel */
.feature-panel {
    background: radial-gradient(
        circle at 90% 50%,
        rgba(99, 91, 255, 0.28),
        transparent 45%
    ), #15182A;
    border: 1px solid #303454;
    border-radius: 17px;
    padding: 25px;
    min-height: 180px;
}

.feature-label {
    color: #A5A1FF;
    font-size: 11px;
    letter-spacing: 1px;
}

.feature-title {
    color: #FFFFFF;
    font-size: 20px;
    font-weight: 700;
    margin-top: 18px;
}

.feature-description {
    color: #A0A5BD;
    font-size: 12px;
    margin-top: 8px;
}

/* Streamlit dividers */
hr {
    border-color: #262A40;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# NAVIGATION
# =====================================================

navigation_options = [
    "Executive Overview",
    "Customer Demographics",
    "Loan Application Analysis",
    "Default Risk Analysis",
    "Income & Employment",
    "Credit Bureau Analysis",
    "Previous Loan Applications",
    "Repayment & Installments",
    "ML Default Prediction",
    "Reports & Data Download"
]

page_details = {
    "Executive Overview": ("📊", "Your complete credit portfolio at a glance."),
    "Customer Demographics": ("👥", "Understand customer profiles and demographics."),
    "Loan Application Analysis": ("📋", "Explore loan applications and approval patterns."),
    "Default Risk Analysis": ("⚠️", "Identify and analyze credit default patterns."),
    "Income & Employment": ("💰", "Analyze customer income and employment profiles."),
   "Credit Bureau Analysis": ("🏛️", "Explore external credit history and bureau records."),
    "Previous Loan Applications": ("📁", "Explore historical loan application behavior."),
    "Repayment & Installments": ("💳", "Analyze installment and repayment performance."),
    "ML Default Prediction": ("🤖", "Predict loan default probability using ML."),
    "Reports & Data Download": ("📥", "Generate reports and download analytical data.")
}


# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:

    st.markdown("""
    <div class="brand">
        <div class="brand-icon">🏦</div>
        <div>
            <div class="brand-name">Home Credit</div>
            <div class="brand-subtitle">ANALYTICS PLATFORM</div>
        </div>
    </div>

    <div class="welcome-card">
        <div class="welcome-date">CREDIT INTELLIGENCE</div>
        <div class="welcome-title">Welcome Back!</div>
        <div class="welcome-subtitle">
            Your financial analytics workspace.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### NAVIGATION")

    selected_page = st.radio(
        "Navigation",
        navigation_options,
        index=0,
        format_func=lambda x: f"{page_details[x][0]}   {x}",
        label_visibility="collapsed"
    )

    st.markdown("""
    <div class="sidebar-footer">
        <div class="sidebar-footer-title">
            ✨ Credit Risk Intelligence
        </div>
        <div class="sidebar-footer-text">
            Explore customer behavior, assess risk
            and uncover portfolio insights.
        </div>
    </div>
    """, unsafe_allow_html=True)


# =====================================================
# MAIN DASHBOARD
# =====================================================

#page_icon, page_description = page_details[selected_page]

#st.markdown("""
#<div class="top-label">
#    HOME CREDIT / ANALYTICS WORKSPACE
#</div>
#""", unsafe_allow_html=True)

#st.markdown(
#    f"""
#    <div class="main-heading">
#        {page_icon} {selected_page}
#    </div>
#    <div class="main-description">
#        {page_description}
#    </div>
#    """,
#    unsafe_allow_html=True
#)

#st.markdown("<br>", unsafe_allow_html=True)


# =====================================================
# LOAD SELECTED PAGE
# =====================================================

BASE_DIR = Path(__file__).resolve().parent

page_files = {
    "Executive Overview": "executive_overview.py",
    "Customer Demographics": "customer_demographics.py",
    "Loan Application Analysis": "loan_application_analysis.py",
    "Default Risk Analysis": "default_risk_analysis.py",
    "Income & Employment": "income_employment.py",
    "Credit Bureau Analysis": "credit_bureau_analysis.py",
    "Previous Loan Applications": "previous_loan_applications.py",
    "Repayment & Installments": "repayment_installments.py",
    "ML Default Prediction": "ml_default_prediction.py",
    "Reports & Data Download": "reports_data_download.py"
}

selected_file = BASE_DIR / "views" / page_files[selected_page]

if selected_file.exists():
    runpy.run_path(str(selected_file))
else:
    st.error(f"Page not found: {selected_file.name}")