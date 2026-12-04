# LedgerLens

**An accounts-payable control-tower prototype: an LLM reads the invoice, deterministic rules judge it, humans decide the exceptions.**

![Data: synthetic](https://img.shields.io/badge/data-synthetic-blue)
![Status: prototype](https://img.shields.io/badge/status-prototype-orange)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB)
![Orchestration: n8n](https://img.shields.io/badge/orchestration-n8n-EA4B71)

LedgerLens extracts fields from vendor invoice PDFs, runs a three-way match (invoice, purchase order, goods receipt) and a set of financial checks, scores the result, and routes each invoice to `AUTO_APPROVE`, `REVIEW` or `ESCALATE`. Flagged invoices go to a human through an email approve / reject link, and each decision is written to an audit log. The scenario is a used-car refurbishment business buying paint, tyres, parts, detailing and RTO / RC-transfer services.

> **Synthetic data disclaimer.** All vendors, GSTINs, car registration numbers, bank accounts, purchase orders, goods receipts and the 200 PDF invoices in this repository are synthetic. They were produced by `scripts/generate_data.py` to benchmark AI-assisted accounts-payable operations. LedgerLens is a portfolio prototype, not a production financial system, and nothing here has been validated on real invoices.

![LedgerLens Looker Studio dashboard showing invoice outcomes, exceptions, spend per car and vendor ageing](docs/screenshots/03_looker_dashboard.png)

*Looker Studio control-tower dashboard built on the Google Sheets data layer. Details in the [visual showcase](#visual-showcase).*

## Contents

- [Key capabilities](#key-capabilities)
- [Visual showcase](#visual-showcase)
- [Business problem and solution](#business-problem-and-solution)
- [Core engineering principles](#core-engineering-principles)
- [System architecture](#system-architecture)
- [End-to-end workflow](#end-to-end-workflow)
- [Deterministic validation and risk scoring](#deterministic-validation-and-risk-scoring)
- [Human-in-the-loop approval](#human-in-the-loop-approval)
- [Evaluation](#evaluation)
- [Cost-benefit analysis (modelled)](#cost-benefit-analysis-modelled)
- [Technology stack](#technology-stack)
- [Repository structure](#repository-structure)
- [Setup and execution](#setup-and-execution)
- [Configuration](#configuration)
- [Security considerations](#security-considerations)
- [Limitations and known edge cases](#limitations-and-known-edge-cases)
- [Production-hardening roadmap](#production-hardening-roadmap)
- [Documentation](#documentation)
- [Author](#author)

## Key capabilities

| Capability | Implementation |
|---|---|
| Structured extraction | LLM (OpenRouter, route `openrouter/free`) converts the PDF text layer to a fixed JSON schema with per-field confidence. Responses are cached on disk. |
| Three-way match | Invoice unit price and quantity checked against the PO and goods receipt. |
| Financial controls | GSTIN format, GST split (CGST+SGST vs IGST) and arithmetic, vendor-master lookup, bank account / IFSC comparison, exact and near-duplicate detection, per-car refurbishment budget. |
| Risk scoring | Each triggered reason code adds a fixed weight, capped at 100. Every outcome carries its reason codes. |
| Routing | `AUTO_APPROVE`, `REVIEW` or `ESCALATE`. Any reason code blocks auto-approval. |
| Human approval | Reviewer email with Approve / Reject links that call an n8n webhook, which appends the decision to an audit log. |
| Reporting | Google Sheets control tower (match view, exceptions, spend per car, vendor ageing, GST summary) and a Looker Studio dashboard. |
| Offline evaluation | `scripts/evaluate.py` replays all 200 invoices against labelled ground truth and writes `eval/results.md`, with no new LLM calls required. |

## Visual showcase

All screenshots come from the synthetic prototype.

### Workflow orchestration (n8n)

![LedgerLens n8n workflow: PDF read and text extraction, cache check, OpenRouter extraction, deterministic rule engine, Google Sheets append, risk routing, reviewer email, and a separate decision webhook with audit log](docs/screenshots/01_n8n_workflow.png)

*The `AP Autopilot - Main Pipeline` workflow. The lower branch is the decision webhook that records reviewer approvals and rejections.*

### Invoice reconciliation (Google Sheets)

![Google Sheets Match_View tab comparing invoice quantity and unit price with PO ordered quantity, goods-receipt quantity and agreed price, with routing status and reason codes](docs/screenshots/02_sheets_match_view.png)

*`Match_View` places each invoice beside its PO and goods-receipt values, with quantity and price variances, routing status and reason codes. The cells are driven by sheet formulas over `Invoice_Log`.*

### Human-in-the-loop controls (approval email)

![Reviewer email for a REVIEW-status invoice showing vendor, PO, car, amount, risk score, reason code PRICE_MISMATCH, and Approve and Reject links](docs/screenshots/04_hitl_approval_email.png)

*Exception alert sent for a flagged invoice. The two links call the decision webhook.*

### Exception analytics

![Bar charts of exception counts by reason code, led by QTY_MISMATCH](docs/screenshots/exception_analysis.png)

*Flagged invoices by reason code, as charted in Looker Studio.*

### Spend analysis

![Per-car comparison of refurbishment budget, approved spend and flagged spend](docs/screenshots/spend_analysis.png)

*Refurbishment budget against approved and flagged spend for each car.*

### Vendor ageing analysis

![Stacked payables-ageing buckets by vendor and a ranking of vendors by exception count](docs/screenshots/vendor_ageing.png)

*Payables ageing buckets (0-30, 31-60, 61+ days) and vendors ranked by exception count.*

## Business problem and solution

Every vendor invoice must be checked against its PO, the goods receipt, GST details, the vendor's bank information and the refurbishment budget of the car it belongs to. Done by hand this is repetitive, and it leaves room for duplicate billing, price and quantity mismatches, wrong tax calculations and suspicious bank-account changes.

LedgerLens automates extraction and the deterministic checks, and sends exceptions to a person rather than auto-approving anything uncertain.

## Core engineering principles

> **AI extracts. Deterministic code validates. Humans decide exceptions.**

| Layer | Responsibility | Does not |
|---|---|---|
| **LLM** (OpenRouter) | Turns invoice text into the defined JSON structure with per-field confidence. | Approve, reject, score risk or choose a route. |
| **Rule engine** (JavaScript in an n8n Code node; mirrored in the Python evaluator) | Three-way match, duplicate, GST, bank and budget checks, risk score and routing. | Guess. Every outcome carries a reason code. |
| **Humans** | Decide flagged invoices through the email links. | Depend on the model's opinion. |
| **Sheets / Looker Studio** | Reporting over the invoice log. | Make decisions. |

Because the model can only return fields, a confusing or hostile invoice cannot approve itself: every extracted value is still compared with the PO, goods receipt and vendor master.

## System architecture

The diagram follows the exported workflow `workflows/ap_autopilot.json`. Blue is AI, green is deterministic code, amber is human action.

```mermaid
flowchart TD
    subgraph INGEST["Ingest"]
        T["Manual trigger<br/>Set Invoice Input"] --> R["Read PDF from disk"]
        R --> X["Extract PDF text layer"]
        X --> C["Check cache<br/>and build prompt"]
    end

    C --> H{"Cache hit?"}
    H -- "Yes" --> P
    H -- "No" --> L["OpenRouter extraction<br/>JSON output, temperature 0<br/>up to 2 attempts"]
    L --> P["Parse JSON and write cache<br/>unusable output = EXTRACTION_FAILED"]

    subgraph RULES["Deterministic rule engine (one n8n Code node)"]
        P --> V["Confidence, GSTIN format,<br/>vendor master, bank details"]
        V --> D["Exact and near-duplicate<br/>detection against ledger"]
        D --> M["Three-way match:<br/>PO price and quantity,<br/>goods-receipt quantity"]
        M --> G["GST split and arithmetic"]
        G --> B["Per-car budget check"]
        B --> S["Weighted risk score<br/>capped at 100"]
    end

    S --> LOG["Append to Invoice_Log<br/>Google Sheets"]
    LOG --> SW{"Route by risk band"}
    SW -- "AUTO_APPROVE" --> AA["Logged, no further action"]
    SW -- "REVIEW or ESCALATE" --> EV{"Eval mode off?"}
    EV -- "Yes" --> EM["Reviewer email<br/>Approve and Reject links"]
    EM -. "reviewer clicks a link" .-> WH["Webhook: GET /ap-decision"]
    WH --> AU["Write audit log<br/>data/audit_log.csv"]
    AU --> RESP["Respond to webhook"]

    LOG -.-> SHEETS["Sheet formulas:<br/>Match_View, Exceptions,<br/>Spend, Ageing, KPIs"]
    SHEETS -.-> LK["Looker Studio dashboard"]

    classDef ai fill:#e8f0fe,stroke:#4a6fd8,color:#111;
    classDef det fill:#e6f4ea,stroke:#2e7d32,color:#111;
    classDef human fill:#fff4e5,stroke:#e08a00,color:#111;
    class L ai;
    class C,H,P,V,D,M,G,B,S,SW,EV,AA,LOG,AU det;
    class EM,WH human;
```

Notes on what the diagram does and does not show:

- **Fallback parser.** The n8n workflow has no text-layer fallback of its own: output that cannot be parsed becomes `EXTRACTION_FAILED`. The regex text-layer parser lives in `scripts/evaluate.py`. It writes its results to `data/cache/`, which is the same cache directory the workflow reads, so the two share cached extractions.
- **Reporting layer.** The workflow writes to the `Invoice_Log` tab only. The other tabs and the Looker Studio report are built on top of it and are shown in the screenshots; they are not part of the repository export.
- **Shared state.** Duplicate and budget checks read `data/processed_ledger.json`, which the workflow and the evaluator both write.

Further detail (data model, failure handling, trust boundaries) is in [`docs/architecture.md`](docs/architecture.md).

## End-to-end workflow

1. **Ingest.** A manual trigger feeds `Set Invoice Input` (`file_id`, `file_path`, `eval_mode`, `model_id`). The workflow reads the PDF and extracts its text layer.
2. **Cache check.** `/files/cache/<file_id>.json` is looked up. A hit skips the LLM call.
3. **Extract.** On a miss, one OpenRouter chat-completion request returns JSON (temperature 0, JSON response format, up to two attempts, 3 s apart).
4. **Parse and cache.** Valid JSON is cached. Invalid or empty output adds `EXTRACTION_FAILED`.
5. **Check.** The rule engine runs the checks below and collects reason codes.
6. **Score and route.** Weights are summed (capped at 100) and the invoice is routed.
7. **Log.** Every invoice, including auto-approved ones, is appended to `Invoice_Log` and to the local ledger.
8. **Notify.** `REVIEW` and `ESCALATE` invoices trigger a reviewer email unless `eval_mode` is true.
9. **Decide and audit.** A reviewer clicks Approve or Reject; the webhook appends the decision to `audit_log.csv`.

The workflow processes one invoice per run. Batch processing of all 200 invoices is done by `scripts/evaluate.py`, not by n8n.

## Deterministic validation and risk scoring

Reason codes and weights as implemented in the n8n rule engine and in `scripts/evaluate.py`:

| Reason code | Weight | Rule as implemented |
|---|---:|---|
| `EXACT_DUPLICATE` | 60 | An earlier ledger entry has the same vendor (GSTIN or name) and the same invoice number. |
| `NEAR_DUPLICATE` | 60 | Same vendor, total within ₹1 of an earlier entry, and a matching normalised invoice number (a trailing `-A` or `/R1` style suffix is ignored). |
| `EXTRACTION_FAILED` | 60 | Model output could not be parsed, or no invoice number was extracted. |
| `BANK_CHANGE` | 50 | Bank account differs from the vendor master, or IFSC is present and differs. |
| `UNKNOWN_VENDOR` | 50 | Neither GSTIN nor name matches the vendor master. |
| `MISSING_PO` | 40 | The PO number is not in the PO table. |
| `INVALID_GSTIN` | 30 | GSTIN fails the 15-character format check (format only, not a registry lookup). |
| `PRICE_MISMATCH` | 25 | Invoice unit price differs from the PO price by more than 1% in either direction. |
| `QTY_MISMATCH` | 25 | Invoice quantity exceeds the goods-receipt quantity, or differs from the PO quantity. |
| `WRONG_GST_SPLIT` | 20 | Haryana (`06`) vendors must show CGST and SGST (equal within ₹1) and no IGST; all other states must show IGST only. |
| `WRONG_GST_MATH` | 20 | Total tax deviates from 18% of taxable value by more than 1.5%, or taxable value plus tax differs from the total by more than ₹2. |
| `OVER_CAR_BUDGET` | 20 | Taxable value of this invoice plus earlier `AUTO_APPROVE` spend on the same car exceeds the car's budget. |
| `LOW_CONFIDENCE` | 15 | The lowest per-field extraction confidence is below 0.85. |

Routing:

| Status | Condition | Action |
|---|---|---|
| `AUTO_APPROVE` | No reason codes | Logged; no human action. |
| `REVIEW` | Any reason code and score of 60 or less | Reviewer email with Approve / Reject links. |
| `ESCALATE` | Score above 60 | Same email path; the SOP assigns these to senior finance review. |

An invoice with any reason code is never auto-approved, even if its score is below 20 (for example `LOW_CONFIDENCE` alone scores 15 and routes to `REVIEW`). A single reason code never exceeds 60, so `ESCALATE` requires at least two codes. Reviewer procedures per code are in [`docs/exception_playbook.md`](docs/exception_playbook.md). Response times and roles are defined in [`docs/SOP.md`](docs/SOP.md); they are procedures, not enforced by the workflow.

Two small differences between the implementations: the n8n near-duplicate check also matches on an identical PO number, whereas the evaluator matches on the normalised invoice number only. The evaluator is the source of the published results.

## Human-in-the-loop approval

For `REVIEW` and `ESCALATE` invoices the workflow emails the file ID, invoice number, vendor, PO, car, amount, bank account, risk score and reason codes, with two links:

```text
GET /webhook/ap-decision?file_id=...&invoice_no=...&decision=APPROVED|REJECTED&reviewer=ap_manager
```

The `Webhook` node appends a row (`timestamp, file_id, vendor_invoice_no, decision, reviewer, notes`) to `data/audit_log.csv` and replies with a confirmation. What this prototype does **not** do: authenticate the reviewer, sign or expire the links, accept a free-text comment, prevent repeat clicks, or write the decision back to `Invoice_Log`. See [Security considerations](#security-considerations). The approval links point at `localhost:5678`, so they work only from the machine running n8n.

## Evaluation

### Methodology

The benchmark is 200 synthetic invoices rendered in three PDF layouts: 150 clean (including 10 with within-tolerance rounding) and 50 with planted errors. Labels are in `data/ground_truth.csv`. `scripts/evaluate.py` runs the full pipeline over all 200 invoices in file order and compares the routing decision with the label. An invoice counts as flagged if it is routed to `REVIEW` or `ESCALATE`.

**Extraction provenance.** In the recorded run, 4 invoices came from cached LLM responses and 196 from the deterministic PDF text-layer parser; no new live LLM calls were made. The published numbers therefore mainly exercise the rule engine and the text parser, **not** the accuracy of LLM extraction. Token counts for fallback-parsed invoices are simulated estimates, not OpenRouter usage.

### Measured results (from `eval/results.md`)

| Metric | Result |
|---|---:|
| Invoices evaluated | 200 (150 clean, 50 planted errors) |
| `AUTO_APPROVE` | 145 (72.5%) |
| `REVIEW` | 50 (25.0%) |
| `ESCALATE` | 5 (2.5%) |
| Routed to humans | 55 (27.5%) |
| Precision | 90.91% |
| Recall (planted errors flagged) | 100.00% (50 of 50) |
| F1 | 95.24% |
| False-flag rate | 3.33% (5 of 150 clean invoices) |
| Value of all 55 flagged invoices | ₹5,84,049.36 |
| Value of the 50 flagged planted-error invoices | ₹5,48,472.36 |
| Value of invoices flagged as duplicates | ₹30,798 (8 invoices) |

### Confusion matrix (decision level)

| | Predicted: flag (`REVIEW` / `ESCALATE`) | Predicted: `AUTO_APPROVE` | Total |
|---|:---:|:---:|:---:|
| **Actual: error** | TP = 50 | FN = 0 | 50 |
| **Actual: clean** | FP = 5 | TN = 145 | 150 |
| **Total** | 55 | 145 | 200 |

Per error class, the expected reason code was raised for every planted instance. The 11 classes total 54 instances because four invoices (`INV_0197` to `INV_0200`) carry two planted error types each.

| Error class | Planted | Caught |
|---|---:|---:|
| `BANK_CHANGE` | 7 | 7 |
| `PRICE_MISMATCH` | 7 | 7 |
| `QTY_MISMATCH` | 7 | 7 |
| `WRONG_GST_SPLIT` | 6 | 6 |
| `EXACT_DUPLICATE`, `NEAR_DUPLICATE`, `INVALID_GSTIN`, `MISSING_PO`, `UNKNOWN_VENDOR`, `WRONG_GST_MATH` | 4 each | 4 each |
| `OVER_CAR_BUDGET` | 3 | 3 |

### How to read these numbers

- **Held value is not savings.** ₹5,84,049.36 is the value of invoices *held for review*. It is not confirmed fraud and not a realised saving. It includes ₹35,577 from the 5 clean invoices that were flagged. The ₹5,48,472.36 figure in `eval/results.md` counts only invoices labelled as errors, which a real deployment would not know in advance.
- **Duplicate value** (₹30,798) counts as saved only if a reviewer confirms the duplicate and stops the payment.
- **Perfect recall is a property of this benchmark, not of the system.** The planted errors were written by the same author as the rules, so every planted error has a matching rule. Real invoices will contain errors nobody planted.
- **The 5 false flags have a known cause in the benchmark.** The flagged clean invoices (`INV_0105` to `INV_0109`) share their POs and goods receipts with the planted `QTY_MISMATCH` invoices (`INV_0156` to `INV_0160`), whose receipts show two fewer units. The clean invoices therefore bill more than was received and the rule fires correctly against that data. This is a benchmark-construction issue, not evidence about real-world false-flag rates.
- **Ordering effect.** `INV_0173`, `INV_0175` and `INV_0176` score 70 and escalate because an unknown vendor with a Haryana GSTIN also trips `WRONG_GST_SPLIT`. This is conservative, and a production rule set could suppress the secondary check.

## Cost-benefit analysis (modelled)

Everything in this section is **modelled** from stated assumptions, not measured. The full model, sensitivity tables and a pilot validation plan are in [`docs/cost_benefit.md`](docs/cost_benefit.md).

| Assumption | Value |
|---|---|
| Manual effort per invoice | 4.0 min |
| Human effort per flagged invoice | 1.5 min |
| Exception rate | 27.5% (measured on this synthetic set, which was seeded with about 25% errors) |
| Labour cost | ₹35,000 per month over 176 hours (₹198.86/hour) |
| LLM API cost in production | ≈ ₹0.007 per invoice (illustrative) |
| Hosting | ≈ ₹1,500 per month VPS |

| Modelled output | Value |
|---|---:|
| Human effort on 200 invoices | 1.38 h vs 13.33 h manual (89.7% reduction) |
| Net saving per invoice | ≈ ₹11.88 |
| Break-even volume | ≈ 127 invoices per month |
| Net annual saving at 1,000 invoices per month | ≈ ₹1.25 lakh |
| Net annual saving at 5,000 invoices per month | ≈ ₹6.95 lakh |
| Pessimistic case (40% exceptions, 5 min each) | 50% effort reduction; break-even ≈ 227 invoices per month |

The saving is driven by routing: reviewer time on flagged invoices matters far more than API cost. "Labour value" is released capacity, not cash. The model does not price missed errors, false flags, build or maintenance effort, or the extra work scanned invoices would need.

## Technology stack

| Area | Technology |
|---|---|
| Orchestration | n8n (self-hosted via Docker Compose; image `docker.n8n.io/n8nio/n8n:latest`) |
| LLM access | OpenRouter, route `openrouter/free` (the serving model can change over time) |
| Rule engine | JavaScript in n8n Code nodes; Python mirror in `scripts/evaluate.py` |
| Data generation and evaluation | Python: `requests`, `python-dotenv`, `pandas`, `reportlab`, `pypdf` |
| Data store and reporting | Google Sheets, Looker Studio |
| Notifications and approval | n8n email node (SMTP) with webhook links |

## Repository structure

```text
LedgerLens/
├── README.md
├── docker-compose.yml
├── .env.example
├── .gitignore
├── data/
│   ├── invoices/               # 200 synthetic PDF invoices
│   ├── vendors.csv             # synthetic vendor master
│   ├── purchase_orders.csv
│   ├── goods_receipts.csv
│   ├── car_budgets.csv
│   ├── ground_truth.csv        # labelled planted errors
│   └── invoice_log.csv         # output of the evaluation run
├── scripts/
│   ├── generate_data.py        # synthetic data and PDF generator
│   ├── evaluate.py             # extraction, rule engine, metrics, report writer
│   ├── test_openrouter.py      # one-off OpenRouter connectivity check
│   └── requirements.txt
├── workflows/
│   └── ap_autopilot.json       # n8n export (credential references only)
├── docs/
│   ├── architecture.md
│   ├── SOP.md
│   ├── exception_playbook.md
│   ├── cost_benefit.md
│   ├── risk_register.md
│   └── screenshots/
└── eval/
    └── results.md
```

Runtime files such as `data/cache/`, `data/processed_ledger.json` and `data/audit_log.csv` are generated locally and git-ignored.

## Setup and execution

### Prerequisites

- Python 3.10 or later (the evaluation was run for this README on Python 3.12)
- Git
- Docker and Docker Compose, for n8n
- For live extraction and the full workflow: an OpenRouter API key, a Google account (Sheets) and SMTP credentials

### 1. Clone

```bash
git clone https://github.com/AayushShukla23/LedgerLens.git
cd LedgerLens
```

### 2. Create a virtual environment

Windows (PowerShell or CMD):

```bash
python -m venv .venv
.venv\Scripts\activate
```

Windows (Git Bash):

```bash
python -m venv .venv
source .venv/Scripts/activate
```

Linux / macOS:

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r scripts/requirements.txt
```

### 4. Run the evaluation without new LLM calls

The synthetic dataset is already committed, so no generation step is needed.

```bash
python scripts/evaluate.py --max-llm-calls 0
```

With `--max-llm-calls 0` no live OpenRouter request is made. Each invoice is read from the local cache if present, otherwise parsed by the deterministic PDF text-layer parser. The report is printed and written to `eval/results.md`.

On a fresh clone the cache (`data/cache/`, git-ignored) is empty, so all 200 invoices use the fallback parser. The decision metrics match the published results; the extraction breakdown will read `PDF Text-Layer Fallback: 200` instead of the recorded 4 cached / 196 fallback, and the token total will differ. Running the script rewrites `eval/results.md` and `data/invoice_log.csv`.

### 5. Regenerate the dataset (optional)

```bash
python scripts/generate_data.py
```

> **Warning.** The current generator does not reproduce the committed `data/car_budgets.csv`: committed budgets are ₹1,50,000 for most cars, while the script assigns randomised ₹65,000 to ₹95,000 budgets. Other files match apart from line endings, and PDFs are rewritten. In a check run for this README, regenerating and then evaluating gave 144 / 51 / 5 (`AUTO_APPROVE` / `REVIEW` / `ESCALATE`) and 6 false flags, not the published 145 / 50 / 5 and 5. Use the committed data to reproduce the published results.

### 6. Start n8n

```bash
cp .env.example .env     # then edit .env: set N8N_ENCRYPTION_KEY to a long random string
docker compose up -d
```

Open <http://localhost:5678> and create the local owner account. Compose mounts `./data` into the container as `/files`, which the workflow uses for invoices, reference CSVs, the cache, the ledger and the audit log.

### 7. Import the workflow and configure credentials

1. In n8n choose **Import from file** and select `workflows/ap_autopilot.json`.
2. Create credentials in your own n8n instance (the export holds references only, no secrets):
   - **OpenRouter**: an HTTP Header Auth credential carrying your API key as a bearer token, used by the `OpenRouter Extract` node.
   - **Google Sheets**: OAuth2, used by `Append to Invoice_Log`.
   - **SMTP**: used by `Send an Email`.
3. Point `Append to Invoice_Log` at your own spreadsheet. Create an `Invoice_Log` tab whose header row matches the columns of `data/invoice_log.csv`. The exported workflow references the author's sheet, which you cannot access.
4. In `Send an Email`, replace the sender and recipient addresses, which are set to the author's in the export.
5. In `Set Invoice Input`, set `file_id` and `file_path` to the invoice to process (the export is set to `INV_0197`). Set `eval_mode` to `true` to suppress reviewer emails.
6. **Activate** the workflow. The email links use the production webhook path `/webhook/ap-decision`, which only responds while the workflow is active.
7. Run **Execute workflow**. Approve or reject from the email, then check `data/audit_log.csv`.

The workflow and the evaluator share `data/cache/` and `data/processed_ledger.json`. After running `evaluate.py`, processing an invoice in n8n will find it in the cache and compare it against the evaluator's ledger.

### Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `HTTP 429` from OpenRouter | Free routes share rate limits. Wait and rerun; the cache avoids repeating invoices that already succeeded. |
| n8n cannot find invoice files | Confirm `./data` is mounted at `/files` as in `docker-compose.yml`, and that `file_path` starts with `/files/`. |
| Code node fails on `require('fs')` | Keep `NODE_FUNCTION_ALLOW_BUILTIN=fs,path` in the compose environment. |
| Approve / Reject link returns a not-registered error | The workflow is not active. Activate it, or use the test webhook URL while listening. |
| Links do not open on another device | They point at `localhost:5678`. Remote reviewers would need a reachable HTTPS URL. |
| Results differ between runs | `openrouter/free` can be served by different models over time. Compare using the cache or fallback path and record the model used. |
| Metrics differ from `eval/results.md` | You may have regenerated the dataset; see the warning in step 5. |
| Virtual environment will not activate on Windows | Use the PowerShell / CMD or Git Bash command that matches your shell. |

## Configuration

| Variable | Used by | Purpose |
|---|---|---|
| `OPENROUTER_API_KEY` | `scripts/evaluate.py`, `scripts/test_openrouter.py` | API key for live extraction. Not needed with `--max-llm-calls 0`. |
| `OPENROUTER_MODEL` | `scripts/evaluate.py` | Model identifier; defaults to `openrouter/free` if unset. The n8n workflow takes its model from the `model_id` field in `Set Invoice Input`. |
| `N8N_ENCRYPTION_KEY` | `docker-compose.yml` | Key n8n uses to encrypt stored credentials. Set your own value before first start. |

`.env.example` contains placeholders only. The n8n workflow does not read `OPENROUTER_API_KEY` from `.env`; its key lives in the n8n credential store. Fixed compose settings: time zone `Asia/Kolkata`, file access restricted to `/files`, and built-in modules `fs` and `path` allowed in Code nodes.

## Security considerations

- **Secrets.** Never commit `.env`, API keys, SMTP credentials or n8n credentials. `.env` is git-ignored, and the workflow export contains credential references, not credential values.
- **Prompt-injection posture.** The model has no tools and returns data only. Its output is validated against the PO, goods receipt and vendor master, and cannot set the route.
- **Approval links are not authentication.** They are plain unauthenticated GET requests, not signed, expiring or single-use. Anyone who can reach the webhook and guess the parameters can record a decision, and a missing `decision` parameter is recorded as `REJECTED`.
- **No separation of duties.** The reviewer identity is fixed in the link, and decisions are not written back to `Invoice_Log`.
- **Local-only deployment.** n8n is exposed on port 5678 over HTTP, and the compose file uses the unpinned `latest` image tag.
- **Data handling.** Invoice text is sent to a third-party LLM provider on a cache miss. That is acceptable for synthetic data; real financial data would need a data-protection review.
- **Export hygiene.** The workflow export includes the author's email address and a Google Sheet identifier. Replace them when adapting the workflow.

The full automation risk list is in [`docs/risk_register.md`](docs/risk_register.md).

## Limitations and known edge cases

1. **Synthetic benchmark.** Results do not establish accuracy on real vendor invoices, and the benchmark was built by the author of the rules.
2. **LLM extraction is barely measured.** 196 of the 200 evaluated invoices went through the regex parser, which was written for the three synthetic layouts.
3. **Digital PDFs only.** Extraction relies on a text layer. Scanned or handwritten invoices need an OCR or vision pre-processing stage.
4. **One line item per invoice.** The checks read the first line item only.
5. **Sequential, stateful checks.** Duplicate and cumulative budget checks depend on processing order and on a shared JSON ledger. Parallel ingestion could create race conditions; the budget check also counts only earlier `AUTO_APPROVE` spend.
6. **Single invoice per n8n run.** The workflow starts from a manual trigger with a configured `file_id`; there is no folder watcher or batch loop.
7. **Single GST rate.** Tax is checked against 18% only. A real deployment needs a rate table keyed by HSN / SAC code.
8. **Approval flow is minimal.** No authentication, comments, SLA enforcement or write-back; `ESCALATE` and `REVIEW` use the same email.
9. **Model route variability.** `openrouter/free` can be served by different models, so extraction quality can change over time.
10. **Reporting layer not reproducible from the repo.** The Sheets formulas and Looker Studio report appear only in screenshots.
11. **Payments are out of scope.** The prototype does not execute payments or integrate with an ERP.

## Production-hardening roadmap

These are planned improvements, not implemented features.

| Priority | Item |
|---|---|
| High | Signed, expiring, single-use approval tokens and SSO |
| High | Pinned, contracted model with a regression test suite |
| High | PostgreSQL with uniqueness constraints in place of file and sheet state |
| Medium | Cap auto-approval by invoice value; heavier sampling for new vendors |
| Medium | OCR or vision extraction for scanned invoices |
| Medium | GST rate table by HSN / SAC code |
| Medium | Pilot on a real, labelled invoice sample with measured timings |
| Medium | Align duplicate logic between n8n and the evaluator; fix goods-receipt sharing in the benchmark generator |
| Low | Weekly AI-written management summary over code-computed figures |

## Documentation

| Document | Description |
|---|---|
| [`docs/architecture.md`](docs/architecture.md) | System architecture, data model, failure handling, trust boundaries, deployment view |
| [`docs/SOP.md`](docs/SOP.md) | Roles, RACI, routing, response times, escalation, control summary |
| [`docs/exception_playbook.md`](docs/exception_playbook.md) | Reviewer guidance for every reason code |
| [`docs/cost_benefit.md`](docs/cost_benefit.md) | Modelled ROI, break-even and sensitivity analysis |
| [`docs/risk_register.md`](docs/risk_register.md) | Automation risks, controls and residual ratings |
| [`eval/results.md`](eval/results.md) | Evaluation metrics, confusion matrix and limitations |

Finance and operations readers: start with the SOP and exception playbook. Engineers: start with the architecture document and `workflows/ap_autopilot.json`. Anyone judging the numbers: read the evaluation report and cost-benefit model, which state their assumptions.

## Author

Built by **Aayush Shukla**, final-year B.Tech Computer Science student.
[GitHub](https://github.com/AayushShukla23) · [LinkedIn](https://linkedin.com/in/aayush-shukla-592467297)
