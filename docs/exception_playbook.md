# AP Reviewer Exception Playbook: Reason Code Resolution Guide

> **Synthetic data.** This playbook describes how reviewers resolve exceptions in the LedgerLens prototype. Weights, tolerances and approver roles are prototype settings and must be confirmed by Finance before real use.

| | |
|---|---|
| **Document ID** | PB-AP-001 |
| **Version** | 1.1 |
| **Owner** | AP and Refurbishment Operations |
| **Effective date** | December 2026 |
| **Used with** | `docs/SOP.md` (SOP-AP-001), `docs/architecture.md`, `eval/results.md` |
| **Audience** | AP Executives, Finance Manager, Operations Head, Hub Operations Manager |

Every flagged invoice carries one or more deterministic `reason_codes`. A reason code identifies a **condition that needs investigation**, not a verdict. The reviewer checks the evidence, decides, and records the decision.

---

## 1. Decision outcomes

| Decision | Use when | Result |
|---|---|---|
| **Approve** | Every flagged issue is explained and acceptable, with evidence | Invoice proceeds to payment processing (outside LedgerLens) |
| **Reject** | An issue is confirmed and cannot be corrected on this invoice (duplicate, unauthorized spend, unsupported amount) | Invoice is not paid; vendor is told why |
| **Hold / query** | Evidence is missing or verification is in progress | Item stays `PENDING_REVIEW`; owner and next step recorded |

Never approve to "clear the queue". If unsure, hold or escalate.

---

## 2. Quick reference

| Reason code | Weight | Condition | Default action | Escalate to |
|---|---:|---|---|---|
| `EXACT_DUPLICATE` | 60 | Same vendor and same vendor invoice number already logged | Verify original; reject confirmed duplicate | Finance Manager if the original was already paid |
| `NEAR_DUPLICATE` | 60 | Same vendor, amount and normalized invoice number (for example `-A`, `/R1`) | Compare with original; reject unless a separate PO exists | Finance Manager |
| `BANK_CHANGE` | 50 | Bank account or IFSC differs from vendor master | Hold; out-of-band verification | Finance Manager / Operations Head (mandatory approver) |
| `UNKNOWN_VENDOR` | 50 | Vendor GSTIN or name not in master | Hold; vendor onboarding via Procurement | Finance Manager |
| `MISSING_PO` | 40 | PO number not found | Get a valid PO or reject as unauthorized spend | Hub Operations Manager |
| `INVALID_GSTIN` | 30 | GSTIN fails 15-character format validation | Corrected tax invoice from vendor | AP Executive resolves |
| `PRICE_MISMATCH` | 25 | Unit price exceeds PO rate by more than 1% | Credit note or revised invoice | Hub Operations Manager if a PO amendment is claimed |
| `QTY_MISMATCH` | 25 | Billed quantity exceeds received or ordered quantity | Verify receipt; credit note for unsupported quantity | Hub Operations Manager |
| `WRONG_GST_SPLIT` | 20 | CGST+SGST vs IGST treatment is wrong for the transaction | Corrected invoice | AP Executive resolves |
| `WRONG_GST_MATH` | 20 | Tax or total arithmetic is wrong | Corrected invoice | AP Executive resolves |
| `OVER_CAR_BUDGET` | 20 | Cumulative spend on the car exceeds its budget | Budget approval or reject | Hub Operations Manager |
| `LOW_CONFIDENCE` | 15 | Extraction confidence below threshold | Verify fields manually against the PDF | AP Executive resolves |
| `EXTRACTION_FAILED` | 60 | Malformed or unusable AI output after retry | Read PDF, enter fields, reprocess | System Administrator if it repeats |

Weights add up and are capped at 100. Routing: 0 to 19 `AUTO_APPROVE`, 20 to 60 `REVIEW`, 61 to 100 `ESCALATE`. Per SOP-AP-001, an invoice that carries any reason code is not auto-approved.

---

## 3. Standard reviewer procedure

1. Open the invoice record in `Invoice_Log` (or the alert email) and note the `file_id`.
2. List **all** reason codes. Do not stop at the first or highest.
3. Open `Match_View` to see PO, goods receipt and invoice values with their variances.
4. Open the original PDF and compare it with the extracted fields.
5. Follow the section for each reason code below and collect the evidence.
6. Decide: Approve, Reject, or Hold.
7. Record the decision through the Approve or Reject link, with a comment (see §6).
8. Confirm the decision appears in `Audit_Log` with reviewer ID and timestamp.

---

## 4. Reason code procedures

### 4.1 `EXACT_DUPLICATE` (weight 60)

| | |
|---|---|
| **What it means** | The same vendor has already submitted an invoice with the same vendor invoice number. |
| **Why it matters** | Paying twice is a direct cash loss. |
| **Check** | Find the original `file_id` in `Invoice_Log`. Compare amount, date, PO and car registration. Check the original's decision and payment status. Confirm this is a different file and not a reprocessed copy of the same `file_id`. |
| **Reject if** | It is the same bill billed again. Notify the vendor and quote the payment reference of the original. |
| **Approve if** | The original was rejected or never paid, this is the vendor's resubmission, and only one of the two will ever be paid. |
| **Hold if** | You cannot find the original's payment status. |
| **Watch for** | A reprocessed copy of the same file is a system issue, not vendor duplication. Report it to the System Administrator. |

### 4.2 `NEAR_DUPLICATE` (weight 60)

| | |
|---|---|
| **What it means** | Same vendor and amount, with an invoice number that matches the original after normalization (for example a `-A` or `/R1` suffix). |
| **Why it matters** | Vendors sometimes re-bill the same work under a slightly changed number. |
| **Check** | Compare PDF line items, job card dates and PO numbers with the original. |
| **Reject if** | It is the same work billed again, unless a separate PO supports it. |
| **Approve if** | A separate PO and separate job card exist for genuinely distinct work, or it is a revised invoice that replaces a cancelled one and the original will not be paid. |
| **Hold if** | The relationship to the original is unclear. |

### 4.3 `BANK_CHANGE` (weight 50)

| | |
|---|---|
| **What it means** | The invoice's bank account or IFSC differs from the approved vendor master. |
| **Why it matters** | Changing bank details is a classic payment-diversion fraud technique. |
| **Do not** | Pay, or trust any phone number, email or link printed on the invoice or in a message asking for the change. |
| **Check** | Call the vendor's **registered** finance contact (from the vendor master or an earlier verified contact). Ask the vendor to confirm the new account, IFSC and reason for the change. Collect a cancelled cheque. |
| **Approve if** | Verification is complete, the Finance Manager or Operations Head approves the change, and the Vendor Master Owner has updated the `Vendors` tab. Re-run the invoice. |
| **Reject if** | The vendor denies the change or verification fails. Treat as a suspected fraud attempt and escalate (§7). |
| **Record** | Date and time, person contacted, number used, outcome. |

### 4.4 `UNKNOWN_VENDOR` (weight 50)

| | |
|---|---|
| **What it means** | The vendor's GSTIN or name is not in the vendor master. |
| **Why it matters** | Unregistered or unvetted vendors are a fraud and compliance risk. |
| **Check** | Confirm that the vendor is legitimate through the workshop or hub. Look up the GSTIN on the GST portal's taxpayer search. |
| **Hold** | Always hold payment. Send the KYC pack (PAN, GST certificate, cancelled cheque) to Procurement for onboarding approval. |
| **Approve if** | The vendor is onboarded and appears in the vendor master; re-run the invoice. |
| **Reject if** | The vendor cannot be verified or the work is not recognized. |

### 4.5 `MISSING_PO` (weight 40)

| | |
|---|---|
| **What it means** | The invoice's PO number does not exist in the purchase order records. |
| **Why it matters** | Spend without a PO is unauthorized or untraceable. |
| **Check** | Compare the PO number on the PDF with the extracted value (a misread or typo is common). Search the `PO` tab for a near match. |
| **Contact** | Hub Operations Manager for a valid PO reference. |
| **Approve if** | A valid, approved PO is found or issued under policy, and the invoice is re-run against it. |
| **Reject if** | No authorization exists. Treat as unauthorized spend. |

### 4.6 `INVALID_GSTIN` (weight 30)

| | |
|---|---|
| **What it means** | The GSTIN fails the 15-character Indian format validation. |
| **Why it matters** | An invalid GSTIN blocks tax credit and can indicate a fake or mistyped registration. |
| **Check** | First compare with the PDF; the AI may have misread a character. Then verify the GSTIN on the GST portal. |
| **If extraction error** | Correct the field and reprocess. |
| **If the invoice is wrong** | Request a corrected tax invoice. Do not release the GST component until the GSTIN is verified. |

### 4.7 `PRICE_MISMATCH` (weight 25)

| | |
|---|---|
| **What it means** | The invoice unit price exceeds the PO rate by more than 1%. |
| **Why it matters** | Overbilling against agreed rates. |
| **Check** | `Match_View`, `price_variance_pct`, and the PO line. Confirm the variance is not a misread price. |
| **Approve if** | A documented PO amendment or rate change was approved by the Hub Operations Manager. |
| **Otherwise** | Request a credit note or revised invoice at the PO rate. |

### 4.8 `QTY_MISMATCH` (weight 25)

| | |
|---|---|
| **What it means** | Billed quantity exceeds the goods receipt `received_qty` or the PO `ordered_qty`. |
| **Why it matters** | Paying for goods or work not received or not ordered. |
| **Check** | `Match_View`, `qty_variance`. Verify the received quantity with the workshop hub. Check whether the goods receipt was posted late. |
| **If the receipt was missing or late** | Confirm with the hub, update the record, reprocess. |
| **Otherwise** | Request a credit note for the unsupported quantity. Pay only what is supported. |

### 4.9 `WRONG_GST_SPLIT` (weight 20)

| | |
|---|---|
| **What it means** | The invoice uses IGST where CGST+SGST applies, or the reverse. |
| **Why it matters** | Wrong tax treatment affects tax credit and compliance. |
| **Check** | The supplier's state and the place of supply. Also check that the vendor master state is correct, since a master-data error produces false flags. |
| **Action** | Request a corrected invoice with the right split. |

### 4.10 `WRONG_GST_MATH` (weight 20)

| | |
|---|---|
| **What it means** | The tax total deviates from the expected rate calculation (18% in the prototype), or taxable value plus tax does not equal the invoice total. |
| **Why it matters** | Arithmetic errors mean over- or under-payment of tax. |
| **Check** | Recompute from the PDF line items. Compare with the extracted figures; a misread digit is a common cause. |
| **Action** | If the vendor's arithmetic is wrong, request a corrected invoice. If the extraction was wrong, fix the field and reprocess. |
| **Note** | The prototype assumes one standard rate. Items taxed at other rates will need the rate rules updated; do not approve on that basis without checking the HSN/SAC rate. |

### 4.11 `OVER_CAR_BUDGET` (weight 20)

| | |
|---|---|
| **What it means** | Cumulative spend for the car registration, including this invoice, exceeds its refurbishment budget. |
| **Why it matters** | Cost overrun on a vehicle's refurbishment, which erodes margin. |
| **Check** | `Spend_Per_Car` and the car's budget. Check whether earlier invoices were posted to the wrong registration. |
| **Approve if** | The Hub Operations Manager approves the additional exposure in writing. |
| **Reject or hold if** | No approval, or the invoice belongs to a different car. |

### 4.12 `LOW_CONFIDENCE` (weight 15) and `EXTRACTION_FAILED` (weight 60)

| | |
|---|---|
| **What it means** | The AI could not read the invoice reliably (`LOW_CONFIDENCE`), or its output was malformed after a retry (`EXTRACTION_FAILED`). |
| **Why it matters** | Every downstream check depends on the extracted fields. Bad fields give wrong results in either direction. |
| **Check** | Open the PDF beside `Invoice_Log`. Verify every field: vendor, GSTIN, invoice number, date, PO, car registration, quantities, prices, tax, total, bank details. |
| **Action** | Correct the fields and reprocess so the rule checks run on verified data. Never approve an invoice whose fields you have not verified. |
| **Escalate** | To the System Administrator if the same layout fails repeatedly. |

---

## 5. Multiple exceptions on one invoice

Investigate **every** reason code. Do not resolve only the highest-weight one.

| Combination | Score | Status | What it suggests |
|---|---:|---|---|
| `UNKNOWN_VENDOR` + `BANK_CHANGE` | 100 | ESCALATE | Possible impersonation. Do not pay. Escalate immediately. |
| `MISSING_PO` + `PRICE_MISMATCH` | 65 | ESCALATE | Unauthorized spend at an unverified price |
| `EXACT_DUPLICATE` alone | 60 | REVIEW | Still hold payment until the original is checked |
| `PRICE_MISMATCH` + `QTY_MISMATCH` | 50 | REVIEW | Overbilling on rate and quantity |
| `WRONG_GST_SPLIT` + `WRONG_GST_MATH` | 40 | REVIEW | Tax errors; likely a corrected invoice is needed |
| `LOW_CONFIDENCE` alone | 15 | REVIEW (any reason code blocks auto-approve) | Verify fields before relying on any check |

Example: an invoice with both `UNKNOWN_VENDOR` and `WRONG_GST_SPLIT` needs vendor verification **and** tax correction. Fixing one does not clear the other.

---

## 6. Recording the decision

Every decision needs a short comment: the reason code(s), the evidence checked, and the outcome.

| Outcome | Comment example |
|---|---|
| Approve | `PRICE_MISMATCH: 3.2% over PO; PO amendment approved by Hub Ops Manager on 03 Dec (ref attached). Approved.` |
| Reject | `EXACT_DUPLICATE: original file_id F-0412 already paid; payment ref sent to vendor. Rejected.` |
| Hold | `BANK_CHANGE: callback to registered contact pending; cancelled cheque requested. Held.` |

Preserve the original invoice and the verification evidence (emails, call notes, cancelled cheques, KYC pack) with the record. Do not edit or delete `Audit_Log` rows.

---

## 7. Immediate escalation: suspected fraud

Stop, hold payment, and notify the Finance Manager and Operations Head if you see any of these:

- A bank-detail change combined with an unknown vendor, a new contact or pressure to pay urgently
- A vendor name that closely imitates an existing vendor
- Several vendors sharing one bank account
- A vendor who refuses callback verification
- Repeated duplicate submissions from the same vendor

A held invoice is **not** confirmed fraud. Record facts, not accusations.

---

## 8. Control rules

- Never approve an invoice solely because its extracted fields look complete.
- Never bypass a bank-change verification.
- Never use contact details from the invoice to verify the invoice.
- Never treat an invoice held for review as confirmed fraud.
- Resolve every reason code on the invoice, not only the highest.
- Record every human decision in the audit log.

**Final principle:** a reason code marks a condition that needs investigation. The reviewer verifies the evidence and records the decision.

---

## 9. Document control

| Version | Date | Change | Approved by |
|---|---|---|---|
| 1.0 | December 2026 | Initial playbook | N/A – Prototype |
| 1.1 | December 2026 | Added decision definitions, per-code evidence and approve / reject criteria, combination table, comment examples, fraud escalation | N/A – Prototype |

Review after any change to reason codes, weights, thresholds or the vendor onboarding process.

