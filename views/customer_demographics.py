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

# Age groups (ages are calculated from DAYS_BIRTH)
AGE_BINS = [0, 30, 40, 50, 60, float("inf")]
AGE_LABELS = ["Under 30", "30-39", "40-49", "50-59", "60+"]

# Family statuses counted as "Married" in the KPI card.
# Add "Civil marriage" here if you want it included.
MARRIED_STATUSES = {"Married"}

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

# Only these columns are read from the CSV (faster and lighter)
USE_COLUMNS = {
    "SK_ID_CURR",
    "TARGET",
    "CODE_GENDER",
    "DAYS_BIRTH",
    "NAME_FAMILY_STATUS",
    "NAME_EDUCATION_TYPE",
    "CNT_CHILDREN",
    "CNT_FAM_MEMBERS",
}

REQUIRED_COLUMNS = [
    "TARGET",
    "CODE_GENDER",
    "DAYS_BIRTH",
    "NAME_FAMILY_STATUS",
    "NAME_EDUCATION_TYPE",
    "CNT_CHILDREN",
    "CNT_FAM_MEMBERS",
]

PREVIEW_LABELS = {
    "SK_ID_CURR": "Customer ID",
    "CODE_GENDER": "Gender",
    "AGE": "Age",
    "AGE_GROUP": "Age Group",
    "NAME_FAMILY_STATUS": "Family Status",
    "NAME_EDUCATION_TYPE": "Education",
    "CNT_CHILDREN": "Children",
    "CNT_FAM_MEMBERS": "Family Size",
    "TARGET": "Repayment Status",
}

PREVIEW_NUMBER_COLUMNS = {"AGE", "CNT_CHILDREN", "CNT_FAM_MEMBERS"}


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


def format_preview_cell(column, value):
    """Return the <td> HTML for one cell of the data preview table."""

    if pd.isna(value):
        return '<td class="muted">&mdash;</td>'

    if column == "TARGET":
        if int(value) == 1:
            return '<td><span class="badge badge-risk">Difficulties</span></td>'
        return '<td><span class="badge badge-ok">No Difficulties</span></td>'

    if column in PREVIEW_NUMBER_COLUMNS:
        return f'<td class="num">{value:,.0f}</td>'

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

    # Age in years and age group, calculated from DAYS_BIRTH
    if "DAYS_BIRTH" in data.columns:

        data["AGE"] = data["DAYS_BIRTH"].abs() / 365.25

        data["AGE_GROUP"] = pd.cut(
            data["AGE"],
            bins=AGE_BINS,
            labels=AGE_LABELS,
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
👥 Customer Demographics
</div>
<div class="main-description">
Understand customer profiles, family structure and how
demographics relate to repayment risk.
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
gender_options = sorted(df_full["CODE_GENDER"].dropna().unique().tolist())

family_options = sorted(
    df_full["NAME_FAMILY_STATUS"].dropna().unique().tolist()
)

education_options = sorted(
    df_full["NAME_EDUCATION_TYPE"].dropna().unique().tolist()
)


def commit_filters():
    """Save the current widget values as the APPLIED filters.
    Only these saved values are used to filter the data."""
    st.session_state["demo_applied_filters"] = {
        "gender": st.session_state["demo_gender"],
        "age_group": st.session_state["demo_age_group"],
        "family": st.session_state["demo_family"],
        "education": st.session_state["demo_education"],
        "target": st.session_state["demo_target"],
    }


def apply_filters():
    """Runs when 'Apply Filters' is clicked."""
    commit_filters()


def reset_filters():
    """Runs when 'Reset' is clicked (and on the first page load)."""
    st.session_state["demo_gender"] = ALL
    st.session_state["demo_age_group"] = ALL
    st.session_state["demo_family"] = ALL
    st.session_state["demo_education"] = ALL
    st.session_state["demo_target"] = TARGET_FILTER_OPTIONS[0]
    commit_filters()


# Initialise filter state on the first run
if "demo_applied_filters" not in st.session_state:
    reset_filters()


st.markdown(
    '<div class="section-heading">Filters</div>',
    unsafe_allow_html=True
)

with st.container(key="chart_card_filters"):

    # Widgets inside a form do not trigger a rerun when changed.
    # Nothing is filtered until the Apply Filters button is clicked.
    with st.form("demo_filters_form", border=False):

        filter_cols = st.columns(5)

        with filter_cols[0]:
            st.selectbox(
                "Gender",
                options=[ALL] + gender_options,
                format_func=lambda code: GENDER_LABELS.get(code, code),
                key="demo_gender"
            )

        with filter_cols[1]:
            st.selectbox(
                "Age Group",
                options=[ALL] + AGE_LABELS,
                key="demo_age_group"
            )

        with filter_cols[2]:
            st.selectbox(
                "Family Status",
                options=[ALL] + family_options,
                key="demo_family"
            )

        with filter_cols[3]:
            st.selectbox(
                "Education",
                options=[ALL] + education_options,
                key="demo_education"
            )

        with filter_cols[4]:
            st.selectbox(
                "Target",
                options=TARGET_FILTER_OPTIONS,
                key="demo_target"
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

applied = st.session_state["demo_applied_filters"]

mask = pd.Series(True, index=df_full.index)

if applied["gender"] != ALL:
    mask &= df_full["CODE_GENDER"] == applied["gender"]

if applied["age_group"] != ALL:
    mask &= df_full["AGE_GROUP"] == applied["age_group"]

if applied["family"] != ALL:
    mask &= df_full["NAME_FAMILY_STATUS"] == applied["family"]

if applied["education"] != ALL:
    mask &= df_full["NAME_EDUCATION_TYPE"] == applied["education"]

if applied["target"] == TARGET_FILTER_OPTIONS[1]:
    mask &= df_full["TARGET"] == 0
elif applied["target"] == TARGET_FILTER_OPTIONS[2]:
    mask &= df_full["TARGET"] == 1

# From here on, "df" is the filtered dataset used by every section
df = df_full[mask]

st.caption(
    f"Showing {len(df):,} of {len(df_full):,} customers "
    f"({len(df) / len(df_full) * 100:.1f}%)"
)

if df.empty:

    st.warning(
        "No customers match the applied filters. "
        "Try different filters or click **Reset**."
    )

    st.stop()


st.markdown("<br>", unsafe_allow_html=True)


# =====================================================
# 9. KPI CALCULATIONS
# =====================================================

total_customers = len(df)

male_customers = int((df["CODE_GENDER"] == "M").sum())
female_customers = int((df["CODE_GENDER"] == "F").sum())

average_age = df["AGE"].mean()

married_pct = (
    df["NAME_FAMILY_STATUS"].isin(MARRIED_STATUSES).mean() * 100
)

average_family_size = df["CNT_FAM_MEMBERS"].mean()

with_children_pct = (df["CNT_CHILDREN"] > 0).mean() * 100


def share_of_customers(count):
    return f"{count / total_customers * 100:.1f}% of customers"


# =====================================================
# 10. KEY PERFORMANCE INDICATORS
# =====================================================

st.markdown(
    '<div class="section-heading">Customer Snapshot</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'Key facts about the selected customers.'
    '</div>',
    unsafe_allow_html=True
)


kpis = [

    (
        "MALE CUSTOMERS",
        f"{male_customers:,}",
        share_of_customers(male_customers)
    ),

    (
        "FEMALE CUSTOMERS",
        f"{female_customers:,}",
        share_of_customers(female_customers)
    ),

    (
        "AVERAGE AGE",
        f"{average_age:.1f} yrs",
        "Mean customer age"
    ),

    (
        "MARRIED CUSTOMERS",
        f"{married_pct:.1f}%",
        "Family status: Married"
    ),

    (
        "AVG FAMILY SIZE",
        f"{average_family_size:.2f}",
        "Members per household"
    ),

    (
        "WITH CHILDREN",
        f"{with_children_pct:.1f}%",
        "Customers with 1+ children"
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
# 11. CUSTOMER PROFILE (3 COLUMNS)
# =====================================================

st.markdown(
    '<div class="section-heading">Customer Profile</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'How customers are spread by age, gender and family status.'
    '</div>',
    unsafe_allow_html=True
)


profile_col1, profile_col2, profile_col3 = st.columns(3)


# -----------------------------------------------------
# 11.1 AGE DISTRIBUTION (HISTOGRAM)
# -----------------------------------------------------

with profile_col1:
    with st.container(key="chart_card_age"):

        fig_age = px.histogram(
            df,
            x="AGE",
            nbins=25,
            title="Age Distribution",
            labels={"AGE": "Age (years)"},
            color_discrete_sequence=["#635BFF"]
        )

        fig_age.update_traces(
            marker_line_width=0,
            hovertemplate="Age: %{x}<br>Customers: %{y:,}<extra></extra>"
        )

        style_chart(
            fig_age,
            xaxis_title="Age (years)",
            yaxis_title="Customers",
            bargap=0.05
        )

        st.plotly_chart(
            fig_age,
            use_container_width=True,
            key="demo_age_chart"
        )


# -----------------------------------------------------
# 11.2 GENDER DISTRIBUTION (PIE CHART)
# -----------------------------------------------------

with profile_col2:
    with st.container(key="chart_card_gender"):

        gender_counts = (
            df["CODE_GENDER"]
            .map(GENDER_LABELS)
            .fillna("Unknown")
            .value_counts()
            .reset_index()
        )

        gender_counts.columns = ["Gender", "Customers"]

        fig_gender = px.pie(
            gender_counts,
            names="Gender",
            values="Customers",
            hole=0.65,
            title="Gender Distribution",
            color="Gender",
            color_discrete_map={
                "Male": "#635BFF",
                "Female": "#A855F7",
                "Unknown": "#3986F6"
            }
        )

        fig_gender.update_traces(
            textposition="inside",
            textinfo="percent",
            hovertemplate=(
                "<b>%{label}</b><br>"
                "Customers: %{value:,}<br>"
                "Percentage: %{percent}"
                "<extra></extra>"
            )
        )

        style_chart(fig_gender, legend_title_text="")

        st.plotly_chart(
            fig_gender,
            use_container_width=True,
            key="demo_gender_chart"
        )


# -----------------------------------------------------
# 11.3 FAMILY STATUS DISTRIBUTION (BAR CHART)
# -----------------------------------------------------

with profile_col3:
    with st.container(key="chart_card_family"):

        family_counts = (
            df["NAME_FAMILY_STATUS"]
            .fillna("Unknown")
            .value_counts()
            .reset_index()
        )

        family_counts.columns = ["Family Status", "Customers"]

        fig_family = px.bar(
            family_counts,
            x="Family Status",
            y="Customers",
            title="Family Status Distribution",
            color="Family Status",
            color_discrete_sequence=[
                "#635BFF",
                "#A855F7",
                "#3986F6",
                "#F05B78",
                "#8B84FF",
                "#5C6180"
            ],
            text_auto=".2s"
        )

        style_chart(
            fig_family,
            showlegend=False,
            xaxis_title="",
            yaxis_title="Customers",
            xaxis_tickangle=-30
        )

        st.plotly_chart(
            fig_family,
            use_container_width=True,
            key="demo_family_chart"
        )


# =====================================================
# 12. DEFAULT RISK BY DEMOGRAPHICS (2 COLUMNS)
# =====================================================

st.markdown(
    '<div class="section-heading">Default Risk by Demographics</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-description">'
    'Share of customers with payment difficulties in each group.'
    '</div>',
    unsafe_allow_html=True
)


risk_col1, risk_col2 = st.columns(2)


# -----------------------------------------------------
# 12.1 DEFAULT RATE BY EDUCATION (HORIZONTAL BAR)
# -----------------------------------------------------

with risk_col1:
    with st.container(key="chart_card_education"):

        education_default = (
            df.groupby("NAME_EDUCATION_TYPE")["TARGET"]
            .mean()
            .mul(100)
            .reset_index()
            .sort_values("TARGET", ascending=True)
        )

        education_default.columns = ["Education", "Default Rate"]

        fig_education = px.bar(
            education_default,
            x="Default Rate",
            y="Education",
            orientation="h",
            title="Default Rate by Education",
            color="Default Rate",
            color_continuous_scale=["#635BFF", "#F05B78"],
            text_auto=".2f"
        )

        fig_education.update_traces(
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Default rate: %{x:.2f}%"
                "<extra></extra>"
            )
        )

        style_chart(
            fig_education,
            coloraxis_showscale=False,
            xaxis_title="Default Rate (%)",
            yaxis_title="",
            yaxis_automargin=True
        )

        st.plotly_chart(
            fig_education,
            use_container_width=True,
            key="demo_education_chart"
        )


# -----------------------------------------------------
# 12.2 DEFAULT RATE BY AGE GROUP (LOG SCALE)
# -----------------------------------------------------

with risk_col2:
    with st.container(key="chart_card_age_default"):

        age_default = (
            df.groupby("AGE_GROUP", observed=True)["TARGET"]
            .mean()
            .mul(100)
            .reset_index()
        )

        age_default.columns = ["Age Group", "Default Rate"]

        age_default["Age Group"] = age_default["Age Group"].astype(str)

        # A log scale cannot show zero, so those groups are left out
        age_default_plot = age_default[age_default["Default Rate"] > 0]

        if age_default_plot.empty:

            st.info(
                "The default rate is 0% for the selected filters, "
                "so it cannot be shown on a log scale."
            )

        else:

            fig_age_default = px.line(
                age_default_plot,
                x="Age Group",
                y="Default Rate",
                markers=True,
                log_y=True,
                title="Default Rate by Age Group (log scale)",
                text="Default Rate",
                category_orders={"Age Group": AGE_LABELS}
            )

            fig_age_default.update_traces(
                line=dict(color="#635BFF", width=3),
                marker=dict(
                    size=10,
                    color="#F05B78",
                    line=dict(color="#15182A", width=2)
                ),
                texttemplate="%{y:.2f}%",
                textposition="top center",
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Default rate: %{y:.2f}%"
                    "<extra></extra>"
                )
            )

            style_chart(
                fig_age_default,
                xaxis_title="Age Group",
                yaxis_title="Default Rate (%, log scale)",
                yaxis_ticksuffix="%"
            )

            st.plotly_chart(
                fig_age_default,
                use_container_width=True,
                key="demo_age_default_chart"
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
    "CODE_GENDER",
    "AGE",
    "AGE_GROUP",
    "NAME_FAMILY_STATUS",
    "NAME_EDUCATION_TYPE",
    "CNT_CHILDREN",
    "CNT_FAM_MEMBERS",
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
    f"{len(df):,} filtered customers."
)

st.caption(
    "Source: Home Credit Default Risk — application_train.csv"
)