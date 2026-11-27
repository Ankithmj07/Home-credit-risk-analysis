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

# Height (in pixels) of every chart on this page.
# Change this one number to make the charts taller or shorter.
CHART_HEIGHT = 280

# Number of rows shown in the data preview table
PREVIEW_ROWS = 5

ALL = "All"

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

# Dropdown ranges: (label, lower bound, upper bound).
# A value matches when  lower <= value < upper.
INCOME_BANDS = [
    ("Under 100K", 0, 100_000),
    ("100K - 200K", 100_000, 200_000),
    ("200K - 300K", 200_000, 300_000),
    ("300K - 500K", 300_000, 500_000),
    ("500K and above", 500_000, float("inf")),
]

CREDIT_BANDS = [
    ("Under 250K", 0, 250_000),
    ("250K - 500K", 250_000, 500_000),
    ("500K - 750K", 500_000, 750_000),
    ("750K - 1M", 750_000, 1_000_000),
    ("1M and above", 1_000_000, float("inf")),
]

INCOME_BAND_LOOKUP = {label: (low, high) for label, low, high in INCOME_BANDS}
CREDIT_BAND_LOOKUP = {label: (low, high) for label, low, high in CREDIT_BANDS}

# Only these columns are read from the CSV (faster and lighter)
USE_COLUMNS = {
    "SK_ID_CURR",
    "TARGET",
    "NAME_CONTRACT_TYPE",
    "CODE_GENDER",
    "AMT_INCOME_TOTAL",
    "AMT_CREDIT",
    "AMT_ANNUITY",
    "AMT_GOODS_PRICE",
}

REQUIRED_COLUMNS = [
    "TARGET",
    "NAME_CONTRACT_TYPE",
    "CODE_GENDER",
    "AMT_INCOME_TOTAL",
    "AMT_CREDIT",
    "AMT_ANNUITY",
    "AMT_GOODS_PRICE",
]

PREVIEW_LABELS = {
    "SK_ID_CURR": "Customer ID",
    "NAME_CONTRACT_TYPE": "Contract Type",
    "CODE_GENDER": "Gender",
    "AMT_INCOME_TOTAL": "Income",
    "AMT_CREDIT": "Credit Amount",
    "AMT_ANNUITY": "Annuity",
    "AMT_GOODS_PRICE": "Goods Price",
    "LOAN_TO_INCOME": "Loan / Income",
    "ANNUITY_TO_INCOME": "Annuity / Income",
    "TARGET": "Repayment Status",
}

PREVIEW_AMOUNT_COLUMNS = {
    "AMT_INCOME_TOTAL",
    "AMT_CREDIT",
    "AMT_ANNUITY",
    "AMT_GOODS_PRICE",
}

PREVIEW_PERCENT_COLUMNS = {"LOAN_TO_INCOME", "ANNUITY_TO_INCOME"}

PREVIEW_NUMBER_COLUMNS = PREVIEW_AMOUNT_COLUMNS | PREVIEW_PERCENT_COLUMNS

STATUS_LABELS = {
    0: "No Payment Difficulties",
    1: "Payment Difficulties"
}

STATUS_COLORS = {
    "No Payment Difficulties": "#635BFF",
    "Payment Difficulties": "#F05B78"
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


def format_percent(value):

    if pd.isna(value):
        return "N/A"

    return f"{value:,.1f}%"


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

    if column in PREVIEW_PERCENT_COLUMNS:
        return f'<td class="num">{value:,.1f}%</td>'

    if column == "CODE_GENDER":
        value = GENDER_LABELS.get(value, value)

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
def load_application_data(file_path):

    data = pd.read_csv(
        file_path,
        usecols=lambda column: column in USE_COLUMNS,
        low_memory=False
    )

    # Ratios in percent. Rows with no income cannot have a ratio.
    income = data["AMT_INCOME_TOTAL"].where(data["AMT_INCOME_TOTAL"] > 0)

    data["LOAN_TO_INCOME"] = data["AMT_CREDIT"] / income * 100
    data["ANNUITY_TO_INCOME"] = data["AMT_ANNUITY"] / income * 100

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
    min-height: 125px;
}

.metric-label {
    color: #9298B2;
    font-size: 8px;
    font-weight: 600;
    letter-spacing: 0.5px;
}

.metric-value {
    color: #FFFFFF;
    font-size: 20px;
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
📋 Loan Application Analysis
</div>
<div class="main-description">
Explore loan sizes, affordability and contract mix across
loan applications.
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

missing_columns = [
    column for column in REQUIRED_COLUMNS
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

# Available options (taken from the full dataset)
contract_options = sorted(
    df_full["NAME_CONTRACT_TYPE"].dropna().unique().tolist()
)

gender_options = sorted(df_full["CODE_GENDER"].dropna().unique().tolist())


def commit_filters():
    """Save the current widget values as the APPLIED filters.
    Only these saved values are used to filter the data."""
    st.session_state["loan_applied_filters"] = {
        "contract": st.session_state["loan_contract"],
        "gender": st.session_state["loan_gender"],
        "income": st.session_state["loan_income"],
        "credit": st.session_state["loan_credit"],
        "target": st.session_state["loan_target"],
    }


def apply_filters():
    """Runs when 'Apply Filters' is clicked."""
    commit_filters()


def reset_filters():
    """Runs when 'Reset' is clicked (and on the first page load)."""
    st.session_state["loan_contract"] = ALL
    st.session_state["loan_gender"] = ALL
    st.session_state["loan_income"] = ALL
    st.session_state["loan_credit"] = ALL
    st.session_state["loan_target"] = TARGET_FILTER_OPTIONS[0]
    commit_filters()


# Initialise filter state on the first run
if "loan_applied_filters" not in st.session_state:
    reset_filters()


st.markdown(
    '<div class="section-heading">Filters</div>',
    unsafe_allow_html=True
)

with st.container(key="chart_card_filters"):

    # Widgets inside a form do not trigger a rerun when changed.
    # Nothing is filtered until the Apply Filters button is clicked.
    with st.form("loan_filters_form", border=False):

        filter_cols = st.columns(5)

        with filter_cols[0]:
            st.selectbox(
                "Contract Type",
                options=[ALL] + contract_options,
                key="loan_contract"
            )

        with filter_cols[1]:
            st.selectbox(
                "Gender",
                options=[ALL] + gender_options,
                format_func=lambda code: GENDER_LABELS.get(code, code),
                key="loan_gender"
            )

        with filter_cols[2]:
            st.selectbox(
                "Income Range",
                options=[ALL] + list(INCOME_BAND_LOOKUP.keys()),
                key="loan_income"
            )

        with filter_cols[3]:
            st.selectbox(
                "Credit Range",
                options=[ALL] + list(CREDIT_BAND_LOOKUP.keys()),
                key="loan_credit"
            )

        with filter_cols[4]:
            st.selectbox(
                "Target",
                options=TARGET_FILTER_OPTIONS,
                key="loan_target"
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

applied = st.session_state["loan_applied_filters"]

mask = pd.Series(True, index=df_full.index)

if applied["contract"] != ALL:
    mask &= df_full["NAME_CONTRACT_TYPE"] == applied["contract"]

if applied["gender"] != ALL:
    mask &= df_full["CODE_GENDER"] == applied["gender"]

if applied["income"] != ALL:
    income_low, income_high = INCOME_BAND_LOOKUP[applied["income"]]
    mask &= (
        (df_full["AMT_INCOME_TOTAL"] >= income_low)
        & (df_full["AMT_INCOME_TOTAL"] < income_high)
    )

if applied["credit"] != ALL:
    credit_low, credit_high = CREDIT_BAND_LOOKUP[applied["credit"]]
    mask &= (
        (df_full["AMT_CREDIT"] >= credit_low)
        & (df_full["AMT_CREDIT"] < credit_high)
    )

if applied["target"] == TARGET_FILTER_OPTIONS[1]:
    mask &= df_full["TARGET"] == 0
elif applied["target"] == TARGET_FILTER_OPTIONS[2]:
    mask &= df_full["TARGET"] == 1

# From here on, "df" is the filtered dataset used by every section
df = df_full[mask]

st.caption(
    f"Showing {len(df):,} of {len(df_full):,} loan applications "
    f"({len(df) / len(df_full) * 100:.1f}%)"
)

if df.empty:

    st.warning(
        "No loan applications match the applied filters. "
        "Try different filters or click **Reset**."
    )

    st.stop()


st.markdown("<br>", unsafe_allow_html=True)


# =====================================================
# 9. KPI CALCULATIONS
# =====================================================

total_loan_amount = df["AMT_CREDIT"].sum()

average_loan_amount = df["AMT_CREDIT"].mean()

median_loan_amount = df["AMT_CREDIT"].median()

# Average of each customer's own ratio (rows with no income are skipped)
average_loan_to_income = df["LOAN_TO_INCOME"].mean()

average_annuity_to_income = df["ANNUITY_TO_INCOME"].mean()

cash_loan_share = (df["NAME_CONTRACT_TYPE"] == "Cash loans").mean() * 100

average_goods_price = df["AMT_GOODS_PRICE"].mean()


# =====================================================
# 10. KEY PERFORMANCE INDICATORS
# =====================================================

st.markdown(
    '<div class="section-heading">Loan Snapshot</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'Key figures for the selected loan applications.'
    '</div>',
    unsafe_allow_html=True
)


kpis = [

    (
        "TOTAL LOAN AMOUNT",
        format_compact(total_loan_amount),
        f"{total_loan_amount:,.0f} in total"
    ),

    (
        "AVERAGE LOAN",
        format_amount(average_loan_amount),
        "Mean credit amount"
    ),

    (
        "MEDIAN LOAN",
        format_amount(median_loan_amount),
        "Middle credit amount"
    ),

    (
        "LOAN-TO-INCOME",
        format_percent(average_loan_to_income),
        "Avg. credit ÷ income"
    ),

    (
        "ANNUITY-TO-INCOME",
        format_percent(average_annuity_to_income),
        "Avg. annuity ÷ income"
    ),

    (
        "CASH LOAN SHARE",
        format_percent(cash_loan_share),
        "Applications that are cash loans"
    ),

    (
        "AVG GOODS PRICE",
        format_amount(average_goods_price),
        "Mean price of goods financed"
    ),

]


kpi_columns = st.columns(7)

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
# 11. LOAN AMOUNTS (2 COLUMNS)
# =====================================================

st.markdown(
    '<div class="section-heading">Loan Amounts</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'How big the loans are and where the money goes. '
    'The histogram leaves out the top 1% of loans so the bulk is readable.'
    '</div>',
    unsafe_allow_html=True
)


amount_col1, amount_col2 = st.columns(2)


# -----------------------------------------------------
# 11.1 LOAN AMOUNT DISTRIBUTION (HISTOGRAM)
# -----------------------------------------------------

with amount_col1:
    with st.container(key="chart_card_loan_amount"):

        loan_amounts = df["AMT_CREDIT"].dropna()

        loan_amounts = loan_amounts[
            loan_amounts <= loan_amounts.quantile(0.99)
        ]

        fig_amount = px.histogram(
            x=loan_amounts,
            nbins=40,
            title="Loan Amount Distribution",
            color_discrete_sequence=["#635BFF"]
        )

        fig_amount.update_traces(
            marker_line_width=0,
            hovertemplate=(
                "Loan amount: %{x}<br>"
                "Applications: %{y:,}"
                "<extra></extra>"
            )
        )

        style_chart(
            fig_amount,
            xaxis_title="Loan Amount",
            yaxis_title="Applications",
            xaxis_tickformat="~s",
            bargap=0.05
        )

        st.plotly_chart(
            fig_amount,
            use_container_width=True,
            key="loan_amount_chart"
        )


# -----------------------------------------------------
# 11.2 CREDIT AMOUNT BY CONTRACT TYPE (BAR CHART)
# -----------------------------------------------------

with amount_col2:
    with st.container(key="chart_card_credit_contract"):

        contract_credit = (
            df.groupby("NAME_CONTRACT_TYPE")
            .agg(
                Total=("AMT_CREDIT", "sum"),
                Average=("AMT_CREDIT", "mean"),
                Applications=("AMT_CREDIT", "size")
            )
            .reset_index()
            .sort_values("Total", ascending=False)
        )

        contract_credit["Label"] = contract_credit["Total"].map(
            format_compact
        )

        fig_credit = px.bar(
            contract_credit,
            x="NAME_CONTRACT_TYPE",
            y="Total",
            text="Label",
            custom_data=["Average", "Applications"],
            title="Total Credit Amount by Contract Type",
            color="NAME_CONTRACT_TYPE",
            color_discrete_sequence=["#635BFF", "#A855F7", "#3986F6"]
        )

        fig_credit.update_traces(
            textposition="outside",
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Total credit: %{y:,.0f}<br>"
                "Average: %{customdata[0]:,.0f}<br>"
                "Applications: %{customdata[1]:,}"
                "<extra></extra>"
            )
        )

        style_chart(
            fig_credit,
            showlegend=False,
            xaxis_title="",
            yaxis_title="Total Credit Amount",
            yaxis_tickformat="~s"
        )

        st.plotly_chart(
            fig_credit,
            use_container_width=True,
            key="credit_by_contract_chart"
        )


# =====================================================
# 12. AFFORDABILITY AND CONTRACT MIX (3 COLUMNS)
# =====================================================

st.markdown(
    '<div class="section-heading">Affordability & Contract Mix</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'How large loans and repayments are compared with income.'
    '</div>',
    unsafe_allow_html=True
)


mix_col1, mix_col2, mix_col3 = st.columns(3)


# -----------------------------------------------------
# 12.1 LOAN-TO-INCOME DISTRIBUTION (HISTOGRAM)
# -----------------------------------------------------

with mix_col1:
    with st.container(key="chart_card_loan_income"):

        loan_income = df["LOAN_TO_INCOME"].dropna()

        if loan_income.empty:

            st.info("No loan-to-income values are available.")

        else:

            ratio_limit = loan_income.quantile(0.99)

            fig_ratio = px.histogram(
                x=loan_income[loan_income <= ratio_limit],
                nbins=40,
                title="Loan-to-Income Distribution",
                color_discrete_sequence=["#A855F7"]
            )

            fig_ratio.update_traces(
                marker_line_width=0,
                hovertemplate=(
                    "Loan-to-income: %{x}%<br>"
                    "Applications: %{y:,}"
                    "<extra></extra>"
                )
            )

            # Dashed line at the average (only if it is inside the chart)
            if average_loan_to_income <= ratio_limit:
                fig_ratio.add_vline(
                    x=average_loan_to_income,
                    line_dash="dash",
                    line_color="#F05B78",
                    annotation_text=f"Avg {average_loan_to_income:,.0f}%",
                    annotation_font_color="#F58AA0",
                    annotation_position="top right"
                )

            style_chart(
                fig_ratio,
                xaxis_title="Loan-to-Income (%)",
                yaxis_title="Applications",
                bargap=0.05
            )

            st.plotly_chart(
                fig_ratio,
                use_container_width=True,
                key="loan_income_chart"
            )


# -----------------------------------------------------
# 12.2 ANNUITY-TO-INCOME COMPARISON (BAR CHART)
# -----------------------------------------------------

with mix_col2:
    with st.container(key="chart_card_annuity_income"):

        annuity_data = df.dropna(subset=["ANNUITY_TO_INCOME"]).copy()

        annuity_data["Repayment Status"] = annuity_data["TARGET"].map(
            STATUS_LABELS
        )

        annuity_compare = (
            annuity_data
            .groupby(
                ["NAME_CONTRACT_TYPE", "Repayment Status"],
                as_index=False
            )["ANNUITY_TO_INCOME"]
            .mean()
        )

        if annuity_compare.empty:

            st.info("No annuity-to-income values are available.")

        else:

            fig_annuity = px.bar(
                annuity_compare,
                x="NAME_CONTRACT_TYPE",
                y="ANNUITY_TO_INCOME",
                color="Repayment Status",
                barmode="group",
                title="Avg Annuity-to-Income by Contract Type",
                color_discrete_map=STATUS_COLORS,
                text_auto=".1f"
            )

            fig_annuity.update_traces(
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Annuity-to-income: %{y:.1f}%"
                    "<extra></extra>"
                )
            )

            style_chart(
                fig_annuity,
                xaxis_title="",
                yaxis_title="Annuity-to-Income (%)",
                legend_title_text="",
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=-0.35,
                    xanchor="center",
                    x=0.5
                )
            )

            st.plotly_chart(
                fig_annuity,
                use_container_width=True,
                key="annuity_income_chart"
            )


# -----------------------------------------------------
# 12.3 CONTRACT TYPE SHARE (PIE CHART)
# -----------------------------------------------------

with mix_col3:
    with st.container(key="chart_card_contract_share"):

        contract_share = (
            df["NAME_CONTRACT_TYPE"]
            .fillna("Unknown")
            .value_counts()
            .reset_index()
        )

        contract_share.columns = ["Contract Type", "Applications"]

        fig_share = px.pie(
            contract_share,
            names="Contract Type",
            values="Applications",
            hole=0.65,
            title="Contract Type Share",
            color="Contract Type",
            color_discrete_sequence=["#635BFF", "#A855F7", "#3986F6"]
        )

        fig_share.update_traces(
            textposition="inside",
            textinfo="percent",
            hovertemplate=(
                "<b>%{label}</b><br>"
                "Applications: %{value:,}<br>"
                "Share: %{percent}"
                "<extra></extra>"
            )
        )

        style_chart(fig_share, legend_title_text="")

        st.plotly_chart(
            fig_share,
            use_container_width=True,
            key="contract_share_chart"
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
    "NAME_CONTRACT_TYPE",
    "CODE_GENDER",
    "AMT_INCOME_TOTAL",
    "AMT_CREDIT",
    "AMT_ANNUITY",
    "AMT_GOODS_PRICE",
    "LOAN_TO_INCOME",
    "ANNUITY_TO_INCOME",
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
    f"{len(df):,} filtered loan applications."
)

st.caption(
    "Source: Home Credit Default Risk — application_train.csv"
)