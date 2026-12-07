# Inventory Reorder Advisor (AI-13)

A Streamlit application that analyses inventory CSV data with pandas, identifies products at risk of stockout, and uses the Groq API to draft one purchase-request email per supplier.

## Assignment coverage

- CSV upload and preview with validation for the seven required columns.
- Pandas calculations for days of stock left, reorder quantity, reorder cost, and reorder flags.
- Supplier-wise email drafts returned as JSON (`supplier`, `subject`, `body`).
- Priority summary, urgency highlighting, and CSV downloads.
- API failures and invalid AI output are shown in the UI.
- Zero average sales are treated as infinite days of cover and are not automatically flagged.
- Negative stock is rejected as a data error.

## Dataset

`data/inventory.csv` contains 80 synthetic rows (more than the assignment minimum of 70). It is generated for demonstration and contains no real customer or supplier personal data.

Required columns:
`sku`, `product_name`, `supplier`, `stock_on_hand`, `avg_daily_sales`, `lead_time_days`, `unit_cost`.

## Reorder calculation policy

- Days of stock left = `stock_on_hand / avg_daily_sales`.
- If average daily sales is zero, days of stock left is infinite.
- An item is flagged when days of stock left is less than supplier lead time.
- Reorder quantity = `max(0, avg_daily_sales * (lead_time_days + safety_days) - stock_on_hand)`, rounded to a whole unit.
- Safety buffer defaults to 7 days and can be changed in the sidebar.
- Reorder cost = reorder quantity × unit cost.

All calculations are performed in Python/pandas. The LLM is not asked to calculate or supply quantities or prices.

## AI workflow and prompt

1. The app groups flagged products by supplier using pandas.
2. Only supplier name, SKU, and product name are sent to Groq for wording.
3. The prompt in `prompts/supplier_email_prompt.txt` requests JSON containing only `subject`, `opening`, and `closing`.
4. Python inserts the exact pandas-calculated quantities, line costs, and supplier total into the final email.
5. The app displays the result as JSON with `supplier`, `subject`, and `body`.

Model default: `llama-3.3-70b-versatile`. You can change it in the sidebar or set `GROQ_MODEL`.

## Run locally

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create your local environment file
copy .env.example .env
# macOS/Linux: cp .env.example .env

# 4. Add your real Groq API key to .env
# GROQ_API_KEY=...

# 5. Start the app
streamlit run app.py
```

The app can analyse CSVs and download results without an API key. A key is required only for AI email drafting.

## Deploy on Streamlit Community Cloud

1. Push this repository to GitHub.
2. In Streamlit Community Cloud, create an app from the repository and select `app.py`.
3. Open the app's **Settings → Secrets** and add:

```toml
GROQ_API_KEY = "your_real_key"
GROQ_MODEL = "llama-3.3-70b-versatile"
```

4. Deploy and test using `data/inventory.csv`.

Never commit `.env` or Streamlit secrets.

## Testing

See [`test-log.md`](test-log.md) for the 10 test cases and expected outcomes. Re-run them with your final environment and update the results honestly.

## Responsible AI

- Generated emails are drafts only; the app does not send them.
- A manager must review supplier, SKU, quantities, costs, and wording before sending.
- The prompt explicitly prohibits the model from generating quantities or prices.
- Only the minimum product identity fields needed for email wording are sent to Groq.
- Use synthetic or appropriately anonymised inventory data; do not upload confidential or personal data.

## Repository structure

```text
inventory_reorder_advisor/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── test-log.md
├── data/
│   └── inventory.csv
└── prompts/
    └── supplier_email_prompt.txt
```

## Live app

Add your deployed Streamlit Community Cloud URL here after deployment:
`Not deployed yet`.
