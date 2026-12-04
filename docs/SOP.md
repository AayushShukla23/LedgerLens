# SOP-AP-001: Daily AP Invoice Processing with LedgerLens

> **Synthetic data.** This SOP describes how the LedgerLens prototype is operated on generated invoices, vendors and purchase orders. SLAs, thresholds and roles are prototype assumptions and must be confirmed by Finance before any real use.

| | |
|---|---|
| **Document ID** | SOP-AP-001 |
| **Version** | 1.2 |
| **Owner** | AP and Refurbishment Operations |
| **Effective date** | December 2026 |
| **Review cycle** | Every 6 months, and after any change to rules, weights or thresholds |
| **Scope** | Vendor invoices for used-car refurbishment: paint, tyres, spare parts, detailing, RC transfer |
| **Related documents** | `docs/exception_playbook.md`, `docs/architecture.md`, `docs/risk_register.md`, `docs/cost_benefit.md` |

**Contents:** 1 Purpose · 2 Control principle · 3 Roles and RACI · 4 Status definitions · 5 Prerequisites · 6 Ingestion and triage · 7 Routing, SLAs and escalation · 8 Exception review · 9 Urgent invoices · 10 Callback verification · 11 End-of-day reconciliation · 12 Reason-code quick reference · 13 System issues and change control · 14 Control summary · 15 Records · 16 KPIs · 17 Training · 18 Version history

---

## 1. Purpose

To process vendor invoices quickly and consistently by letting the system handle repetitive extraction and checking, while ensuring that every invoice with a risk signal is reviewed and decided by a person, and that every decision is recorded.

## 2. Control principle

**AI extracts invoice data. Deterministic checks validate it. Humans review exceptions and make the financial decisions.**

LedgerLens identifies and routes invoices. It does **not** authorize payment and does **not** execute payment. Payment release remains a separate, human-controlled step outside this SOP.

---

## 3. Roles and responsibilities

| Role | Responsibilities |
|---|---|
| **AP Executive** | Runs the daily batch, reviews `REVIEW` items, records decisions, samples auto-approved invoices, performs end-of-day reconciliation |
| **Finance Manager / Operations Head** | Reviews `ESCALATE` items, performs or approves callback verification, resolves unresolved escalations, signs off weekly KPIs |
| **Vendor Master Owner** | Maintains vendor details and bank accounts; applies bank-detail changes only after verification (§10) |
| **Hub Operations Manager** (Workshop / Operations Lead) | Provides purchase orders and job cards / goods receipts, confirms whether work was done, approves PO price amendments and car-budget overruns |
| **Procurement** | Onboards new vendors from the KYC pack (PAN, GST certificate, cancelled cheque) |
| **System Administrator** | Keeps n8n, credentials and the model connection running; manages rule and threshold changes (§13) |

**Segregation of duties.** The person who maintains the vendor master must not also approve invoices for that vendor. A reviewer must not approve an invoice they submitted or arranged.

### RACI

R = does the work, A = accountable, C = consulted, I = informed.

| Activity | AP Executive | Finance Mgr / Ops Head | Vendor Master Owner | Hub Ops Manager | Procurement | System Admin |
|---|:--:|:--:|:--:|:--:|:--:|:--:|
| Keep reference data current (vendors, POs, receipts, budgets) | I | A | R (vendors) | R (POs, receipts, budgets) | C | I |
| Run daily batch | R, A | I | | | | C |
| Review `REVIEW` items | R, A | I | | C | | |
| Review `ESCALATE` items | C | R, A | | C | | |
| Callback verification and bank-detail change | R | A | R (master update) | | | |
| Vendor onboarding (`UNKNOWN_VENDOR`) | C | A | C | C | R | |
| PO amendment, car-budget approval | I | I | | R, A | | |
| Sample check of auto-approved invoices | R, A | I | | | | I |
| Rule, weight or threshold change | C | A | | | | R |

---

## 4. Status definitions

| Status | Set by | Meaning |
|---|---|---|
| `AUTO_APPROVE` | System | Score 0 to 19 and no reason codes. Not reviewed unless sampled. |
| `REVIEW` | System | Score 20 to 60, or a reason code is present. Needs an AP Executive decision. |
| `ESCALATE` | System | Score 61 to 100. Needs a Finance Manager / Operations Head decision. |
| `PENDING_REVIEW` | Reviewer workflow | A flagged item awaiting a decision, or on hold while evidence is gathered. |
| Approve | Reviewer | Every flagged issue is explained and acceptable; recorded in `Audit_Log`. |
| Reject | Reviewer | An issue is confirmed and cannot be corrected on this invoice; recorded in `Audit_Log`. |

---

## 5. Prerequisites before running a batch

| # | Check | Where |
|---|---|---|
| 1 | Approved vendors and their bank accounts are current | `Vendors` tab (`vendors.csv`) |
| 2 | Approved purchase orders are loaded | `PO` tab |
| 3 | Goods receipts / job cards are loaded | `GoodsReceipt` tab |
| 4 | Vehicle refurbishment budgets are current | `Car_Budgets` tab (`car_budgets.csv`) |
| 5 | n8n workflow is running and invoice files are accessible | n8n |
| 6 | The model connection responds (a test call succeeds) | n8n credentials |

Do not start the batch if checks 1 to 4 are stale: the rules compare invoices against this data, so out-of-date reference data produces wrong flags.

---

## 6. Procedure: ingestion and triage

**Frequency:** every morning, or whenever a new invoice batch arrives.

```mermaid
flowchart TD
    A["Confirm reference data is current"] --> B["Place invoices in data/invoices/<br/>and run the n8n workflow"]
    B --> C["Extraction, rule checks, risk score"]
    C --> D["Record in Invoice_Log"]
    D --> E{"Routing status"}
    E -- "AUTO_APPROVE" --> F["Sample check<br/>10 percent, minimum 5"]
    E -- "REVIEW" --> G["AP Executive review<br/>within 4 hours"]
    E -- "ESCALATE" --> H["Finance Manager / Operations Head<br/>within 2 hours"]
    G --> I{"Decision"}
    H --> I
    I -- "Approve or Reject" --> J["Recorded in Audit_Log"]
    I -- "Hold" --> K["PENDING_REVIEW<br/>owner and next step noted"]
    F --> L["End-of-day reconciliation"]
    J --> L
    K --> L
```

1. Place the vendor PDF invoices in `data/invoices/` and provide the file path to the n8n workflow.
2. LedgerLens extracts invoice fields into structured data. Results are cached so a rerun does not repeat the AI call.
3. The rule engine performs the financial checks and assigns a risk score from 0 to 100, with reason codes.
4. Every processed invoice is recorded in the `Invoice_Log` tab.
5. Invoices are routed by risk score (§7).
6. Note the batch size and the count per status in the daily log (§11).

**If extraction fails for an invoice** (`EXTRACTION_FAILED` or `LOW_CONFIDENCE`), treat it as an exception: the reviewer reads the PDF and enters or confirms the fields manually. Never approve an invoice whose fields the system could not read reliably.

**Batch completeness check.** The number of invoice files placed in the folder must equal the number of rows added to `Invoice_Log`. If they differ, find the missing invoices before continuing.

---

## 7. Routing, SLAs and escalation

| Status | Risk score | Owner | Target SLA | Required action |
|---|---:|---|---|---|
| `AUTO_APPROVE` | 0 to 19, no reason codes | System | Immediate | Marked approved by the automated routing. Subject to sampling (§8) |
| `REVIEW` | 20 to 60 | AP Executive | Within 4 hours of routing | Review `Match_View`, follow `exception_playbook.md`, record a decision |
| `ESCALATE` | 61 to 100 | Finance Manager / Operations Head | Within 2 hours of routing | Hold the invoice. Perform callback verification for `BANK_CHANGE` or compound alerts |

*SLAs are prototype targets, not measured service levels.*

**SLA breach.** If a `REVIEW` item is unresolved after its SLA, notify the Finance Manager. If an `ESCALATE` item is unresolved after its SLA, notify the Operations Head. Record the delay and reason in the `Exceptions` tab.

**Hold rule.** Any invoice with `BANK_CHANGE`, `EXACT_DUPLICATE` or `UNKNOWN_VENDOR` is not paid until a reviewer has recorded a decision, whatever its total score.

---

## 8. Procedure: exception review

For each `REVIEW` or `ESCALATE` invoice:

1. **Open** the item from the alert email or the `Exceptions` tab, and read every reason code. Do not stop at the first one.
2. **Inspect** the invoice in `Match_View`: invoice vs purchase order vs goods receipt (price, quantity, tax, total).
3. **Verify** against source documents: the PO, the job card or goods receipt, and the vendor master.
4. **Resolve each reason code** using the `exception_playbook.md` entry for that code.
5. **Decide** one of:
   - **Approve**: every flagged issue is explained and acceptable
   - **Reject**: an issue is confirmed and cannot be corrected
   - **Hold / query vendor**: information is missing; ask the vendor or the workshop, and keep the item `PENDING_REVIEW`
6. **Record** the decision using the Approve or Reject link, and add a comment stating the reason in one or two sentences (reason code, evidence checked, outcome).
7. Confirm the decision appears in `Audit_Log` with reviewer ID, decision and timestamp.

### Reviewer rules

- Verify the invoice against the PO and goods receipt, not against the AI's extraction alone.
- Investigate every reason code on the invoice.
- Never approve an invoice merely because the AI extracted its fields successfully.
- Confirm vendor identity and bank details before approving any bank-change case.
- Always record a reason when approving or rejecting an exception.
- If you are unsure, escalate rather than approve.
- Never approve to clear the queue or meet an SLA.

### Sampling of auto-approved invoices

Auto-approval removes human sight of an invoice, so a control is needed on the system itself. After each batch, the AP Executive checks a random sample of auto-approved invoices (recommended: 10% of the batch, minimum 5) against the PO and goods receipt, and logs the outcome. Any error found in a sampled invoice is reported to the System Administrator as a possible missed detection (§13).

---

## 9. Urgent invoices

Pressure to pay quickly is a common feature of fraud attempts, so urgency never relaxes a control.

- An urgent invoice may be **processed first**, but it goes through the same checks, routing and hold rules.
- A request to skip verification, accept new bank details by email or "pay now, document later" is declined and reported to the Finance Manager.
- If the system is unavailable, use the manual fallback in §13.

---

## 10. Callback verification and bank-detail changes

A changed bank account is a common fraud signal, so it is verified outside the invoice.

1. Do **not** use phone numbers, emails or links printed on the invoice or in the request.
2. Contact the vendor using details already held in the vendor master or from a previously verified contact.
3. Ask the vendor to confirm the new account and IFSC, and the reason for the change. Collect a cancelled cheque.
4. The Finance Manager or Operations Head approves the verified change.
5. Only then does the Vendor Master Owner update the `Vendors` tab, and the invoice is re-run.
6. Record the date, the person contacted, the number used and the outcome in the `Exceptions` tab.

---

## 11. End-of-day reconciliation

1. Open the `Exceptions` tab.
2. Confirm that no item from the day's batch is still `PENDING_REVIEW` without a reviewer comment or an SLA-breach note.
3. Confirm that `Audit_Log` shows reviewer ID, decision and timestamp for every approval or rejection.
4. Review unresolved escalations with the Finance Manager or Operations Head.
5. Confirm that every invoice from the batch appears in `Invoice_Log` (batch count in = rows logged).
6. Record in the daily log: batch size, counts per status, auto-approved sample result, items carried over.

---

## 12. Quick reference: reason codes

Reason code names should match those emitted by the rule engine. Full steps are in `exception_playbook.md`.

| Reason code | Meaning | First action |
|---|---|---|
| `EXACT_DUPLICATE` / `NEAR_DUPLICATE` | Same or very similar invoice seen before | Compare with the earlier invoice and its payment status; reject if it is a repeat |
| `BANK_CHANGE` | Bank account or IFSC differs from vendor master | Callback verification (§10); hold until verified |
| `UNKNOWN_VENDOR` | Vendor not in the vendor master | Confirm vendor legitimacy through the Hub Operations Manager; send the KYC pack to Procurement; do not pay until onboarded |
| `MISSING_PO` | No matching approved purchase order | Ask the Hub Operations Manager for a valid PO or reject as unauthorized spend; hold |
| `PRICE_MISMATCH` | Unit price differs from PO beyond tolerance | Compare with PO; ask the vendor to correct or obtain an approved PO amendment |
| `QTY_MISMATCH` | Billed quantity differs from ordered or received | Check the job card or goods receipt; pay only what was received |
| `INVALID_GSTIN` | GSTIN fails format validation | Ask the vendor for the correct GSTIN and a corrected invoice |
| `WRONG_GST_SPLIT` / `WRONG_GST_MATH` | Tax split or arithmetic is wrong | Recompute; request a corrected invoice |
| `OVER_CAR_BUDGET` | Cumulative spend on the car would exceed its budget | Obtain budget approval from the Hub Operations Manager, or reject |
| `LOW_CONFIDENCE` / `EXTRACTION_FAILED` | The system could not read fields reliably | Read the PDF and confirm fields manually |

---

## 13. System issues and change control

- **System unavailable or model failing:** pause the batch and notify the System Administrator. Do not release invoices on the strength of partial results.
- **Manual fallback for urgent invoices:** check each one by hand against the PO, the goods receipt and the vendor master (price, quantity, tax split and arithmetic, GSTIN, bank details, duplicates, car budget), record the decision in `Audit_Log`, and log it as a manual-processing exception. Re-run the invoice through LedgerLens when the system recovers.
- **Suspected missed or wrong flag:** report it with the invoice ID to the System Administrator. Reviewer overrides and sample failures are reviewed weekly.
- **Changes to rules, weights, thresholds or the model:** require written approval from the Finance Manager, a rerun of the benchmark in `eval/results.md`, and an updated version of this SOP and `architecture.md`.

---

## 14. Control summary

| Risk | Control in this SOP | Evidence |
|---|---|---|
| Duplicate payment | Duplicate checks, hold rule, reviewer comparison with original | `Invoice_Log`, `Audit_Log` |
| Payment diversion through bank-detail change | Bank check, hold rule, out-of-band callback, second approver | `Exceptions` tab callback record |
| Unauthorized or unvetted spend | PO match, `MISSING_PO` and `UNKNOWN_VENDOR` holds, Procurement onboarding | `Exceptions` tab, vendor master |
| Overbilling on price or quantity | Three-way match and variance checks | `Match_View`, reviewer comment |
| Errors the system misses | Sampling of auto-approved invoices, weekly review of sample failures | Daily log, KPI report |
| Reviewer error or rubber-stamping | Mandatory reason comment, override-rate KPI, escalate when unsure | `Audit_Log`, KPI report |
| Unreadable or manipulated invoice | `LOW_CONFIDENCE` and `EXTRACTION_FAILED` handling, manual field verification | `Invoice_Log` |
| System outage | Pause batch and manual fallback | Daily log, `Audit_Log` |
| Unapproved rule changes | Written approval and benchmark rerun | SOP and `architecture.md` version history |

---

## 15. Records and data handling

| Record | Location | Retention |
|---|---|---|
| Invoice log | `Invoice_Log` | Per Finance retention policy |
| Reviewer decisions | `Audit_Log` (do not edit or delete rows) | Per Finance retention policy |
| Exception notes and callbacks | `Exceptions` tab | Per Finance retention policy |
| Daily batch log | Daily log sheet | Per Finance retention policy |

Do not share invoice or bank data outside the people and systems named in this SOP. API keys stay in the credential store and are never written into workflows or shared files.

---

## 16. Performance indicators (reviewed weekly)

| KPI | Purpose |
|---|---|
| Touchless rate (share auto-approved) | Efficiency |
| Exception rate by reason code | Where problems originate |
| SLA compliance for `REVIEW` and `ESCALATE` | Responsiveness |
| Average time to resolve exceptions | Workload |
| Sample error rate on auto-approved invoices | Whether the system is missing errors |
| Reviewer override rate (approvals of flagged invoices) | Whether rules are too strict |

---

## 17. Training and competence

Before approving invoices alone, a reviewer should:

1. Read this SOP and `exception_playbook.md`.
2. Work through a set of practice invoices from the synthetic benchmark, including at least one case of each reason code.
3. Be signed off by the Finance Manager.

Reviewers repeat the practice after any change to rules, weights, thresholds or reason codes.

---

## 18. Version history and approval

| Version | Date | Change | Author | Approved by |
|---|---|---|---|---|
| 1.0 | December 2026 | Initial SOP | Aayush Shukla | *N/A – Prototype* |
