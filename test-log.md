# Test Log — Inventory Reorder Advisor (AI-13)

## 1. Functional Testing Results

All 10 test cases were executed manually in the Streamlit application.

| No. | Test Scenario | Expected Result | Actual Result | Status |
|---|---|---|---|---|
| 1 | Valid sample CSV (80 rows) | CSV loads successfully | 80 inventory records loaded | PASS |
| 2 | CSV missing supplier column | Missing-column error displayed | Validation error displayed | PASS |
| 3 | Empty CSV | Empty-data error displayed | Validation error displayed | PASS |
| 4 | Non-numeric stock value | Numeric validation error displayed | Validation error displayed | PASS |
| 5 | Low-stock product | Product flagged for reorder | Product flagged correctly | PASS |
| 6 | Healthy-stock product | Product not flagged | Product not flagged | PASS |
| 7 | Zero average daily sales | Infinite days of stock; no reorder flag | Handled correctly | PASS |
| 8 | Negative stock value | Data error displayed | Negative stock rejected | PASS |
| 9 | Multiple products from same supplier | One email per supplier, containing only its products | Supplier-wise emails generated correctly | PASS |
| 10 | Missing Groq API key | Clear warning displayed; pandas analysis remains available | Warning displayed correctly | PASS |

## 2. Prompt Improvement and Re-testing

### Original Prompt
The AI was initially asked to generate complete supplier purchase request emails, including product quantities and costs.

### Improved Prompt
The prompt was modified to ask the AI to generate only:
- Email subject
- Opening paragraph
- Closing paragraph

Python inserts the following information using pandas-calculated values:
- Product names and SKUs
- Reorder quantities
- Individual product costs
- Total purchase cost

### Reason for Improvement
This change prevents the AI model from inventing or modifying purchase quantities and costs. All calculations remain controlled by Python and pandas.

### Re-test Results
- Groq successfully generated emails for all five suppliers.
- Supplier-wise grouping worked correctly.
- JSON email output was generated.
- Purchase quantities and costs were inserted by Python.

**Re-test status:** PASS, after verifying the generated quantities and costs against the pandas reorder table.

## 3. Edge Case Testing

Two mandatory edge cases were tested:

1. Zero average sales: The application handled division by zero by representing days of stock as infinity.
2. Negative stock: The application rejected negative stock values and displayed a validation error.

Both tests passed.

## 4. Responsible AI Checks

- Emails are drafts and are not sent automatically.
- Store managers must review emails before sending.
- The AI does not calculate reorder quantities or purchase costs.
- Supplier-wise grouping prevents mixing products between suppliers.
- Only the required product information is sent to Groq.
- Synthetic inventory data is used for testing.
- API keys are stored in environment variables and are not committed to GitHub.

## 5. Conclusion

All 10 functional test cases passed during manual testing.

The prompt improvement successfully separated AI-generated email wording from Python-based inventory calculations.

The Inventory Reorder Advisor meets the tested functional requirements of the AI-13 assignment.