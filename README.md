# Home Credit Analytics

![Python](https://img.shields.io/badge/Python-3.13-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red?logo=streamlit&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Analysis-150458?logo=pandas&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-Visualization-3F4F75?logo=plotly&logoColor=white)

A Streamlit-based credit risk analytics workspace for exploring the Kaggle **Home Credit Default Risk** datasets. The application combines an executive portfolio view with demographic, application, repayment-risk, and external credit bureau analysis in a dark, interactive dashboard.

## Features

- **Executive Overview** — portfolio KPIs, application distribution, target risk split, and record previews
- **Customer Demographics** — customer profile exploration across gender, age, family status, housing, and other demographic fields
- **Loan Application Analysis** — contract types, loan amounts, annuities, goods prices, and application characteristics
- **Default Risk Analysis** — payment-difficulty patterns and borrower risk segmentation
- **Credit Bureau Analysis** — application and bureau-data joins with active loans, overdue amounts, credit types, and bureau history
- **Interactive Filters** — module-specific filters for refining the underlying dataset
- **Responsive Visualizations** — Plotly charts presented in a consistent dark dashboard theme

## Dataset

The application uses the following files from the [Home Credit Default Risk](https://www.kaggle.com/c/home-credit-default-risk) competition:

| File | Used by | Description |
|---|---|---|
| `application_train.csv` | Main analytics views | Applicant-level application data and the `TARGET` default indicator |
| `bureau.csv` | Credit Bureau Analysis | External credit history for applicants |

Place both files in the `data/` directory before starting the app:

```text
data/
├── application_train.csv
└── bureau.csv
```

> The CSV files are excluded from Git through `.gitignore` because they are large and are distributed by Kaggle rather than stored in this repository.

## Project Structure

```text
Home-Credit-Analysis/
├── app.py                         # Streamlit entry point and sidebar navigation
├── data/                          # Local Kaggle CSV datasets
├── views/
│   ├── executive_overview.py
│   ├── customer_demographics.py
│   ├── loan_application_analysis.py
│   ├── default_risk_analysis.py
│   ├── credit_bureau_analysis.py
│   ├── income_employment.py       # Reserved for future implementation
│   ├── previous_loan_applications.py
│   ├── repayment_installments.py
│   ├── ml_default_prediction.py
│   └── reports_data_download.py
├── .stramlit/config.toml          # Streamlit theme configuration
└── .gitignore
```

## Installation

### 1. Clone the repository

```powershell
git clone https://github.com/Ankithmj07/Home-credit-risk-analysis.git
cd Home-credit-risk-analysis
```

### 2. Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install streamlit pandas plotly
```

### 4. Add the datasets

Download `application_train.csv` and `bureau.csv` from Kaggle and copy them into `data/`.

## Run the Dashboard

```powershell
streamlit run app.py
```

Streamlit normally opens the dashboard at `http://localhost:8501`.

## Analytics Modules

- **Executive Overview:** application volume, repayment status, credit and income metrics, and portfolio distributions
- **Customer Demographics:** demographic segmentation and applicant profile comparisons
- **Loan Application Analysis:** loan size and contract composition
- **Default Risk Analysis:** difficulty-rate analysis and risk indicators
- **Credit Bureau:** external credit status, debt, overdue activity, and credit-type patterns

## Technology Stack

- **Streamlit** — application framework and navigation
- **Pandas** — CSV loading, filtering, aggregation, and analysis
- **Plotly Express** — interactive charts and visualizations
- **HTML/CSS** — custom dashboard styling and themed report components

## Notes

- The application is a local analytical dashboard; no database or API credentials are required.
- Some navigation entries are reserved for future modules and may not contain an implementation yet.
- Restarting the app after changing or replacing CSV files may require clearing Streamlit's data cache.

## License

This project is available for educational and portfolio use. The underlying Home Credit datasets remain subject to the Kaggle competition's terms and license.
