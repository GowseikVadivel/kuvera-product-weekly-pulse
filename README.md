# Kuvera Product Pulse — six-stage Streamlit prototype

## Workflow screens
1. Workflow Overview
2. Upload Dataset (CSV validation, reporting-window selection, Run Analysis)
3. Review Analytics (KPI metrics, five-color rating distribution, top themes, review evidence, sentiment signals)
4. Fee Explainer + Weekly Product Pulse (source-grounded explainer when qualifying evidence exists; editable pulse and downloads)
5. Approval & Publish (exact-version approval, Reject, Save draft, and explicit Publish; external connectors remain bridge-configured)
6. Activity & Completion (color-coded action/status cards, session timeline, audit records and completion export)

Each screen is rendered independently using the sidebar stage selector. The next-stage CTA navigates rather than appending all downstream content to a single scrolling page.

## Run locally

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Windows: Copy-Item .env.example .env
streamlit run app.py
```

The included `.env.example` is a safe template with empty credential fields. Copy it to `.env` locally and never commit live credentials.

## Optional integrations

Groq pulse refinement is optional and falls back to built-in deterministic drafting when unavailable. Notion/Gmail are only invoked through configured bridge URLs. Without endpoints, outcomes are marked simulated; Gmail action is draft-only and never sends mail automatically.

## Validation

Run `python -m pytest -q` for the module and workflow-contract tests. Run `python -m compileall -q .` for syntax compilation. Streamlit interactive/browser validation requires installing dependencies and launching the app in a browser; this environment did not have Streamlit installed, so a live browser walkthrough is not claimed.


## Optional approval-gated external actions

At the bottom of **Approval & Publish**, optional destination actions are independently selectable:
- **Append approved pulse to Notion** (requires `KUVERA_NOTION_MCP_BRIDGE_URL`)
- **Create Gmail draft (never send)** (requires `KUVERA_GMAIL_MCP_BRIDGE_URL`)

Approval alone performs no external write. The user must check one or both destinations and click **Run selected optional actions**. The app verifies the approval SHA-256 fingerprint against the exact payload before dispatch. The Gmail bridge request uses `action=create_draft_only`, `send=false`, and `never_send=true`; the app does not call a send action. Unconfigured bridges report simulated/not-configured status and do not claim success.

Bridge endpoints are user-supplied HTTP POST adapters that must map the action contract to the connected Notion/Gmail APIs and return a JSON response. Configure local endpoints in `.env`; do not commit credentials.


## Updated sample input and restart flow

- `assets/sample_reviews.csv` has been replaced with the normalized user-provided Kuvera review export (406 rows; columns `review_id`, `date`, `review_text`, `rating`, `helpful_votes`, `developer_replied`). The previous sample CSV is not retained in the package.
- Upload Dataset offers this file through **Download sample CSV**.
- Activity & Completion includes a gold **Create New Draft · Upload another CSV** action. It resets the current draft/session analysis and returns to Upload Dataset with a fresh uploader control.
