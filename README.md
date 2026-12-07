# Inventory Reorder Advisor (AI-13)

A Streamlit application that analyses inventory CSV data with pandas, identifies products at risk of stockout, and uses the Groq API to draft one purchase-request email per supplier.

1. Project requirements checklist
A. Project goal
Build an Inventory Reorder Advisor that:
- Identifies products that need replenishment.
- Calculates reorder quantities and costs accurately.
- Groups products by supplier.
- Uses AI to draft purchase request emails.
- Helps store managers prioritize urgent inventory requirements.
B. Users
User	Responsibility
Store manager	Uploads inventory and reviews reorder requirements
Inventory analyst	Checks stock levels and reorder quantities
Supplier	Receives the purchase request after manager approval

The supplier is an intended recipient, not a direct application user.
C. Inputs
1. Inventory CSV file

Minimum requirement: 70 rows.
Column	Meaning
sku	Product code
product_name	Product name
supplier	Supplier name
stock_on_hand	Current stock
avg_daily_sales	Average daily sales
lead_time_days	Supplier delivery time
unit_cost	Cost per unit in INR


2. API credentials
- Groq API key
- LLM model name

D. Outputs
- Inventory preview.
- Days of stock remaining.
- Reorder quantity.
- Reorder cost.
- Urgency classification.
- Supplier-wise purchase request emails.
- AI-generated priority summary.
- Downloadable reorder CSV.

E. Mandatory rules
Assignment compliance
[ ] CSV must be uploaded using Streamlit file uploader.
[ ] Validate required columns and reject empty or invalid files.
[ ] Use Pandas for calculations, filtering, counts, totals and averages.
[ ] Flag products when days of stock remaining is less than supplier lead time.
[ ] Group flagged products by supplier.
[ ] Use Groq API for email wording and priority explanations.
[ ] Return emails in JSON with supplier, subject and body.
[ ] Python-calculated quantities and costs must be inserted into emails exactly.
[ ] Never send the entire CSV to the LLM.
[ ] Handle API errors, empty responses and invalid AI output.
[ ] Never hardcode or commit API keys.
[ ] Test at least 10 inputs and document results in test-log.md.
[ ] Make one prompt improvement and retest.
[ ] Emails must be reviewed by a human before sending.
[ ] Do not upload real personal or confidential data.



https://github.com/user-attachments/assets/4cf5eebe-ae09-4931-ae27-72f3871808bb

2. Unclear requirements and decisions
I will distinguish what your assignment specifies from choices that still need confirmation.
Decision	What is known	Status
Dataset source	Synthetic or public	Needs confirmation
Dataset size	At least 70; your app loads 80	Confirmed size
Dataset columns	Seven specified columns	Confirmed
LLM provider	Groq	Confirmed
Exact model	Not established by the brief	Check configuration
Task split	Python calculations, AI wording	Confirmed
Grouping method	Supplier-wise grouping	Confirmed
Result format	Reorder table and supplier emails	Confirmed
Frontend	Streamlit	Confirmed
Deployment	Streamlit Community Cloud	Required
Privacy	No real personal/confidential data	Confirmed
Testing	At least 10 recorded tests	Required

Important: The assignment does not require machine-learning clustering. It requires supplier-wise grouping. We should not introduce K-means or embeddings unnecessarily.
Questions that must not be guessed
There are four important details the assignment does not fully define:
1. Reorder quantity formula: Should the system order enough stock to cover lead-time demand, or use another formula? The brief requires a calculation but does not prescribe the formula.
2. Zero sales: What should happen when avg_daily_sales = 0? This must be handled explicitly.
3. Negative stock: Should negative stock be rejected as invalid data or flagged as a data-quality error?
4. Critical urgency: The brief requires priority explanations, but does not define the exact threshold separating critical from ordinary reorder items.

3. System design
A. Overall architecture and data flow

Think of your application as six stages:
<img width="558" height="488" alt="design" src="https://github.com/user-attachments/assets/5252a558-4d1a-4574-af02-4c5c2db505c9" />

Step-by-step explanation

Step	What happens

1	Manager uploads inventory.csv.
2	Streamlit reads the file and displays a preview.
3	Pandas validates columns and data types.
4	Pandas calculates stock coverage, reorder quantities and costs.
5	Products needing reorder are filtered and grouped by supplier.
6	Relevant supplier information is sent to Groq.
7	Groq drafts email wording and returns structured JSON.
8	Python validates the response and combines it with exact calculated figures.
9	Streamlit displays results and provides CSV download.

B. Components and responsibilities
Component	Responsibility
app.py	Main application and workflow
CSV uploader	Accepts inventory file
Data validator	Checks columns, missing values and invalid data
Pandas engine	Calculates inventory metrics
Reorder filter	Identifies products requiring replenishment
Supplier grouping	Groups products by supplier
Groq client	Requests AI-generated text
Prompt template	Controls the LLM's instructions
JSON validator	Checks AI response structure
Results dashboard	Displays tables and emails
CSV exporter	Downloads reorder results

C. Tools and libraries
Tool	Why it is used
Python	Main programming language
Streamlit	Builds the interactive web interface
Pandas	Data cleaning, calculations, grouping and filtering
Groq SDK	Connects Python to the Groq API
python-dotenv	Loads local environment variables
JSON	Structures the AI email response
Git and GitHub	Version control and source-code submission
Streamlit Community Cloud	Hosts the application

No database is mandatory in your assignment. The uploaded CSV and in-memory Pandas DataFrames are sufficient for the specified workflow.
D. Where AI is used and where it must NOT be used
This is the most important part of your architecture.
AI – Groq
Allowed

- Draft supplier email subject.
- Write professional email body.
- Explain why particular products are urgent.
- Generate a priority summary.


Python / Pandas
Mandatory

- Calculate days of stock remaining.
- Calculate reorder quantities.
- Calculate reorder costs.
- Count products needing reorder.
- Calculate totals and averages.
- Filter products.
- Group products by supplier.


Golden rule: The LLM must never independently calculate or modify reorder quantities, prices, totals or averages.


Example

Suppose Python calculates:
Field	Value
Product	Wireless Mouse
Reorder quantity	100
Unit cost	₹250
Reorder cost	₹25,000

The AI can write:

"Dear Supplier, we request 100 units of Wireless Mouse at a calculated purchase value of ₹25,000."

The numbers must be inserted from Python. They must not be generated by the AI.
E. Data structures
Your application can use Pandas DataFrames for the inventory and reorder results.

1. Inventory DataFrame
Column	Data type
sku	String
product_name	String
supplier	String
stock_on_hand	Numeric
avg_daily_sales	Numeric
lead_time_days	Numeric
unit_cost	Numeric

2. Calculated reorder DataFrame

The original seven columns plus calculated fields:
Additional column	Stored information
days_of_stock_left	Calculated stock coverage
reorder_quantity	Python-calculated quantity
reorder_cost	Quantity × unit cost
urgency	Priority classification

The exact reorder formula and urgency thresholds still need to be confirmed.

3. Supplier email JSON

The assignment specifies this response structure:
{
  "supplier": "ABC Suppliers",
  "subject": "Purchase Request",
  "body": "Dear Supplier, ..."
}


There should be one email per supplier with flagged products.
F. Error handling
A reliable system must not crash when unexpected data or API responses arrive.
Situation	Expected application behaviour
Wrong CSV file	Display a clear validation error
Missing column	Identify the missing column
Empty CSV	Display an empty-file message
Non-numeric stock	Reject or flag invalid values
Zero average sales	Apply a documented special-case rule
Negative stock	Flag as a data-quality error
Missing Groq API key	Show configuration instructions
Groq API failure	Display an error and avoid claiming an email was generated
Empty AI response	Show a generation failure
Invalid JSON	Reject the response and show an error
Missing supplier	Do not silently assign the item to another supplier

Most importantly, an API failure must not affect the correctness of Python's calculations.
G. Security
1. API key protection

Your project must use:
- Local .env for development.
- Streamlit Secrets for deployment.
- .env.example for documenting the required variable.
- .gitignore to exclude .env.
Example:
import streamlit as stimport osapi_key = st.secrets.get("GROQ_API_KEY")if not api_key:    api_key = os.getenv("GROQ_API_KEY")



Never place an actual API key in app.py or GitHub.

2. Personal data protection
- Use synthetic or public inventory data.
- Do not upload confidential supplier or business information.
- Send only necessary inventory fields to Groq.
- Do not send the complete CSV.
- Avoid sending unnecessary identifiers or personal details.
3. Human approval

AI emails are drafts. A store manager must review them before sending.

4. Architecture diagram
Here is the technical architecture you can use in your project documentation or explain during a viva.

<img width="1214" height="1600" alt="1000146719 (1)" src="https://github.com/user-attachments/assets/d14b71e8-9bc9-4326-acf1-5eb61f2df6a2" />
[fwd.zip](https://github.com/user-attachments/files/35971352/fwd.zip)
<img width="1196" height="3192" alt="mermaid-diagram" src="https://github.com/user-attachments/assets/dc3c3244-e200-4c70-90f6-1fa1162de589" />
5. Trade-offs of your customized choices
Since some of your choices are blank, I recommend the following defaults. These preserve your assignment's requirements and your existing implementation.
Choice 1: Dataset source










Direct CSV upload
Recommended
Manager uploads the inventory file directly.












Kaggle dataset

Public data, but may need cleaning and column mapping.












Synthetic generated dataset

Easy to control edge cases and demonstrate functionality.



Recommendation: Keep direct CSV upload as the input method and use your existing 80-row sample dataset. Confirm whether its original data source is synthetic or public.
Choice 2: Dataset size and columns
- Recommended: 80+ rows.
- Seven mandatory columns from the assignment.
- Add calculated columns only after validation.
Trade-off: Larger datasets demonstrate scalability better, but 80 rows are sufficient for the assignment's minimum requirement.
Choice 3: LLM provider and model
Option	Advantage	Trade-off
Groq	Already integrated	Model availability and API limits
Other providers	Alternative model choices	Requires changing integration

Recommended
 Keep Groq. Keep the exact model already configured in your working application rather than changing providers or introducing another model.

The model identifier needs to be checked in your app.py.
Choice 4: Task split
Recommended
 Python + AI hybrid approach.
Task	Owner
Data validation	Python
Reorder calculation	Pandas
Supplier grouping	Pandas
Email wording	Groq
Priority explanation	Groq
Numeric verification	Python

Trade-off: AI-only processing is easier to describe but cannot guarantee exact calculations. Hybrid processing is more reliable and follows the assignment.
Choice 5: Clustering method
Method	Advantage	Disadvantage
Pandas groupby()	Simple, accurate supplier grouping	Requires a supplier column
Embeddings + clustering	Useful for grouping unstructured text	More complexity and unnecessary here
LLM grouping	Flexible text interpretation	Risk of incorrect supplier assignment

Recommended
 Pandas groupby("supplier").

There is no requirement for machine-learning clustering in this project.
Choice 6: Result split format
Recommended output:
1. One master reorder table containing all flagged products.
2. One email JSON object per supplier.
3. One downloadable reorder CSV.
Trade-off: A separate table for every supplier is possible, but a master table plus supplier-specific emails is simpler and matches the assignment.
Choice 7: Frontend and tools
Recommended
 Keep your existing stack.
- Streamlit
- Python
- Pandas
- Groq SDK
- python-dotenv
No React, Node.js, database or additional framework is required.
Choice 8: Privacy step
Recommendation: Send only the necessary inventory columns and flagged rows to Groq.

A username-removal regex is not necessary unless usernames or other personal identifiers actually appear in the dataset. The assignment requires avoiding real personal or confidential data.
Choice 9: Deployment
Recommended
 Streamlit Community Cloud.
- Connect your GitHub repository.
- Configure GROQ_API_KEY under application Secrets.
- Deploy the app.
- Test it using the sample CSV.
Never upload .env or the actual API key.
Choice 10: Constraints and additional considerations
Area	Recommendation
Budget	Use available free tiers
Testing	At least 10 documented test inputs
Logging	Record errors without exposing API keys
Scaling	Keep calculations separate from AI calls
Reliability	Validate AI JSON
Human oversight	Review email drafts before sending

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

https://inventory-reorder-advisor-ry3yuzmwnoe2d2rgw74pc3.streamlit.app/
