import html as html_lib

import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "application_train.csv"

# Height (in pixels) of the charts in the Application Overview section.
# Change this one number to make those charts taller or shorter.
OVERVIEW_CHART_HEIGHT = 260

# Filter slider limits
INCOME_MIN, INCOME_MAX = 0, 10_000_000
CREDIT_MIN, CREDIT_MAX = 0, 5_000_000

TARGET_FILTER_OPTIONS = [
    "All",
    "No Payment Difficulties (0)",
    "Payment Difficulties (1)"
]

GENDER_LABELS = {
    "M": "Male",
    "F": "Female",
    "XNA": "Unknown"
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

    if pd.isna(value):
        return "N/A"

    return f"{value:,.0f}"


PREVIEW_LABELS = {
    "SK_ID_CURR": "Customer ID",
    "TARGET": "Repayment Status",
    "NAME_CONTRACT_TYPE": "Contract Type",
    "CODE_GENDER": "Gender",
    "AMT_CREDIT": "Credit Amount",
    "AMT_INCOME_TOTAL": "Income",
    "AMT_ANNUITY": "Annuity",
}

PREVIEW_AMOUNT_COLUMNS = {"AMT_CREDIT", "AMT_INCOME_TOTAL", "AMT_ANNUITY"}


def format_preview_cell(column, value):
    """Return the <td> HTML for one cell of the data preview table."""

    if pd.isna(value):
        return '<td class="muted">&mdash;</td>'

    if column == "TARGET":
        if int(value) == 1:
            return '<td><span class="badge badge-risk">Difficulties</span></td>'
        return '<td><span class="badge badge-ok">No Difficulties</span></td>'

    if column in PREVIEW_AMOUNT_COLUMNS:
        return f'<td class="num">{value:,.0f}</td>'

    if column == "CODE_GENDER":
        value = GENDER_LABELS.get(value, value)

    if isinstance(value, float):
        value = f"{value:,.2f}"

    return f"<td>{html_lib.escape(str(value))}</td>"


def build_preview_table(data):
    """Turn a DataFrame into a themed HTML table (single line, no blank
    lines, so Markdown renders it as HTML)."""

    header_cells = "".join(
        f'<th class="{"num" if column in PREVIEW_AMOUNT_COLUMNS else ""}">'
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


# =====================================================
# 3. DATA LOADING
# =====================================================

@st.cache_data
def load_application_data(file_path):

    return pd.read_csv(
        file_path,
        low_memory=False
    )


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
    min-height: 125px;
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

.insight-card {
    background: #15182A;
    border: 1px solid #262A40;
    border-radius: 14px;
    padding: 18px;
    margin-bottom: 10px;
}

.insight-title {
    color: #A5A1FF;
    font-size: 12px;
    font-weight: 600;
}

.insight-value {
    color: #FFFFFF;
    font-size: 19px;
    font-weight: 700;
    margin-top: 8px;
}

.insight-description {
    color: #9298B2;
    font-size: 11px;
    margin-top: 5px;
}

/* Chart cards.
   Each chart container is created with key="chart_card_N", and
   Streamlit adds the class "st-key-chart_card_N" to it. This is
   more reliable than targeting Streamlit's internal test IDs. */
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

/* Filter box: background, border and spacing.
   The color is set on the card, the form and the inner block so that
   no Streamlit wrapper can show through with a different color. */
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

/* Range sliders: recolor red -> purple.
   Streamlit paints the slider line, handles and value labels in the
   theme red (rgb(207, 66, 80)) using generated class names, so they
   can't be targeted one by one. Instead the whole slider widget is
   hue-shifted from red to purple. Neutral grey parts are unaffected.
   If you later set primaryColor = "#635BFF" in .streamlit/config.toml,
   delete this rule, otherwise the color will be shifted twice. */
[data-testid="stSlider"] {
    filter: hue-rotate(249deg) saturate(1.2) brightness(1.15);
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
📊 Executive Overview
</div>
<div class="main-description">
A consolidated view of loan applications, customer profiles
and credit portfolio risk.
</div>
""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# =====================================================
# 6. LOAD DATASET
# =====================================================

if not DATA_PATH.exists():

    st.warning("Application dataset not found.")

    st.markdown("""
    Please place the Home Credit dataset inside the project:

    **Expected file location**

    `data/application_train.csv`
    """)

    st.stop()


try:

    df_full = load_application_data(str(DATA_PATH))

except Exception as error:

    st.error(f"Unable to load dataset: {error}")
    st.stop()


# =====================================================
# 7. DATA VALIDATION
# =====================================================

required_columns = [
    "TARGET",
    "AMT_CREDIT",
    "AMT_INCOME_TOTAL",
    "AMT_ANNUITY",
    "NAME_CONTRACT_TYPE",
    "NAME_EDUCATION_TYPE"
]

missing_columns = [
    column for column in required_columns
    if column not in df_full.columns
]

if missing_columns:

    st.error(
        "Required dataset columns are missing: "
        + ", ".join(missing_columns)
    )

    st.stop()


# =====================================================
# 8. FILTERS
# =====================================================

ALL = "All"

# Available options (taken from the full dataset)
contract_options = sorted(
    df_full["NAME_CONTRACT_TYPE"].dropna().unique().tolist()
)

has_gender = "CODE_GENDER" in df_full.columns

gender_options = (
    sorted(df_full["CODE_GENDER"].dropna().unique().tolist())
    if has_gender
    else []
)


def commit_filters():
    """Save the current widget values as the APPLIED filters.
    Only these saved values are used to filter the data."""
    st.session_state["applied_filters"] = {
        "contract": st.session_state["f_contract"],
        "gender": st.session_state["f_gender"],
        "target": st.session_state["f_target"],
        "income": tuple(st.session_state["f_income"]),
        "credit": tuple(st.session_state["f_credit"]),
    }


def apply_filters():
    """Runs when 'Apply Filters' is clicked."""
    commit_filters()


def reset_filters():
    """Runs when 'Reset' is clicked (and on the first page load)."""
    st.session_state["f_contract"] = ALL
    st.session_state["f_gender"] = ALL
    st.session_state["f_target"] = TARGET_FILTER_OPTIONS[0]
    st.session_state["f_income"] = (INCOME_MIN, INCOME_MAX)
    st.session_state["f_credit"] = (CREDIT_MIN, CREDIT_MAX)
    commit_filters()


# Initialise filter state on the first run
if "applied_filters" not in st.session_state:
    reset_filters()


st.markdown(
    '<div class="section-heading">Filters</div>',
    unsafe_allow_html=True
)

with st.container(key="chart_card_filters"):

    # Widgets inside a form do not trigger a rerun when changed.
    # Nothing is filtered until the Apply Filters button is clicked.
    with st.form("filters_form", border=False):

        f_row1 = st.columns(3)

        with f_row1[0]:
            st.selectbox(
                "Contract Type",
                options=[ALL] + contract_options,
                key="f_contract"
            )

        with f_row1[1]:
            if has_gender:
                st.selectbox(
                    "Gender",
                    options=[ALL] + gender_options,
                    format_func=lambda code: GENDER_LABELS.get(code, code),
                    key="f_gender"
                )
            else:
                st.caption("Gender column (CODE_GENDER) not found.")

        with f_row1[2]:
            st.selectbox(
                "Target (Repayment Status)",
                options=TARGET_FILTER_OPTIONS,
                key="f_target"
            )

        f_row2 = st.columns(2)

        with f_row2[0]:
            st.slider(
                "Income Range",
                min_value=INCOME_MIN,
                max_value=INCOME_MAX,
                step=50_000,
                format="%d",
                key="f_income"
            )

        with f_row2[1]:
            st.slider(
                "Credit Range",
                min_value=CREDIT_MIN,
                max_value=CREDIT_MAX,
                step=25_000,
                format="%d",
                key="f_credit"
            )

        button_col1, button_col2, _ = st.columns([1, 1, 4])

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
# A filter is only applied when it differs from its default,
# so with the default settings the entire dataset is shown
# (including rare incomes/credits above the slider limits).
# -----------------------------------------------------

applied = st.session_state["applied_filters"]

mask = pd.Series(True, index=df_full.index)

if applied["contract"] != ALL:
    mask &= df_full["NAME_CONTRACT_TYPE"] == applied["contract"]

if has_gender and applied["gender"] != ALL:
    mask &= df_full["CODE_GENDER"] == applied["gender"]

if applied["target"] == TARGET_FILTER_OPTIONS[1]:
    mask &= df_full["TARGET"] == 0
elif applied["target"] == TARGET_FILTER_OPTIONS[2]:
    mask &= df_full["TARGET"] == 1

if applied["income"] != (INCOME_MIN, INCOME_MAX):
    mask &= df_full["AMT_INCOME_TOTAL"].between(*applied["income"])

if applied["credit"] != (CREDIT_MIN, CREDIT_MAX):
    mask &= df_full["AMT_CREDIT"].between(*applied["credit"])

# From here on, "df" is the filtered dataset used by every section
df = df_full[mask]

st.caption(
    f"Showing {len(df):,} of {len(df_full):,} applications "
    f"({len(df) / len(df_full) * 100:.1f}%)"
)

if df.empty:

    st.warning(
        "No applications match the applied filters. "
        "Try widening the ranges or click **Reset**."
    )

    st.stop()


st.markdown("<br>", unsafe_allow_html=True)


# =====================================================
# 9. KPI CALCULATIONS
# =====================================================

total_applicants = len(df)

valid_targets = df["TARGET"].dropna()

default_rate = (
    valid_targets.mean() * 100
    if not valid_targets.empty
    else 0
)

average_credit = df["AMT_CREDIT"].mean()

average_income = df["AMT_INCOME_TOTAL"].mean()

average_annuity = df["AMT_ANNUITY"].mean()


# =====================================================
# 10. KEY PERFORMANCE INDICATORS
# =====================================================

st.markdown(
    '<div class="section-heading">Key Performance Indicators</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'Key metrics summarizing the overall credit portfolio.'
    '</div>',
    unsafe_allow_html=True
)


kpis = [

    (
        "TOTAL APPLICANTS",
        f"{total_applicants:,}",
        "Total loan applications"
    ),

    (
        "DEFAULT RATE",
        f"{default_rate:.2f}%",
        "Payment difficulty rate"
    ),

    (
        "AVERAGE LOAN",
        format_amount(average_credit),
        "Average credit amount"
    ),

    (
        "AVERAGE INCOME",
        format_amount(average_income),
        "Average applicant income"
    ),

    (
        "AVERAGE ANNUITY",
        format_amount(average_annuity),
        "Average loan annuity"
    )

]


kpi_columns = st.columns(5)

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
# 11. APPLICATION OVERVIEW
# =====================================================

st.markdown(
    '<div class="section-heading">Application Overview</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'Understand application distribution and repayment outcomes.'
    '</div>',
    unsafe_allow_html=True
)


chart_col1, chart_col2, chart_col3 = st.columns(3)


# -----------------------------------------------------
# 11.1 REPAYMENT STATUS DISTRIBUTION
# -----------------------------------------------------

with chart_col1:
    with st.container(key="chart_card_1"):

        target_counts = (
            df["TARGET"]
            .value_counts()
            .reindex([0, 1], fill_value=0)
            .rename_axis("Repayment Status")
            .reset_index(name="Applications")
        )

        target_counts["Repayment Status"] = (
            target_counts["Repayment Status"]
            .map({
                0: "No Payment Difficulties",
                1: "Payment Difficulties"
            })
        )

        fig_target = px.pie(
            target_counts,
            names="Repayment Status",
            values="Applications",
            hole=0.65,
            title="Repayment Status Distribution",
            color="Repayment Status",
            color_discrete_map={
                "No Payment Difficulties": "#635BFF",
                "Payment Difficulties": "#F05B78"
            }
        )

        fig_target.update_traces(
            textposition="inside",
            textinfo="percent"
        )

        fig_target.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#F5F5FA",
            legend_title_text="",
            height=OVERVIEW_CHART_HEIGHT,
            title_font_size=14,
            margin=dict(l=10, r=10, t=40, b=10)
        )

        st.plotly_chart(
            fig_target,
            use_container_width=True,
            key="repayment_status_chart_1"
        )


# -----------------------------------------------------
# 11.2 CONTRACT TYPE DISTRIBUTION
# -----------------------------------------------------

with chart_col2:
    with st.container(key="chart_card_2"):

        contract_data = (
            df["NAME_CONTRACT_TYPE"]
            .fillna("Unknown")
            .value_counts()
            .reset_index()
        )

        contract_data.columns = [
            "Contract Type",
            "Applications"
        ]

        fig_contract = px.bar(
            contract_data,
            x="Contract Type",
            y="Applications",
            title="Applications by Contract Type",
            color="Contract Type",
            color_discrete_sequence=[
                "#635BFF",
                "#A855F7",
                "#3986F6"
            ],
            text_auto=".2s"
        )

        fig_contract.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#F5F5FA",
            showlegend=False,
            xaxis_title="Contract Type",
            yaxis_title="Applications",
            height=OVERVIEW_CHART_HEIGHT,
            title_font_size=14,
            margin=dict(l=10, r=10, t=40, b=10)
        )

        st.plotly_chart(
            fig_contract,
            use_container_width=True,
            key="contract_type_chart"
        )


# -----------------------------------------------------
# 11.3 DEFAULTS VS NON-DEFAULTS DISTRIBUTION
# -----------------------------------------------------

with chart_col3:
    with st.container(key="chart_card_3"):

        # Prepare default distribution data
        default_counts = (
            df["TARGET"]
            .value_counts()
            .reindex([0, 1], fill_value=0)
            .rename_axis("Default Status")
            .reset_index(name="Applications")
        )

        # Rename default categories
        default_counts["Default Status"] = (
            default_counts["Default Status"]
            .map({
                0: "Non-Defaults",
                1: "Defaults"
            })
        )

        # Create pie chart
        fig_default = px.pie(
            default_counts,
            names="Default Status",
            values="Applications",
            hole=0.65,
            title="Defaults vs Non-Defaults",
            color="Default Status",
            color_discrete_map={
                "Non-Defaults": "#635BFF",
                "Defaults": "#F05B78"
            }
        )

        # Chart styling
        fig_default.update_traces(
            textposition="inside",
            textinfo="percent",
            hovertemplate=(
                "<b>%{label}</b><br>"
                "Applications: %{value:,}<br>"
                "Percentage: %{percent}"
                "<extra></extra>"
            )
        )

        fig_default.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#F5F5FA",
            legend_title_text="",
            height=OVERVIEW_CHART_HEIGHT,
            title_font_size=14,
            margin=dict(
                l=10,
                r=10,
                t=40,
                b=10
            )
        )

        # Display chart
        st.plotly_chart(
            fig_default,
            use_container_width=True,
            key="defaults_distribution_chart"
        )


# -----------------------------------------------------
# 11.4 INCOME VS CREDIT AMOUNT - SCATTER PLOT
# -----------------------------------------------------

st.markdown("### Income vs Credit Amount")

st.caption(
    "Explore the relationship between applicant income "
    "and the requested credit amount."
)

# Prepare scatter plot data
scatter_data = df[
    ["AMT_INCOME_TOTAL", "AMT_CREDIT", "TARGET"]
].dropna().copy()

# Remove invalid values
scatter_data = scatter_data[
    (scatter_data["AMT_INCOME_TOTAL"] > 0) &
    (scatter_data["AMT_CREDIT"] > 0)
]

# Remove extreme credit values only
if not scatter_data.empty:
    credit_limit = scatter_data["AMT_CREDIT"].quantile(0.99)

    scatter_data = scatter_data[
        scatter_data["AMT_CREDIT"] <= credit_limit
    ]

# Create scatter plot if data is available
if not scatter_data.empty:
    with st.container(key="chart_card_4"):
        fig_scatter = px.scatter(
            scatter_data,
            x="AMT_INCOME_TOTAL",
            y="AMT_CREDIT",
            color="TARGET",
            color_discrete_map={
                0: "#635BFF",
                1: "#F05B78"
            },
            opacity=0.55,
            title="Applicant Income vs Credit Amount",
            labels={
                "AMT_INCOME_TOTAL": "Applicant Income",
                "AMT_CREDIT": "Credit Amount",
                "TARGET": "Repayment Status"
            },
            hover_data={
                "AMT_INCOME_TOTAL": ":,.0f",
                "AMT_CREDIT": ":,.0f"
            }
        )

        # Chart layout
        fig_scatter.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#F5F5FA",
            legend_title_text="Repayment Status",

            # X-axis: Applicant Income
            xaxis=dict(
                title="Applicant Income",
                tickmode="array",
                tickvals=list(range(200000, 2000001, 200000)),
                ticktext=[
                    f"{value // 1000}K"
                    for value in range(200000, 2000001, 200000)
                ],
                range=[0, 2000000],
                autorange=False
            ),

            # Y-axis: Credit Amount
            yaxis=dict(
                title="Credit Amount",
                tickformat="~s"
            ),

            margin=dict(
                l=20,
                r=20,
                t=60,
                b=20
            )
        )

        # Marker styling
        fig_scatter.update_traces(
            marker=dict(size=6)
        )

        # Display chart
        st.plotly_chart(
            fig_scatter,
            use_container_width=True,
            key="income_credit_scatter"
        )

else:
    st.info("No valid records available to display scatter chart.")


# =====================================================
# 12. CUSTOMER AND CREDIT RISK INSIGHTS
# =====================================================

st.markdown(
    '<div class="section-heading">'
    'Customer & Credit Risk Insights'
    '</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'Explore how customer characteristics relate to repayment risk.'
    '</div>',
    unsafe_allow_html=True
)


insight_col1, insight_col2 = st.columns(2)


# -----------------------------------------------------
# 12.1 DEFAULT RATE BY EDUCATION
# -----------------------------------------------------

with insight_col1:
    with st.container(key="chart_card_5"):
        education_data = (
            df.groupby("NAME_EDUCATION_TYPE")["TARGET"]
            .mean()
            .mul(100)
            .reset_index()
            .sort_values("TARGET", ascending=False)
        )

        education_data.columns = [
            "Education Type",
            "Default Rate"
        ]

        fig_education = px.bar(
            education_data,
            x="Education Type",
            y="Default Rate",
            title="Default Rate by Education Level",
            color="Default Rate",
            color_continuous_scale=[
                "#635BFF",
                "#F05B78"
            ],
            text_auto=".2f"
        )

        fig_education.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#F5F5FA",
            coloraxis_showscale=False,
            xaxis_title="Education Level",
            yaxis_title="Default Rate (%)",
            margin=dict(l=15, r=15, t=55, b=15)
        )

        st.plotly_chart(
            fig_education,
            use_container_width=True,
            key="education_default_chart"
        )


# -----------------------------------------------------
# 12.2 APPLICANT INCOME DISTRIBUTION
# -----------------------------------------------------

with insight_col2:
    with st.container(key="chart_card_6"):
        income_data = (
            df["AMT_INCOME_TOTAL"]
            .replace([float("inf"), float("-inf")], pd.NA)
            .dropna()
        )

        income_data = income_data[income_data > 0]

        if not income_data.empty:

            income_limit = income_data.quantile(0.99)

            income_data = income_data[
                income_data <= income_limit
            ]

            fig_income = px.histogram(
                x=income_data,
                nbins=40,
                title="Applicant Income Distribution",
                labels={
                    "x": "Applicant Income",
                    "count": "Number of Applicants"
                },
                color_discrete_sequence=["#635BFF"]
            )

            fig_income.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="#F5F5FA",
                xaxis_title="Applicant Income",
                yaxis_title="Number of Applicants",
                margin=dict(l=15, r=15, t=55, b=15)
            )

            st.plotly_chart(
                fig_income,
                use_container_width=True,
                key="income_distribution_chart"
            )

        else:

            st.info("No valid income values are available.")


# =====================================================
# 13. PORTFOLIO INSIGHTS
# =====================================================

st.markdown(
    '<div class="section-heading">Portfolio Insights</div>',
    unsafe_allow_html=True
)

# Highest default-rate education category
if not education_data.empty:

    highest_risk_education = education_data.iloc[0]

    risk_category = highest_risk_education["Education Type"]

    risk_rate = highest_risk_education["Default Rate"]

else:

    risk_category = "N/A"
    risk_rate = 0


# Most common contract type
if not contract_data.empty:

    popular_contract = contract_data.iloc[0]["Contract Type"]

    popular_contract_count = contract_data.iloc[0]["Applications"]

else:

    popular_contract = "N/A"
    popular_contract_count = 0


insight1, insight2, insight3 = st.columns(3)


with insight1:

    render_html(f"""
    <div class="insight-card">
        <div class="insight-title">HIGHEST DEFAULT-RATE EDUCATION GROUP</div>
        <div class="insight-value">{risk_category}</div>
        <div class="insight-description">Default rate: {risk_rate:.2f}%</div>
    </div>
    """)


with insight2:

    render_html(f"""
    <div class="insight-card">
        <div class="insight-title">MOST COMMON CONTRACT TYPE</div>
        <div class="insight-value">{popular_contract}</div>
        <div class="insight-description">{popular_contract_count:,} applications</div>
    </div>
    """)


with insight3:

    render_html(f"""
    <div class="insight-card">
        <div class="insight-title">MISSING DATA VALUES</div>
        <div class="insight-value">{df.isna().sum().sum():,}</div>
        <div class="insight-description">Missing values across all dataset columns</div>
    </div>
    """)


# =====================================================
# 14. DATA PREVIEW
# =====================================================

st.markdown(
    '<div class="section-heading">Data Preview</div>',
    unsafe_allow_html=True
)

preview_columns = [
    "SK_ID_CURR",
    "TARGET",
    "NAME_CONTRACT_TYPE",
    "CODE_GENDER",
    "AMT_CREDIT",
    "AMT_INCOME_TOTAL",
    "AMT_ANNUITY",
]

display_columns = [col for col in preview_columns if col in df.columns]

# Fall back to the first few columns if none of the preferred ones exist
if not display_columns:
    display_columns = list(df.columns[:8])

PREVIEW_ROWS = 5

with st.container(key="chart_card_7"):

    st.markdown(
        build_preview_table(df[display_columns].head(PREVIEW_ROWS)),
        unsafe_allow_html=True
    )

st.caption(
    f"Showing the first {min(PREVIEW_ROWS, len(df)):,} of "
    f"{len(df):,} filtered applications."
)


st.caption(
    "Source: Home Credit Default Risk — application_train.csv"
)