# Salesforce Developer Edition Setup

The agent can run against a live Salesforce Developer Edition org using SOQL through `simple-salesforce`. Write operations are disabled in this mode for safety; demonstrate write-action guardrails using `DATA_SOURCE=mock`.

## 1. Sign up for a Developer Edition org

Create a free org at https://developer.salesforce.com/signup. The Developer Edition includes the standard `Account`, `Contact`, `Opportunity`, and `Case` objects.

## 2. Get your security token

In your org:

- Open **Settings** (gear icon) → **My Personal Information** → **Reset My Security Token**.
- Click **Reset Security Token**.
- The token will be emailed to the email address on the account.

## 3. Add a custom field on Account

The agent expects an `Account.Health_Score__c` numeric field for risk classification.

- Go to **Setup** → **Object Manager** → **Account** → **Fields & Relationships**.
- Click **New**, choose **Number**.
- Field label: `Health Score`. Field name: `Health_Score__c`. Length 3, decimals 0.
- Save and ensure the field is visible to your profile.

## 4. Populate sample data

You need at least a handful of `Account` records, plus some `Opportunity` and `Case` records linked to those accounts. You can either create them manually in the UI or use the Data Import Wizard with a CSV. Use the values in `app/db/seed.py` as a guide — the field names line up exactly.

## 5. Configure the agent

Edit `.env`:

```bash
DATA_SOURCE=salesforce

SF_USERNAME=you@example.com
SF_PASSWORD=your_password
SF_SECURITY_TOKEN=your_security_token
SF_DOMAIN=login
```

If you use a sandbox, set `SF_DOMAIN=test`.

## 6. Run

```bash
uvicorn app.main:app --reload
streamlit run ui/streamlit_app.py
```

In the Streamlit sidebar, the **Data source** indicator should show `salesforce`. Read actions will execute against the live org. Write actions return `status=blocked` with a reason indicating that writes are disabled in salesforce mode.

## Notes on safety

- The Salesforce data source escapes single quotes in user-provided values used in SOQL, but for production deployments you should use parameterized queries via the REST API or SOQL bind variables.
- The agent does not use OAuth; it relies on the username/password/token pattern, which is suitable for personal Developer Edition orgs only.
- All read queries are bounded with explicit `LIMIT` clauses.
