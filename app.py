import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

# -----------------------------
# Configuration
# -----------------------------
st.set_page_config(
    page_title="Inventory Reorder Advisor",
    page_icon="📦",
    layout="wide",
)

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")

REQUIRED_COLUMNS = [
    "sku",
    "product_name",
    "supplier",
    "stock_on_hand",
    "avg_daily_sales",
    "lead_time_days",
    "unit_cost",
]

st.title("📦 Inventory Reorder Advisor")
st.caption(
    "Upload inventory data, identify products at risk of stockout, "
    "and draft supplier-wise purchase request emails."
)

# -----------------------------
# Helpers
# -----------------------------
def get_api_key() -> str | None:
    """Read the Groq key from Streamlit secrets first, then environment."""
    try:
        key = st.secrets.get("GROQ_API_KEY", "")
    except Exception:
        key = ""
    return key or os.getenv("GROQ_API_KEY")


def validate_and_prepare(uploaded_file) -> tuple[pd.DataFrame | None, list[str]]:
    """Read, validate and calculate reorder metrics using pandas only."""
    errors = []
    try:
        df = pd.read_csv(uploaded_file)
    except Exception as exc:
        return None, [f"Could not read the CSV file: {exc}"]

    if df.empty:
        return None, ["The uploaded CSV has no data rows."]

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        return None, [f"Missing required columns: {', '.join(missing)}"]

    df = df[REQUIRED_COLUMNS].copy()

    text_columns = ["sku", "product_name", "supplier"]
    for col in text_columns:
        df[col] = df[col].astype("string").str.strip()
        if df[col].isna().any() or (df[col] == "").any():
            errors.append(f"Column '{col}' contains blank values.")

    numeric_columns = [
        "stock_on_hand", "avg_daily_sales", "lead_time_days", "unit_cost"
    ]
    for col in numeric_columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        if df[col].isna().any():
            errors.append(f"Column '{col}' contains missing or non-numeric values.")

    if errors:
        return None, errors

    if (df["stock_on_hand"] < 0).any():
        bad_skus = df.loc[df["stock_on_hand"] < 0, "sku"].astype(str).tolist()
        errors.append(
            "Negative stock is a data error. Correct SKU(s): " + ", ".join(bad_skus)
        )
    if (df["avg_daily_sales"] < 0).any():
        errors.append("Average daily sales cannot be negative.")
    if (df["lead_time_days"] < 0).any():
        errors.append("Lead time cannot be negative.")
    if (df["unit_cost"] < 0).any():
        errors.append("Unit cost cannot be negative.")
    if errors:
        return None, errors

    # Avoid division by zero. Zero-sales products have infinite days of cover
    # and are not automatically flagged for reorder.
    df["days_of_stock_left"] = float("inf")
    positive_sales = df["avg_daily_sales"] > 0
    df.loc[positive_sales, "days_of_stock_left"] = (
        df.loc[positive_sales, "stock_on_hand"]
        / df.loc[positive_sales, "avg_daily_sales"]
    )

    # Reorder to cover supplier lead time plus a 7-day safety buffer.
    # This policy is explicit and can be changed by the user in the sidebar.
    safety_days = int(st.session_state.get("safety_days", 7))
    target_stock = df["avg_daily_sales"] * (
        df["lead_time_days"] + safety_days
    )
    df["reorder_quantity"] = (
        target_stock - df["stock_on_hand"]
    ).clip(lower=0).apply(lambda x: int(round(x)))

    df["reorder_cost"] = df["reorder_quantity"] * df["unit_cost"]
    df["needs_reorder"] = (
        (df["days_of_stock_left"] < df["lead_time_days"])
        & (df["avg_daily_sales"] > 0)
    )

    def urgency(row):
        if not row["needs_reorder"]:
            return "OK"
        if row["days_of_stock_left"] <= 0.5 * row["lead_time_days"]:
            return "Critical"
        return "High"

    df["urgency"] = df.apply(urgency, axis=1)
    return df, []


def build_priority_summary(flagged: pd.DataFrame) -> str:
    """Create factual priority summary from pandas-calculated values."""
    if flagged.empty:
        return "No products currently meet the reorder rule."

    critical = flagged[flagged["urgency"] == "Critical"]
    lines = [
        f"{len(flagged)} product(s) need reorder.",
        f"{len(critical)} are Critical and "
        f"{len(flagged) - len(critical)} are High priority.",
    ]
    most_urgent = flagged.sort_values(
        ["days_of_stock_left", "lead_time_days"], ascending=[True, False]
    ).head(5)

    lines.append("Most urgent items:")
    for _, row in most_urgent.iterrows():
        days = (
            "No forecasted depletion"
            if pd.isna(row["days_of_stock_left"]) or row["days_of_stock_left"] == float("inf")
            else f'{row["days_of_stock_left"]:.1f} days of stock'
        )
        lines.append(
            f'- {row["sku"]} | {row["product_name"]}: {days}; '
            f'lead time {row["lead_time_days"]:g} days; '
            f'reorder {int(row["reorder_quantity"])} units.'
        )
    return "\n".join(lines)


def draft_supplier_email(client: Groq, model: str, supplier: str,
                         items: list[dict]) -> dict:
    """
    Ask Groq for wording only. Exact item quantities and INR costs are
    inserted from Python after the response, never generated by the model.
    """
    prompt_path = ROOT / "prompts" / "supplier_email_prompt.txt"
    system_prompt = prompt_path.read_text(encoding="utf-8")

    # Only the columns required to draft the email are sent.
    compact_items = [
        {
            "sku": item["sku"],
            "product_name": item["product_name"],
        }
        for item in items
    ]
    user_prompt = (
        f"Supplier: {supplier}\n"
        f"Products to mention (names and SKUs only): "
        f"{json.dumps(compact_items, ensure_ascii=False)}\n"
        "Return JSON with exactly these keys: subject, opening, closing. "
        "Do not include quantities, prices, totals, or invented dates."
    )

    completion = client.chat.completions.create(
        model=model,
        temperature=0.2,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    raw = completion.choices[0].message.content
    data = json.loads(raw)

    if not isinstance(data, dict):
        raise ValueError("AI response was not a JSON object.")
    for key in ("subject", "opening", "closing"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"AI response is missing valid '{key}' text.")

    # Critical rule: all quantities and costs are composed from pandas values.
    lines = []
    for item in items:
        lines.append(
            f'- {item["product_name"]} (SKU: {item["sku"]}): '
            f'{int(item["reorder_quantity"])} units '
            f'(estimated line cost: ₹{float(item["reorder_cost"]):,.2f}).'
        )
    total_cost = sum(float(item["reorder_cost"]) for item in items)

    body = (
        f'{data["opening"].strip()}\n\n'
        "Please arrange the following replenishment:\n"
        + "\n".join(lines)
        + f"\n\nEstimated purchase total: ₹{total_cost:,.2f}\n\n"
        + data["closing"].strip()
        + "\n\nThis is an automatically drafted request and should be reviewed "
          "by the store manager before sending."
    )

    return {
        "supplier": supplier,
        "subject": data["subject"].strip(),
        "body": body,
        "total_cost": total_cost,
        "items": items,
    }


def style_urgency(row):
    value = row.get("urgency", "")
    if value == "Critical":
        return ["background-color: #ffd6d6; color: #8b0000"] * len(row)
    if value == "High":
        return ["background-color: #fff0c2; color: #704d00"] * len(row)
    return [""] * len(row)


# -----------------------------
# Sidebar controls
# -----------------------------
with st.sidebar:
    st.header("Settings")
    st.number_input(
        "Safety stock buffer (days)",
        min_value=0,
        max_value=60,
        value=7,
        step=1,
        key="safety_days",
        help="Reorder quantity covers lead time plus this many extra days.",
    )
    model_name = st.text_input(
        "Groq model",
        value=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        help="Uses the model name configured in your Groq account.",
    )
    st.caption("The API key is read from .env locally or Streamlit app Secrets.")

# -----------------------------
# CSV upload and preview
# -----------------------------
default_path = ROOT / "data" / "inventory.csv"
uploaded_file = st.file_uploader("Upload inventory.csv", type=["csv"])

if uploaded_file is None:
    if default_path.exists():
        st.info("No file uploaded. The included sample inventory.csv is loaded.")
        source = default_path
    else:
        st.warning("Upload a CSV file to begin.")
        st.stop()
else:
    source = uploaded_file

df, validation_errors = validate_and_prepare(source)
if validation_errors:
    for message in validation_errors:
        st.error(message)
    st.stop()

st.subheader("Inventory preview")
st.dataframe(df.head(20), use_container_width=True, hide_index=True)
st.caption(f"Loaded {len(df)} inventory rows.")

flagged = df[df["needs_reorder"]].copy()
critical_count = int((flagged["urgency"] == "Critical").sum())
total_reorder_cost = float(flagged["reorder_cost"].sum())

m1, m2, m3, m4 = st.columns(4)
m1.metric("Products", f"{len(df):,}")
m2.metric("Need reorder", f"{len(flagged):,}")
m3.metric("Critical", f"{critical_count:,}")
m4.metric("Estimated reorder cost", f"₹{total_reorder_cost:,.2f}")

st.subheader("Priority summary")
st.write(build_priority_summary(flagged))

st.subheader("Reorder recommendations")
if flagged.empty:
    st.success("No items need reordering based on the configured rule.")
else:
    display_columns = [
        "sku", "product_name", "supplier", "stock_on_hand",
        "avg_daily_sales", "lead_time_days", "days_of_stock_left",
        "reorder_quantity", "unit_cost", "reorder_cost", "urgency",
    ]
    shown = flagged[display_columns].copy()
    shown["days_of_stock_left"] = shown["days_of_stock_left"].round(2)
    st.dataframe(
        shown.style.apply(style_urgency, axis=1),
        use_container_width=True,
        hide_index=True,
    )

csv_bytes = df.to_csv(index=False).encode("utf-8")
st.download_button(
    "⬇️ Download full inventory with calculations",
    data=csv_bytes,
    file_name="inventory_reorder_analysis.csv",
    mime="text/csv",
)

reorder_csv = flagged.to_csv(index=False).encode("utf-8")
st.download_button(
    "⬇️ Download reorder list only",
    data=reorder_csv,
    file_name="reorder_list.csv",
    mime="text/csv",
    disabled=flagged.empty,
)

# -----------------------------
# Groq AI: supplier-wise drafts
# -----------------------------
st.subheader("Supplier purchase request drafts")
if flagged.empty:
    st.info("Supplier emails will appear when at least one item needs reorder.")
else:
    api_key = get_api_key()
    if not api_key:
        st.warning(
            "Groq API key not found. Add GROQ_API_KEY to your local .env "
            "file or Streamlit Community Cloud app Secrets to generate emails. "
            "The pandas reorder analysis and CSV downloads work without it."
        )
    else:
        if st.button("✨ Generate supplier emails", type="primary"):
            client = Groq(api_key=api_key)
            grouped = flagged.groupby("supplier", sort=True)
            drafts = []
            failures = []

            with st.spinner("Generating supplier-wise email drafts..."):
                for supplier, group in grouped:
                    # Keep only necessary values, already calculated in pandas.
                    records = group[
                        ["sku", "product_name", "reorder_quantity", "reorder_cost"]
                    ].to_dict(orient="records")
                    try:
                        drafts.append(
                            draft_supplier_email(
                                client, model_name, str(supplier), records
                            )
                        )
                    except Exception as exc:
                        failures.append(f"{supplier}: {exc}")

            st.session_state["supplier_drafts"] = drafts
            st.session_state["supplier_failures"] = failures

        for error in st.session_state.get("supplier_failures", []):
            st.error(f"Could not draft email — {error}")

        for draft in st.session_state.get("supplier_drafts", []):
            with st.expander(
                f'✉️ {draft["supplier"]} — ₹{draft["total_cost"]:,.2f}',
                expanded=True,
            ):
                st.markdown(f'**Supplier:** {draft["supplier"]}')
                st.markdown(f'**Subject:** {draft["subject"]}')
                st.text_area(
                    "Email body",
                    value=draft["body"],
                    height=260,
                    key=f'email_{draft["supplier"]}',
                )
                email_json = {
                    "supplier": draft["supplier"],
                    "subject": draft["subject"],
                    "body": draft["body"],
                }
                st.download_button(
                    "Download this email as JSON",
                    data=json.dumps(email_json, indent=2, ensure_ascii=False),
                    file_name=f'{draft["supplier"].lower().replace(" ", "_")}_purchase_request.json',
                    mime="application/json",
                    key=f'json_{draft["supplier"]}',
                )

st.divider()
st.caption(
    "Responsible AI: drafts are not sent automatically. Verify stock, quantities, "
    "prices and supplier details before approving any purchase."
)
