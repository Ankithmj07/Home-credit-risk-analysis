
import html as html_lib

import pandas as pd
import plotly.express as px
import streamlit as st
from pathlib import Path


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "application_train.csv"

CHART_HEIGHT = 280
PREVIEW_ROWS = 10

ALL = "All"

STATUS_LABELS = {
    0: "Non-Default",
    1: "Default"
}

STATUS_COLORS = {
    "Non-Default": "#635BFF",
    "Default": "#F05B78"
}

GENDER_LABELS = {
    "M": "Male",
    "F": "Female",
    "XNA": "Unknown"
}

INCOME_BANDS = [
    ("Under 100K", 0, 100_000),
    ("100K - 200K", 100_000, 200_000),
    ("200K - 300K", 200_000, 300_000),
    ("300K - 500K", 300_000, 500_000),
    ("500K and above", 500_000, float("inf")),
]

AGE_BANDS = [
    ("18 - 25", 18, 26),
    ("26 - 35", 26, 36),
    ("36 - 45", 36, 46),
    ("46 - 55", 46, 56),
    ("56 - 65", 56, 66),
    ("66 and above", 66, float("inf")),
]

INCOME_BAND_LOOKUP = {
    label: (low, high)
    for label, low, high in INCOME_BANDS
}

AGE_BAND_LOOKUP = {
    label: (low, high)
    for label, low, high in AGE_BANDS
}

AGE_ORDER = [label for label, _, _ in AGE_BANDS]
INCOME_ORDER = [label for label, _, _ in INCOME_BANDS]

# Optional predicted probability columns.
# The original Home Credit dataset does not contain these.
PD_CANDIDATES = [
    "PD",
    "PREDICTED_PD",
    "DEFAULT_PROBABILITY",
    "PREDICTED_DEFAULT_PROBABILITY",
    "PROBABILITY_OF_DEFAULT",
]

USE_COLUMNS = {
    "SK_ID_CURR",
    "TARGET",
    "NAME_CONTRACT_TYPE",
    "CODE_GENDER",
    "NAME_EDUCATION_TYPE",
    "AMT_INCOME_TOTAL",
    "AMT_CREDIT",
    "DAYS_BIRTH",
    *PD_CANDIDATES,
}

REQUIRED_COLUMNS = [
    "TARGET",
    "NAME_CONTRACT_TYPE",
    "CODE_GENDER",
    "NAME_EDUCATION_TYPE",
    "AMT_INCOME_TOTAL",
    "AMT_CREDIT",
    "DAYS_BIRTH",
]

PREVIEW_LABELS = {
    "SK_ID_CURR": "Customer ID",
    "NAME_CONTRACT_TYPE": "Contract Type",
    "CODE_GENDER": "Gender",
    "NAME_EDUCATION_TYPE": "Education",
    "AMT_INCOME_TOTAL": "Income",
    "AMT_CREDIT": "Credit Amount",
    "AGE": "Age",
    "AGE_GROUP": "Age Group",
    "INCOME_BAND": "Income Band",
    "TARGET": "Default Status",
}

AMOUNT_COLUMNS = {
    "AMT_INCOME_TOTAL",
    "AMT_CREDIT",
}


# =====================================================
# 2. HELPER FUNCTIONS
# =====================================================

def render_html(content):
    cleaned = " ".join(
        line.strip()
        for line in content.splitlines()
        if line.strip()
    )
    st.markdown(cleaned, unsafe_allow_html=True)


def format_amount(value):
    if pd.isna(value):
        return "N/A"

    return f"{value:,.0f}"


def format_compact(value):
    if pd.isna(value):
        return "N/A"

    if abs(value) >= 1_000_000_000:
        return f"{value / 1_000_000_000:.2f}B"

    if abs(value) >= 1_000_000:
        return f"{value / 1_000_000:.2f}M"

    if abs(value) >= 1_000:
        return f"{value / 1_000:.1f}K"

    return f"{value:,.0f}"


def format_percent(value):
    if pd.isna(value):
        return "N/A"

    return f"{value:.1f}%"


def style_chart(fig, **layout):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#F5F5FA",
        height=CHART_HEIGHT,
        title_font_size=14,
        margin=dict(l=10, r=10, t=45, b=10),
        **layout
    )

    return fig


def calculate_default_rate(data, group_column):
    result = (
        data.groupby(group_column, observed=True)
        .agg(
            Default_Rate=("TARGET", "mean"),
            Applications=("TARGET", "size")
        )
        .reset_index()
    )

    result["Default_Rate"] *= 100

    return result.sort_values(
        "Default_Rate",
        ascending=False
    )


def format_preview_cell(column, value):

    if pd.isna(value):
        return '<td class="muted">—</td>'

    if column == "TARGET":
        if int(value) == 1:
            return (
                '<td><span class="badge badge-risk">'
                'Default</span></td>'
            )

        return (
            '<td><span class="badge badge-ok">'
            'Non-Default</span></td>'
        )

    if column in AMOUNT_COLUMNS:
        return f'<td class="num">{value:,.0f}</td>'

    if column == "AGE":
        return f'<td class="num">{value:.0f}</td>'

    if column == "CODE_GENDER":
        value = GENDER_LABELS.get(value, value)

    return f'<td>{html_lib.escape(str(value))}</td>'


def build_preview_table(data):

    header_cells = "".join(
        f'<th>{html_lib.escape(PREVIEW_LABELS.get(column, column))}</th>'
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
        '<div class="preview-wrap">'
        '<table class="preview-table">'
        f"<thead><tr>{header_cells}</tr></thead>"
        f"<tbody>{body_rows}</tbody>"
        "</table></div>"
    )


# =====================================================
# 3. DATA LOADING
# =====================================================

@st.cache_data
def load_application_data(file_path):

    data = pd.read_csv(
        file_path,
        usecols=lambda column: column in USE_COLUMNS,
        low_memory=False
    )

    # Calculate applicant age.
    data["AGE"] = (
        data["DAYS_BIRTH"].abs() / 365.25
    )

    # Derive income bands.
    data["INCOME_BAND"] = pd.cut(
        data["AMT_INCOME_TOTAL"],
        bins=[
            0,
            100_000,
            200_000,
            300_000,
            500_000,
            float("inf")
        ],
        labels=INCOME_ORDER,
        right=False
    )

    # Derive age groups.
    data["AGE_GROUP"] = pd.cut(
        data["AGE"],
        bins=[18, 26, 36, 46, 56, 66, float("inf")],
        labels=AGE_ORDER,
        right=False
    )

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
    margin-top: 0;
    margin-bottom: 15px;
}

.section-description {
    color: #858BA7;
    font-size: 12px;
    margin-top: -10px;
    margin-bottom: 18px;
}

/* KPI cards */

.metric-card {
    background: linear-gradient(145deg, #15182A, #101323);
    border: 1px solid #262A40;
    border-radius: 15px;
    padding: 16px;
    min-height: 125px;
}

.metric-label {
    color: #9298B2;
    font-size: 9px;
    font-weight: 600;
    letter-spacing: 0.5px;
}

.metric-value {
    color: #FFFFFF;
    font-size: 19px;
    font-weight: 750;
    margin-top: 8px;
}

.metric-caption {
    color: #777F9B;
    font-size: 10px;
    margin-top: 6px;
}

/* Chart cards */

[class*="st-key-risk_chart_card"] {
    background: #15182A !important;
    border: 1px solid #262A40 !important;
    border-radius: 14px !important;
    padding: 10px !important;
    box-shadow: none !important;
}

[class*="st-key-risk_chart_card"]:hover {
    border-color: #635BFF !important;
}

/* Filter card */

.st-key-risk_chart_card_filters {
    background: #15182A !important;
    border: 1px solid #262A40 !important;
    border-radius: 14px !important;
    padding: 14px 16px !important;
}

/* Filter buttons */

[data-testid="stBaseButton-primaryFormSubmit"],
button[kind="primaryFormSubmit"] {
    background: linear-gradient(135deg, #635BFF, #A855F7) !important;
    border: none !important;
    border-radius: 10px !important;
}

[data-testid="stBaseButton-primaryFormSubmit"] *,
button[kind="primaryFormSubmit"] * {
    color: #FFFFFF !important;
    font-weight: 600 !important;
}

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

/* Plotly spacing */

div[data-testid="stPlotlyChart"] {
    margin-top: 8px;
}

/* Data preview */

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
    letter-spacing: 0.5px;
    text-transform: uppercase;
    text-align: center;
    padding: 12px 14px;
    border-bottom: 1px solid #303454;
    white-space: nowrap;
}

.preview-table tbody td {
    color: #D8DAE8;
    text-align: center;
    padding: 11px 14px;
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
    text-align: center;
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
    ⚠️ Default Risk Analysis
</div>
<div class="main-description">
    Analyze applicant default patterns, risk segments
    and repayment difficulties.
</div>
""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# =====================================================
# 6. LOAD DATASET
# =====================================================

if not DATA_PATH.exists():

    st.warning("Application dataset not found.")

    st.markdown(
        "**Expected file location:** `data/application_train.csv`"
    )

    st.stop()


try:
    df_full = load_application_data(str(DATA_PATH))

except Exception as error:
    st.error(f"Unable to load dataset: {error}")
    st.stop()


# =====================================================
# 7. DATA VALIDATION
# =====================================================

missing_columns = [
    column
    for column in REQUIRED_COLUMNS
    if column not in df_full.columns
]

if missing_columns:

    st.error(
        "Required dataset columns are missing: "
        + ", ".join(missing_columns)
    )

    st.stop()


# Detect an optional predicted probability column.
PD_COLUMN = next(
    (
        column
        for column in PD_CANDIDATES
        if column in df_full.columns
    ),
    None
)


# =====================================================
# 8. FILTERS
# =====================================================

contract_options = sorted(
    df_full["NAME_CONTRACT_TYPE"].dropna().unique().tolist()
)

gender_options = sorted(
    df_full["CODE_GENDER"].dropna().unique().tolist()
)

education_options = sorted(
    df_full["NAME_EDUCATION_TYPE"].dropna().unique().tolist()
)


def commit_filters():

    st.session_state["risk_applied_filters"] = {
        "contract": st.session_state["risk_contract"],
        "gender": st.session_state["risk_gender"],
        "education": st.session_state["risk_education"],
        "income": st.session_state["risk_income"],
        "age": st.session_state["risk_age"],
    }


def apply_filters():
    commit_filters()


def reset_filters():

    st.session_state["risk_contract"] = ALL
    st.session_state["risk_gender"] = ALL
    st.session_state["risk_education"] = ALL
    st.session_state["risk_income"] = ALL
    st.session_state["risk_age"] = ALL

    commit_filters()


if "risk_applied_filters" not in st.session_state:
    reset_filters()


st.markdown(
    '<div class="section-heading">Risk Filters</div>',
    unsafe_allow_html=True
)

with st.container(key="risk_chart_card_filters"):

    with st.form("risk_filters_form", border=False):

        filter_cols = st.columns(5)

        with filter_cols[0]:
            st.selectbox(
                "Contract Type",
                options=[ALL] + contract_options,
                key="risk_contract"
            )

        with filter_cols[1]:
            st.selectbox(
                "Gender",
                options=[ALL] + gender_options,
                format_func=lambda code: GENDER_LABELS.get(code, code),
                key="risk_gender"
            )

        with filter_cols[2]:
            st.selectbox(
                "Education",
                options=[ALL] + education_options,
                key="risk_education"
            )

        with filter_cols[3]:
            st.selectbox(
                "Income Band",
                options=[ALL] + INCOME_ORDER,
                key="risk_income"
            )

        with filter_cols[4]:
            st.selectbox(
                "Age Group",
                options=[ALL] + AGE_ORDER,
                key="risk_age"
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


# =====================================================
# 9. APPLY FILTERS
# =====================================================

applied = st.session_state["risk_applied_filters"]

mask = pd.Series(True, index=df_full.index)

if applied["contract"] != ALL:
    mask &= (
        df_full["NAME_CONTRACT_TYPE"] == applied["contract"]
    )

if applied["gender"] != ALL:
    mask &= (
        df_full["CODE_GENDER"] == applied["gender"]
    )

if applied["education"] != ALL:
    mask &= (
        df_full["NAME_EDUCATION_TYPE"] == applied["education"]
    )

if applied["income"] != ALL:

    income_low, income_high = INCOME_BAND_LOOKUP[
        applied["income"]
    ]

    mask &= (
        (df_full["AMT_INCOME_TOTAL"] >= income_low)
        & (df_full["AMT_INCOME_TOTAL"] < income_high)
    )

if applied["age"] != ALL:

    age_low, age_high = AGE_BAND_LOOKUP[
        applied["age"]
    ]

    mask &= (
        (df_full["AGE"] >= age_low)
        & (df_full["AGE"] < age_high)
    )


df = df_full[mask].copy()

st.caption(
    f"Showing {len(df):,} of {len(df_full):,} applications "
    f"({len(df) / len(df_full) * 100:.1f}%)"
)

if df.empty:
    st.warning(
        "No applications match the selected filters. "
        "Try different filters or click Reset."
    )
    st.stop()


# =====================================================
# 10. KPI CALCULATIONS
# =====================================================

total_applications = len(df)

total_defaults = int((df["TARGET"] == 1).sum())

non_default_customers = int((df["TARGET"] == 0).sum())

default_rate = df["TARGET"].mean() * 100

defaulters = df[df["TARGET"] == 1]

average_credit_defaulters = (
    defaulters["AMT_CREDIT"].mean()
)

average_income_defaulters = (
    defaulters["AMT_INCOME_TOTAL"].mean()
)

# High risk means predicted PD >= 20%.
# Do not substitute TARGET for predicted probability.

if PD_COLUMN is not None:

    pd_values = pd.to_numeric(
        df[PD_COLUMN],
        errors="coerce"
    )

    if pd_values.notna().any():

        pd_threshold = (
            0.20
            if pd_values.max() <= 1
            else 20
        )

        high_risk_count = int(
            (pd_values >= pd_threshold).sum()
        )

        high_risk_value = format_amount(high_risk_count)

        high_risk_caption = "Predicted PD ≥ 20%"

    else:

        high_risk_value = "N/A"
        high_risk_caption = "No valid PD scores"

else:

    high_risk_value = "N/A"
    high_risk_caption = "Requires predicted PD scores"


# =====================================================
# 11. KPI CARDS
# =====================================================

st.markdown(
    '<div class="section-heading">Default Risk Snapshot</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'Key indicators for the selected loan applications.'
    '</div>',
    unsafe_allow_html=True
)

kpis = [

    (
        "TOTAL DEFAULTS",
        format_amount(total_defaults),
        "Applications with TARGET = 1"
    ),

    (
        "DEFAULT RATE",
        format_percent(default_rate),
        "Defaults / Total applications"
    ),

    (
        "NON-DEFAULT CUSTOMERS",
        format_compact(non_default_customers),
        "Applications with TARGET = 0"
    ),

    (
        "HIGH RISK APPLICATIONS",
        high_risk_value,
        high_risk_caption
    ),

    (
        "AVG. CREDIT (DEFAULTERS)",
        format_amount(average_credit_defaulters),
        "Mean credit amount of defaulters"
    ),

    (
        "AVG. INCOME (DEFAULTERS)",
        format_amount(average_income_defaulters),
        "Mean income of defaulters"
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
# 12. DEFAULT RISK DISTRIBUTION
# =====================================================

st.markdown(
    '<div class="section-heading">Default Risk Distribution</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'Understand how repayment difficulties vary across '
    'different customer segments.'
    '</div>',
    unsafe_allow_html=True
)

risk_col1, risk_col2, risk_col3 = st.columns(3)


# -----------------------------------------------------
# 12.1 DEFAULT VS NON-DEFAULT (PIE CHART)
# -----------------------------------------------------

with risk_col1:

    with st.container(key="risk_chart_card_status"):

        status_data = (
            df["TARGET"]
            .value_counts()
            .reindex([0, 1], fill_value=0)
            .rename_axis("Default Status")
            .reset_index(name="Applications")
        )

        status_data["Default Status"] = (
            status_data["Default Status"].map(STATUS_LABELS)
        )

        fig_status = px.pie(
            status_data,
            names="Default Status",
            values="Applications",
            hole=0.65,
            title="Default vs Non-Default",
            color="Default Status",
            color_discrete_map=STATUS_COLORS
        )

        fig_status.update_traces(
            textposition="inside",
            textinfo="percent",
            hovertemplate=(
                "<b>%{label}</b><br>"
                "Applications: %{value:,}<br>"
                "Share: %{percent}"
                "<extra></extra>"
            )
        )

        style_chart(
            fig_status,
            legend_title_text=""
        )

        st.plotly_chart(
            fig_status,
            use_container_width=True,
            key="risk_default_status_chart"
        )


# -----------------------------------------------------
# 12.2 DEFAULT RATE BY GENDER (BAR CHART)
# -----------------------------------------------------

with risk_col2:

    with st.container(key="risk_chart_card_gender"):

        gender_data = calculate_default_rate(
            df,
            "CODE_GENDER"
        )

        gender_data["Gender"] = (
            gender_data["CODE_GENDER"]
            .map(GENDER_LABELS)
        )

        fig_gender = px.bar(
            gender_data,
            x="Gender",
            y="Default_Rate",
            title="Default Rate by Gender",
            color="Gender",
            color_discrete_sequence=[
                "#635BFF",
                "#A855F7",
                "#3986F6"
            ],
            text_auto=".1f"
        )

        fig_gender.update_traces(
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Default rate: %{y:.1f}%<br>"
                "<extra></extra>"
            )
        )

        style_chart(
            fig_gender,
            showlegend=False,
            xaxis_title="Gender",
            yaxis_title="Default Rate (%)"
        )

        st.plotly_chart(
            fig_gender,
            use_container_width=True,
            key="risk_gender_chart"
        )


# -----------------------------------------------------
# 12.3 DEFAULT RATE BY EDUCATION (HORIZONTAL BAR)
# -----------------------------------------------------

with risk_col3:

    with st.container(key="risk_chart_card_education"):

        education_data = calculate_default_rate(
            df,
            "NAME_EDUCATION_TYPE"
        )

        fig_education = px.bar(
            education_data,
            x="Default_Rate",
            y="NAME_EDUCATION_TYPE",
            orientation="h",
            title="Default Rate by Education",
            color="Default_Rate",
            color_continuous_scale=[
                "#635BFF",
                "#F05B78"
            ],
            text_auto=".1f"
        )

        fig_education.update_layout(
            coloraxis_showscale=False
        )

        fig_education.update_traces(
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Default rate: %{x:.1f}%"
                "<extra></extra>"
            )
        )

        style_chart(
            fig_education,
            xaxis_title="Default Rate (%)",
            yaxis_title="",
            yaxis=dict(automargin=True)
        )

        st.plotly_chart(
            fig_education,
            use_container_width=True,
            key="risk_education_chart"
        )


# =====================================================
# 13. DEFAULT RATE BY CUSTOMER SEGMENT
# =====================================================

st.markdown(
    '<div class="section-heading">Default Rate by Customer Segment</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'Compare default rates across income levels, age groups '
    'and contract types.'
    '</div>',
    unsafe_allow_html=True
)

segment_col1, segment_col2, segment_col3 = st.columns(3)


# -----------------------------------------------------
# 13.1 DEFAULT RATE BY INCOME BAND
# -----------------------------------------------------

with segment_col1:

    with st.container(key="risk_chart_card_income"):

        income_data = calculate_default_rate(
            df.dropna(subset=["INCOME_BAND"]),
            "INCOME_BAND"
        )

        income_data["INCOME_BAND"] = pd.Categorical(
            income_data["INCOME_BAND"],
            categories=INCOME_ORDER,
            ordered=True
        )

        income_data = income_data.sort_values("INCOME_BAND")

        fig_income = px.bar(
            income_data,
            x="INCOME_BAND",
            y="Default_Rate",
            title="Default Rate by Income Band",
            color_discrete_sequence=["#635BFF"],
            text_auto=".1f"
        )

        fig_income.update_traces(
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Default rate: %{y:.1f}%"
                "<extra></extra>"
            )
        )

        style_chart(
            fig_income,
            showlegend=False,
            xaxis_title="Income Band",
            yaxis_title="Default Rate (%)"
        )

        st.plotly_chart(
            fig_income,
            use_container_width=True,
            key="risk_income_chart"
        )


# -----------------------------------------------------
# 13.2 DEFAULT RATE BY AGE GROUP
# -----------------------------------------------------

with segment_col2:

    with st.container(key="risk_chart_card_age"):

        age_data = calculate_default_rate(
            df.dropna(subset=["AGE_GROUP"]),
            "AGE_GROUP"
        )

        age_data["AGE_GROUP"] = pd.Categorical(
            age_data["AGE_GROUP"],
            categories=AGE_ORDER,
            ordered=True
        )

        age_data = age_data.sort_values("AGE_GROUP")

        fig_age = px.bar(
            age_data,
            x="AGE_GROUP",
            y="Default_Rate",
            title="Default Rate by Age Group",
            color_discrete_sequence=["#A855F7"],
            text_auto=".1f"
        )

        fig_age.update_traces(
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Default rate: %{y:.1f}%"
                "<extra></extra>"
            )
        )

        style_chart(
            fig_age,
            showlegend=False,
            xaxis_title="Age Group",
            yaxis_title="Default Rate (%)"
        )

        st.plotly_chart(
            fig_age,
            use_container_width=True,
            key="risk_age_chart"
        )


# -----------------------------------------------------
# 13.3 DEFAULT RATE BY CONTRACT TYPE
# -----------------------------------------------------

with segment_col3:

    with st.container(key="risk_chart_card_contract"):

        contract_data = calculate_default_rate(
            df,
            "NAME_CONTRACT_TYPE"
        )

        fig_contract = px.bar(
            contract_data,
            x="NAME_CONTRACT_TYPE",
            y="Default_Rate",
            title="Default Rate by Contract Type",
            color_discrete_sequence=["#3986F6"],
            text_auto=".1f"
        )

        fig_contract.update_traces(
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Default rate: %{y:.1f}%"
                "<extra></extra>"
            )
        )

        style_chart(
            fig_contract,
            showlegend=False,
            xaxis_title="Contract Type",
            yaxis_title="Default Rate (%)"
        )

        st.plotly_chart(
            fig_contract,
            use_container_width=True,
            key="risk_contract_chart"
        )


# =====================================================
# 14. DATA PREVIEW
# =====================================================

st.markdown(
    '<div class="section-heading">Data Preview</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'Preview applicant details and their default status.'
    '</div>',
    unsafe_allow_html=True
)

# Filter only defaulted applications
default_df = df[df["TARGET"] == 1].copy()

preview_columns = [
    "SK_ID_CURR",
    "NAME_CONTRACT_TYPE",
    "CODE_GENDER",
    "NAME_EDUCATION_TYPE",
    "AGE",
    "AGE_GROUP",
    "INCOME_BAND",
    "AMT_INCOME_TOTAL",
    "AMT_CREDIT",
    "TARGET",
]

display_columns = [
    column
    for column in preview_columns
    if column in default_df.columns
]

with st.container(key="risk_chart_card_preview"):

    if default_df.empty:
        st.info("No defaulted applications found for the selected filters.")
    else:
        render_html(
            build_preview_table(
                default_df[display_columns].head(PREVIEW_ROWS)
            )
        )

st.caption(
    f"Showing the first {min(PREVIEW_ROWS, len(default_df)):,} "
    f"of {len(default_df):,} defaulted applications."
)

st.caption(
    "Source: Home Credit Default Risk — application_train.csv"
)
