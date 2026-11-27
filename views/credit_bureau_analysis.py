import html as html_lib

import pandas as pd
import plotly.express as px
import streamlit as st
from pathlib import Path


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent
BUREAU_PATH = BASE_DIR / "data" / "bureau.csv"
APPLICATION_PATH = BASE_DIR / "data" / "application_train.csv"

# Height (in pixels) of every chart on this page.
# Change this one number to make the charts taller or shorter.
CHART_HEIGHT = 280

# Number of rows shown in the data preview table
PREVIEW_ROWS = 5

ALL = "All"

GENDER_LABELS = {
    "M": "Male",
    "F": "Female",
    "XNA": "Unknown"
}

# "Date range" dropdown. DAYS_CREDIT is how many days BEFORE the loan
# application the bureau credit was opened (stored as a negative number).
# Each band is (label, min days ago, max days ago); min <= days < max.
DATE_BANDS = [
    ("Last 1 year", 0, 365),
    ("1-2 years ago", 365, 730),
    ("2-3 years ago", 730, 1095),
    ("3-5 years ago", 1095, 1825),
    ("5+ years ago", 1825, float("inf")),
]

DATE_BAND_LOOKUP = {label: (low, high) for label, low, high in DATE_BANDS}

# Yearly bins for the "Credit Distribution (Days Credit)" chart
YEAR_EDGES = [0, 365, 730, 1095, 1460, 1825, 2190, 2555, 2920, float("inf")]
YEAR_LABELS = [
    "0-1 yr", "1-2 yrs", "2-3 yrs", "3-4 yrs", "4-5 yrs",
    "5-6 yrs", "6-7 yrs", "7-8 yrs", "8+ yrs"
]

# Overdue amount bands for the maroon chart (only overdue amounts > 0)
OVERDUE_EDGES = [0, 1_000, 10_000, 100_000, 1_000_000, float("inf")]
OVERDUE_LABELS = ["Under 1K", "1K - 10K", "10K - 100K", "100K - 1M", "1M and above"]

# Income segments for the "by customer segment" chart
SEGMENT_EDGES = [0, 100_000, 200_000, 300_000, 500_000, float("inf")]
SEGMENT_LABELS = [
    "Under 100K", "100K - 200K", "200K - 300K", "300K - 500K", "500K and above"
]

# Planned credit length (end date - open date) above this many days is
# treated as a data error and ignored in the average duration (30 years).
MAX_DURATION_DAYS = 10_950

BUREAU_COLUMNS = {
    "SK_ID_CURR",
    "SK_ID_BUREAU",
    "CREDIT_ACTIVE",
    "CREDIT_TYPE",
    "DAYS_CREDIT",
    "DAYS_CREDIT_ENDDATE",
    "AMT_CREDIT_SUM",
    "AMT_CREDIT_SUM_DEBT",
    "AMT_CREDIT_SUM_OVERDUE",
}

APPLICATION_COLUMNS = {
    "SK_ID_CURR",
    "TARGET",
    "NAME_CONTRACT_TYPE",
    "CODE_GENDER",
    "AMT_INCOME_TOTAL",
}

REQUIRED_BUREAU_COLUMNS = sorted(BUREAU_COLUMNS)
REQUIRED_APPLICATION_COLUMNS = sorted(APPLICATION_COLUMNS)

PREVIEW_LABELS = {
    "SK_ID_CURR": "Customer ID",
    "SK_ID_BUREAU": "Bureau ID",
    "CREDIT_ACTIVE": "Status",
    "CREDIT_TYPE": "Credit Type",
    "DAYS_CREDIT": "Days Credit",
    "AMT_CREDIT_SUM": "Credit Amount",
    "AMT_CREDIT_SUM_DEBT": "Debt",
    "AMT_CREDIT_SUM_OVERDUE": "Overdue",
    "TARGET": "Repayment Status",
}

PREVIEW_NUMBER_COLUMNS = {
    "DAYS_CREDIT",
    "AMT_CREDIT_SUM",
    "AMT_CREDIT_SUM_DEBT",
    "AMT_CREDIT_SUM_OVERDUE",
}

STATUS_BADGES = {
    "Active": "badge-ok",
    "Closed": "badge-muted",
    "Sold": "badge-muted",
    "Bad debt": "badge-risk",
}


# =====================================================
# 2. HELPERS
# =====================================================

def render_html(html: str):
    """Render HTML safely: strips indentation and blank lines so
    Markdown doesn't mistake it for a code block."""
    cleaned = " ".join(
        line.strip() for line in html.splitlines() if line.strip()
    )
    st.markdown(cleaned, unsafe_allow_html=True)


def format_amount(value):
    """Full number with thousands separators, e.g. 599,026"""

    if pd.isna(value):
        return "N/A"

    return f"{value:,.0f}"


def format_compact(value):
    """Short number for big totals, e.g. 182.17B, 4.52M, 38.5K"""

    if pd.isna(value):
        return "N/A"

    size = abs(value)

    if size >= 1_000_000_000:
        return f"{value / 1_000_000_000:.2f}B"

    if size >= 1_000_000:
        return f"{value / 1_000_000:.2f}M"

    if size >= 1_000:
        return f"{value / 1_000:.1f}K"

    return f"{value:,.0f}"


def format_preview_cell(column, value):
    """Return the <td> HTML for one cell of the data preview table."""

    if pd.isna(value):
        return '<td class="muted">&mdash;</td>'

    if column == "TARGET":
        if int(value) == 1:
            return '<td><span class="badge badge-risk">Difficulties</span></td>'
        return '<td><span class="badge badge-ok">No Difficulties</span></td>'

    if column == "CREDIT_ACTIVE":
        css_class = STATUS_BADGES.get(str(value), "badge-muted")
        return (
            f'<td><span class="badge {css_class}">'
            f"{html_lib.escape(str(value))}</span></td>"
        )

    if column in PREVIEW_NUMBER_COLUMNS:
        return f'<td class="num">{value:,.0f}</td>'

    return f"<td>{html_lib.escape(str(value))}</td>"


def build_preview_table(data):
    """Turn a DataFrame into a themed HTML table (single line, no blank
    lines, so Markdown renders it as HTML)."""

    header_cells = "".join(
        f'<th class="{"num" if column in PREVIEW_NUMBER_COLUMNS else ""}">'
        f'{html_lib.escape(PREVIEW_LABELS.get(column, column))}</th>'
        for column in data.columns
    )

    body_rows = "".join(
        "<tr>"
        + "".join(
            format_preview_cell(column, value)
            for column, value in zip(data.columns, record)
        )
        + "</tr>"
        for record in data.itertuples(index=False)
    )

    return (
        '<div class="preview-wrap"><table class="preview-table">'
        f"<thead><tr>{header_cells}</tr></thead>"
        f"<tbody>{body_rows}</tbody>"
        "</table></div>"
    )


def style_chart(fig, **layout):
    """Apply the shared dark theme to a Plotly figure."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#F5F5FA",
        height=CHART_HEIGHT,
        title_font_size=14,
        margin=dict(l=10, r=10, t=40, b=10),
        **layout
    )
    return fig


# =====================================================
# 3. DATA LOADING
# =====================================================

@st.cache_data
def load_applicants(file_path):
    """Applicants (one row per customer)."""

    return pd.read_csv(
        file_path,
        usecols=lambda column: column in APPLICATION_COLUMNS,
        low_memory=False
    )


@st.cache_data
def load_bureau_data(bureau_path, application_path):
    """Bureau credits (one row per credit) joined to the applicant's
    contract type, gender, income and repayment status."""

    bureau = pd.read_csv(
        bureau_path,
        usecols=lambda column: column in BUREAU_COLUMNS,
        low_memory=False
    )

    applicants = load_applicants(application_path)

    # "inner": keeps only customers that are in the training data, so
    # every row has a repayment status (the bureau file also holds
    # customers from the test set).
    data = bureau.merge(applicants, on="SK_ID_CURR", how="inner")

    # How many days ago the credit was opened (positive number)
    data["DAYS_AGO"] = data["DAYS_CREDIT"].abs()

    # Planned length of the credit in days
    data["DURATION"] = data["DAYS_CREDIT_ENDDATE"] - data["DAYS_CREDIT"]

    # Text columns as categories use far less memory
    for column in ["CREDIT_ACTIVE", "CREDIT_TYPE", "NAME_CONTRACT_TYPE", "CODE_GENDER"]:
        if column in data.columns:
            data[column] = data[column].astype("category")

    return data


# =====================================================
# 4. CUSTOM STYLING
# =====================================================

st.markdown("""
<style>

.section-heading {
    color: #FFFFFF;
    font-size: 18px;
    font-weight: 700;
    margin-top: 0px;
    margin-bottom: 15px;
}

.section-description {
    color: #858BA7;
    font-size: 12px;
    margin-top: -10px;
    margin-bottom: 18px;
}

.metric-card {
    background: linear-gradient(145deg, #15182A, #101323);
    border: 1px solid #262A40;
    border-radius: 15px;
    padding: 18px;
    min-height: 135px;
}

.metric-label {
    color: #9298B2;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.5px;
}

.metric-value {
    color: #FFFFFF;
    font-size: 25px;
    font-weight: 750;
    margin-top: 6px;
}

.metric-caption {
    color: #777F9B;
    font-size: 10px;
    margin-top: 6px;
}

/* Cards.
   Each container is created with key="chart_card_...", and Streamlit
   adds the class "st-key-chart_card_..." to it. */
[class*="st-key-chart_card"] {
    background: #15182A !important;
    border: 1px solid #262A40 !important;
    border-radius: 14px !important;
    padding: 10px !important;
    box-shadow: none !important;
}

[class*="st-key-chart_card"]:hover {
    border-color: #635BFF !important;
}

/* Maroon card for the overdue amount chart */
.st-key-chart_card_overdue {
    background: linear-gradient(145deg, #231622, #15182A) !important;
    border: 1px solid #5E1B33 !important;
}

.st-key-chart_card_overdue:hover {
    border-color: #B02E52 !important;
}

/* Filter box */
.st-key-chart_card_filters,
.st-key-chart_card_filters [data-testid="stForm"],
.st-key-chart_card_filters [data-testid="stVerticalBlock"] {
    background: #15182A !important;
    background-color: #15182A !important;
}

.st-key-chart_card_filters {
    padding: 14px 16px !important;
    border: 1px solid #262A40 !important;
    border-radius: 14px !important;
}

.st-key-chart_card_filters [data-testid="stForm"] {
    border: none !important;
    padding: 0 !important;
}

/* Apply Filters button (primary) */
[data-testid="stBaseButton-primaryFormSubmit"],
button[kind="primaryFormSubmit"] {
    background: linear-gradient(135deg, #635BFF, #A855F7) !important;
    border: none !important;
    border-radius: 10px !important;
    transition: filter 0.2s ease, box-shadow 0.2s ease;
}

[data-testid="stBaseButton-primaryFormSubmit"] *,
button[kind="primaryFormSubmit"] * {
    color: #FFFFFF !important;
    font-weight: 600 !important;
}

[data-testid="stBaseButton-primaryFormSubmit"]:hover,
button[kind="primaryFormSubmit"]:hover {
    filter: brightness(1.12);
    box-shadow: 0 0 0 3px rgba(99, 91, 255, 0.30) !important;
}

/* Reset button (secondary) */
[data-testid="stBaseButton-secondaryFormSubmit"],
button[kind="secondaryFormSubmit"] {
    background: transparent !important;
    border: 1px solid #303454 !important;
    border-radius: 10px !important;
}

[data-testid="stBaseButton-secondaryFormSubmit"] *,
button[kind="secondaryFormSubmit"] * {
    color: #C2C7F2 !important;
}

[data-testid="stBaseButton-secondaryFormSubmit"]:hover,
button[kind="secondaryFormSubmit"]:hover {
    border-color: #635BFF !important;
}

/* Plotly chart spacing */
div[data-testid="stPlotlyChart"] {
    margin-top: 8px;
}

/* Data preview table */
.preview-wrap {
    max-height: 430px;
    overflow: auto;
    border-radius: 10px;
}

.preview-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
}

.preview-table thead th {
    position: sticky;
    top: 0;
    z-index: 1;
    background: #1B1F36;
    color: #A5A1FF;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.8px;
    text-transform: uppercase;
    text-align: left;
    padding: 11px 14px;
    border-bottom: 1px solid #303454;
    white-space: nowrap;
}

.preview-table tbody td {
    color: #D8DAE8;
    padding: 10px 14px;
    border-bottom: 1px solid #1E2236;
    white-space: nowrap;
}

.preview-table tbody tr:nth-child(even) {
    background: rgba(255, 255, 255, 0.02);
}

.preview-table tbody tr:hover {
    background: rgba(99, 91, 255, 0.14);
}

.preview-table .num {
    text-align: right;
    font-variant-numeric: tabular-nums;
}

.preview-table .muted {
    color: #5C6180;
}

.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
}

.badge-ok {
    background: rgba(99, 91, 255, 0.18);
    color: #A5A1FF;
    border: 1px solid rgba(99, 91, 255, 0.40);
}

.badge-risk {
    background: rgba(240, 91, 120, 0.15);
    color: #F58AA0;
    border: 1px solid rgba(240, 91, 120, 0.40);
}

.badge-muted {
    background: rgba(146, 152, 178, 0.14);
    color: #B7BCD3;
    border: 1px solid rgba(146, 152, 178, 0.32);
}

/* Slim scrollbars inside the table */
.preview-wrap::-webkit-scrollbar {
    height: 8px;
    width: 8px;
}

.preview-wrap::-webkit-scrollbar-thumb {
    background: #303454;
    border-radius: 8px;
}

.preview-wrap::-webkit-scrollbar-thumb:hover {
    background: #635BFF;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# 5. PAGE HEADER
# =====================================================

st.markdown("""
<div class="main-heading">
🏛️ Credit Bureau Analysis
</div>
<div class="main-description">
Explore customers' external credit history: loan status,
overdue amounts and how long credits have been open.
</div>
""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# =====================================================
# 6. LOAD DATASETS
# =====================================================

missing_files = [
    path for path in (BUREAU_PATH, APPLICATION_PATH) if not path.exists()
]

if missing_files:

    st.warning("Required dataset file(s) not found.")

    st.markdown(
        "Please place these files inside the project's `data` folder:\n\n"
        + "\n".join(f"- `data/{path.name}`" for path in missing_files)
    )

    st.stop()


try:

    df_full = load_bureau_data(str(BUREAU_PATH), str(APPLICATION_PATH))
    applicants = load_applicants(str(APPLICATION_PATH))

except Exception as error:

    st.error(f"Unable to load datasets: {error}")
    st.stop()


# =====================================================
# 7. DATA VALIDATION
# =====================================================

missing_columns = [
    column for column in REQUIRED_BUREAU_COLUMNS + REQUIRED_APPLICATION_COLUMNS
    if column not in df_full.columns
]

if missing_columns:

    st.error(
        "Required dataset columns are missing: "
        + ", ".join(sorted(set(missing_columns)))
    )

    st.stop()


# =====================================================
# 8. FILTERS
# =====================================================

# Available options (taken from the full dataset)
contract_options = sorted(
    df_full["NAME_CONTRACT_TYPE"].dropna().unique().tolist()
)

gender_options = sorted(df_full["CODE_GENDER"].dropna().unique().tolist())

status_options = sorted(df_full["CREDIT_ACTIVE"].dropna().unique().tolist())


def commit_filters():
    """Save the current widget values as the APPLIED filters.
    Only these saved values are used to filter the data."""
    st.session_state["bureau_applied_filters"] = {
        "contract": st.session_state["bureau_contract"],
        "gender": st.session_state["bureau_gender"],
        "status": st.session_state["bureau_status"],
        "date": st.session_state["bureau_date"],
    }


def apply_filters():
    """Runs when 'Apply Filters' is clicked."""
    commit_filters()


def reset_filters():
    """Runs when 'Reset' is clicked (and on the first page load)."""
    st.session_state["bureau_contract"] = ALL
    st.session_state["bureau_gender"] = ALL
    st.session_state["bureau_status"] = ALL
    st.session_state["bureau_date"] = ALL
    commit_filters()


# Initialise filter state on the first run
if "bureau_applied_filters" not in st.session_state:
    reset_filters()


st.markdown(
    '<div class="section-heading">Filters</div>',
    unsafe_allow_html=True
)

with st.container(key="chart_card_filters"):

    # Widgets inside a form do not trigger a rerun when changed.
    # Nothing is filtered until the Apply Filters button is clicked.
    with st.form("bureau_filters_form", border=False):

        filter_cols = st.columns(4)

        with filter_cols[0]:
            st.selectbox(
                "Contract Type",
                options=[ALL] + contract_options,
                key="bureau_contract"
            )

        with filter_cols[1]:
            st.selectbox(
                "Gender",
                options=[ALL] + gender_options,
                format_func=lambda code: GENDER_LABELS.get(code, code),
                key="bureau_gender"
            )

        with filter_cols[2]:
            st.selectbox(
                "Credit Active Status",
                options=[ALL] + status_options,
                key="bureau_status"
            )

        with filter_cols[3]:
            st.selectbox(
                "Date Range (Days Credit)",
                options=[ALL] + list(DATE_BAND_LOOKUP.keys()),
                key="bureau_date"
            )

        button_col1, button_col2, _ = st.columns([1, 1, 6])

        with button_col1:
            st.form_submit_button(
                "Apply Filters",
                type="primary",
                on_click=apply_filters,
                use_container_width=True
            )

        with button_col2:
            st.form_submit_button(
                "Reset",
                on_click=reset_filters,
                use_container_width=True
            )


# -----------------------------------------------------
# Apply the SAVED (applied) filters to the data.
# -----------------------------------------------------

applied = st.session_state["bureau_applied_filters"]

mask = pd.Series(True, index=df_full.index)

# Applicants that match the contract / gender filters
# (used to say what share of applicants have bureau history)
applicant_mask = pd.Series(True, index=applicants.index)

if applied["contract"] != ALL:
    mask &= df_full["NAME_CONTRACT_TYPE"] == applied["contract"]
    applicant_mask &= applicants["NAME_CONTRACT_TYPE"] == applied["contract"]

if applied["gender"] != ALL:
    mask &= df_full["CODE_GENDER"] == applied["gender"]
    applicant_mask &= applicants["CODE_GENDER"] == applied["gender"]

if applied["status"] != ALL:
    mask &= df_full["CREDIT_ACTIVE"] == applied["status"]

if applied["date"] != ALL:
    date_low, date_high = DATE_BAND_LOOKUP[applied["date"]]
    mask &= (
        (df_full["DAYS_AGO"] >= date_low)
        & (df_full["DAYS_AGO"] < date_high)
    )

# From here on, "df" is the filtered dataset used by every section
df = df_full[mask]

total_applicants = int(applicant_mask.sum())

st.caption(
    f"Showing {len(df):,} of {len(df_full):,} bureau credits "
    f"({len(df) / len(df_full) * 100:.1f}%)"
)

if df.empty:

    st.warning(
        "No bureau credits match the applied filters. "
        "Try different filters or click **Reset**."
    )

    st.stop()


st.markdown("<br>", unsafe_allow_html=True)


# =====================================================
# 9. KPI CALCULATIONS
# =====================================================

# One row per customer (a customer can have many bureau credits)
customers = df.drop_duplicates("SK_ID_CURR")

customers_with_history = len(customers)

history_share = (
    customers_with_history / total_applicants * 100
    if total_applicants
    else 0
)

average_bureau_credit = df["AMT_CREDIT_SUM"].mean()

active_loans = int((df["CREDIT_ACTIVE"] == "Active").sum())

overdue_amount = df["AMT_CREDIT_SUM_OVERDUE"].sum()
overdue_credits = int((df["AMT_CREDIT_SUM_OVERDUE"] > 0).sum())

valid_duration = df["DURATION"].where(
    (df["DURATION"] > 0) & (df["DURATION"] <= MAX_DURATION_DAYS)
)
average_duration = valid_duration.mean()

# Default rate is measured per customer, not per credit, so customers
# with many bureau credits do not count more than once.
bureau_default_rate = customers["TARGET"].mean() * 100


# =====================================================
# 10. KEY PERFORMANCE INDICATORS
# =====================================================

st.markdown(
    '<div class="section-heading">Bureau Snapshot</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'Key figures for the selected bureau credits.'
    '</div>',
    unsafe_allow_html=True
)


kpis = [

    (
        "CUSTOMERS WITH HISTORY",
        f"{customers_with_history:,}",
        f"{history_share:.1f}% of applicants"
    ),

    (
        "AVG BUREAU CREDIT",
        format_amount(average_bureau_credit),
        "Mean credit amount per loan"
    ),

    (
        "ACTIVE BUREAU LOANS",
        f"{active_loans:,}",
        f"{active_loans / len(df) * 100:.1f}% of bureau credits"
    ),

    (
        "OVERDUE AMOUNT",
        format_compact(overdue_amount),
        f"{overdue_credits:,} credits overdue"
    ),

    (
        "AVG CREDIT DURATION",
        f"{average_duration:,.0f} days" if pd.notna(average_duration) else "N/A",
        "Planned end date - opening date"
    ),

    (
        "BUREAU DEFAULT RATE",
        f"{bureau_default_rate:.2f}%",
        "Customers with payment difficulties"
    ),

]


kpi_columns = st.columns(6)

for column, kpi in zip(kpi_columns, kpis):

    with column:

        render_html(f"""
        <div class="metric-card">
            <div class="metric-label">{kpi[0]}</div>
            <div class="metric-value">{kpi[1]}</div>
            <div class="metric-caption">{kpi[2]}</div>
        </div>
        """)


st.markdown("<br>", unsafe_allow_html=True)


# =====================================================
# 11. CREDIT STATUS AND OVERDUE (3 COLUMNS)
# =====================================================

st.markdown(
    '<div class="section-heading">Credit Status & Overdue</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'Whether bureau credits are still open, and how much is overdue.'
    '</div>',
    unsafe_allow_html=True
)


status_col1, status_col2, status_col3 = st.columns(3)


# -----------------------------------------------------
# 11.1 ACTIVE VS CLOSED BUREAU CREDITS (PIE CHART)
# -----------------------------------------------------

with status_col1:
    with st.container(key="chart_card_active_closed"):

        # "Sold" and "Bad debt" are rare, so they are grouped as "Other"
        active_closed = (
            df["CREDIT_ACTIVE"]
            .astype(str)
            .where(df["CREDIT_ACTIVE"].isin(["Active", "Closed"]), "Other")
            .value_counts()
            .reset_index()
        )

        active_closed.columns = ["Status", "Credits"]

        fig_active = px.pie(
            active_closed,
            names="Status",
            values="Credits",
            hole=0.65,
            title="Active vs Closed Bureau Credits",
            color="Status",
            color_discrete_map={
                "Active": "#635BFF",
                "Closed": "#A855F7",
                "Other": "#F05B78"
            }
        )

        fig_active.update_traces(
            textposition="inside",
            textinfo="percent",
            hovertemplate=(
                "<b>%{label}</b><br>"
                "Credits: %{value:,}<br>"
                "Share: %{percent}"
                "<extra></extra>"
            )
        )

        style_chart(fig_active, legend_title_text="")

        st.plotly_chart(
            fig_active,
            use_container_width=True,
            key="bureau_active_closed_chart"
        )


# -----------------------------------------------------
# 11.2 CREDIT STATUS DISTRIBUTION (BAR CHART)
# -----------------------------------------------------

with status_col2:
    with st.container(key="chart_card_status"):

        status_counts = (
            df["CREDIT_ACTIVE"]
            .astype(str)
            .value_counts()
            .reset_index()
        )

        status_counts.columns = ["Status", "Credits"]

        fig_status = px.bar(
            status_counts,
            x="Status",
            y="Credits",
            title="Credit Status Distribution",
            color="Status",
            color_discrete_sequence=[
                "#635BFF", "#A855F7", "#3986F6", "#F05B78"
            ],
            text_auto=".3s"
        )

        fig_status.update_traces(
            textposition="outside",
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Credits: %{y:,}"
                "<extra></extra>"
            )
        )

        style_chart(
            fig_status,
            showlegend=False,
            xaxis_title="",
            yaxis_title="Bureau Credits"
        )

        st.plotly_chart(
            fig_status,
            use_container_width=True,
            key="bureau_status_chart"
        )


# -----------------------------------------------------
# 11.3 OVERDUE AMOUNT DISTRIBUTION (BAR CHART, MAROON)
# -----------------------------------------------------

with status_col3:
    with st.container(key="chart_card_overdue"):

        overdue_values = df.loc[
            df["AMT_CREDIT_SUM_OVERDUE"] > 0, "AMT_CREDIT_SUM_OVERDUE"
        ]

        if overdue_values.empty:

            st.info("No overdue amounts for the selected filters.")

        else:

            overdue_bands = pd.cut(
                overdue_values,
                bins=OVERDUE_EDGES,
                labels=OVERDUE_LABELS,
                right=False
            )

            overdue_counts = pd.DataFrame({
                "Overdue Amount": OVERDUE_LABELS,
                "Credits": (
                    overdue_bands.value_counts()
                    .reindex(OVERDUE_LABELS)
                    .fillna(0)
                    .astype(int)
                    .values
                )
            })

            fig_overdue = px.bar(
                overdue_counts,
                x="Overdue Amount",
                y="Credits",
                title="Overdue Amount Distribution",
                color="Overdue Amount",
                color_discrete_sequence=[
                    "#D4526E", "#B83A5B", "#9E2B49", "#852040", "#6B1733"
                ],
                category_orders={"Overdue Amount": OVERDUE_LABELS},
                text_auto=".3s"
            )

            fig_overdue.update_traces(
                textposition="outside",
                marker_line_color="#E08AA0",
                marker_line_width=1,
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Credits: %{y:,}"
                    "<extra></extra>"
                )
            )

            style_chart(
                fig_overdue,
                showlegend=False,
                xaxis_title="",
                yaxis_title="Bureau Credits",
                title_font_color="#E08AA0"
            )

            st.plotly_chart(
                fig_overdue,
                use_container_width=True,
                key="bureau_overdue_chart"
            )

            share_without_overdue = (
                (df["AMT_CREDIT_SUM_OVERDUE"] <= 0).mean() * 100
            )



# =====================================================
# 12. CREDIT AMOUNT AND CREDIT AGE (2 COLUMNS)
# =====================================================

st.markdown(
    '<div class="section-heading">Credit Amount & Credit Age</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'Bureau credit by customer income segment, and when credits were opened.'
    '</div>',
    unsafe_allow_html=True
)


detail_col1, detail_col2 = st.columns(2)


# -----------------------------------------------------
# 12.1 BUREAU CREDIT AMOUNT BY CUSTOMER SEGMENT (HORIZONTAL BAR)
# -----------------------------------------------------

with detail_col1:
    with st.container(key="chart_card_segment"):

        income_segment = pd.cut(
            df["AMT_INCOME_TOTAL"],
            bins=SEGMENT_EDGES,
            labels=SEGMENT_LABELS,
            right=False
        )

        segment_data = (
            df.groupby(income_segment, observed=True)
            .agg(
                Total=("AMT_CREDIT_SUM", "sum"),
                Customers=("SK_ID_CURR", "nunique")
            )
            .reset_index()
        )

        segment_data.columns = ["Segment", "Total", "Customers"]

        segment_data["Segment"] = segment_data["Segment"].astype(str)

        # Average per customer, so big and small segments can be compared
        segment_data["Average"] = (
            segment_data["Total"] / segment_data["Customers"]
        )

        segment_data["Label"] = segment_data["Average"].map(format_compact)

        fig_segment = px.bar(
            segment_data,
            x="Average",
            y="Segment",
            orientation="h",
            text="Label",
            custom_data=["Total", "Customers"],
            title="Avg Bureau Credit per Customer by Income Segment",
            color="Average",
            color_continuous_scale=["#635BFF", "#A855F7"],
            category_orders={"Segment": SEGMENT_LABELS}
        )

        fig_segment.update_traces(
            textposition="outside",
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Avg per customer: %{x:,.0f}<br>"
                "Total bureau credit: %{customdata[0]:,.0f}<br>"
                "Customers: %{customdata[1]:,}"
                "<extra></extra>"
            )
        )

        style_chart(
            fig_segment,
            coloraxis_showscale=False,
            xaxis_title="Average Bureau Credit per Customer",
            yaxis_title="",
            xaxis_tickformat="~s",
            yaxis_autorange="reversed"
        )

        st.plotly_chart(
            fig_segment,
            use_container_width=True,
            key="bureau_segment_chart"
        )


# -----------------------------------------------------
# 12.2 CREDIT DISTRIBUTION BY DAYS CREDIT (BAR CHART)
# -----------------------------------------------------

with detail_col2:
    with st.container(key="chart_card_days_credit"):

        age_bands = pd.cut(
            df["DAYS_AGO"],
            bins=YEAR_EDGES,
            labels=YEAR_LABELS,
            right=False
        )

        days_counts = pd.DataFrame({
            "Credit Opened": YEAR_LABELS,
            "Credits": (
                age_bands.value_counts()
                .reindex(YEAR_LABELS)
                .fillna(0)
                .astype(int)
                .values
            )
        })

        fig_days = px.bar(
            days_counts,
            x="Credit Opened",
            y="Credits",
            title="Credit Distribution by Days Credit",
            color_discrete_sequence=["#635BFF"],
            category_orders={"Credit Opened": YEAR_LABELS},
            text_auto=".3s"
        )

        fig_days.update_traces(
            textposition="outside",
            hovertemplate=(
                "<b>Opened %{x} before application</b><br>"
                "Credits: %{y:,}"
                "<extra></extra>"
            )
        )

        style_chart(
            fig_days,
            xaxis_title="How long before the application the credit was opened",
            yaxis_title="Bureau Credits"
        )

        st.plotly_chart(
            fig_days,
            use_container_width=True,
            key="bureau_days_credit_chart"
        )


# =====================================================
# 13. DATA PREVIEW
# =====================================================

st.markdown(
    '<div class="section-heading">Data Preview</div>',
    unsafe_allow_html=True
)

preview_columns = [
    "SK_ID_CURR",
    "SK_ID_BUREAU",
    "CREDIT_ACTIVE",
    "CREDIT_TYPE",
    "DAYS_CREDIT",
    "AMT_CREDIT_SUM",
    "AMT_CREDIT_SUM_DEBT",
    "AMT_CREDIT_SUM_OVERDUE",
    "TARGET",
]

display_columns = [col for col in preview_columns if col in df.columns]

with st.container(key="chart_card_preview"):

    st.markdown(
        build_preview_table(df[display_columns].head(PREVIEW_ROWS)),
        unsafe_allow_html=True
    )

st.caption(
    f"Showing the first {min(PREVIEW_ROWS, len(df)):,} of "
    f"{len(df):,} filtered bureau credits."
)

st.caption(
    "Source: Home Credit Default Risk — bureau.csv and application_train.csv"
)