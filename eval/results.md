# LedgerLens — 200-Invoice Evaluation Results (SYNTHETIC DATA)

## 1. Executive Summary Metrics
- **Total Invoices Evaluated:** 200 (150 Clean incl. 10 within-tolerance rounding, 50 Planted Errors)
- **Touchless Auto-Approve Rate:** 145/200 (**72.5%**)
- **Exception Review Rate (`REVIEW` 20–60):** 50/200 (**25.0%**)
- **Senior Escalation Rate (`ESCALATE` >60):** 5/200 (**2.5%**)
- **Precision:** **90.91%**
- **Recall (Error Catch Rate):** **100.00%**
- **F1 Score:** **95.24%**
- **False-Flag Rate (False Positive Rate):** **3.33%** (5/150 clean invoices)
- **Total Value Protected (Flagged Exceptions):** **INR 548,472.36**
- **Duplicate Overpayments Prevented:** **INR 30,798.00**
- **Total Tokens Logged:** 116,570 tokens across 200 invoices (OpenRouter Free Tier: **INR 0.00 actual spend**)
- **Extraction Breakdown:** Cached LLM: 4 | New Live LLM: 0 | PDF Text-Layer Fallback: 196

## 2. Confusion Matrix (Decision Level)
| | Predicted: FLAG (`REVIEW`/`ESCALATE`) | Predicted: `AUTO_APPROVE` | Total |
| :--- | :---: | :---: | :---: |
| **Actual: Error (`is_error=1`)** | **TP = 50** | **FN = 0** | **50** |
| **Actual: Clean (`is_error=0`)** | **FP = 5** | **TN = 145** | **150** |
| **Total** | **55** | **145** | **200** |

## 3. Per-Error-Type Catch Rate (All 11 Error Classes)
| Error Code | Planted Count | Caught Count | Catch Rate (%) |
| :--- | :---: | :---: | :---: |
| `BANK_CHANGE` | 7 | 7 | **100.0%** |
| `EXACT_DUPLICATE` | 4 | 4 | **100.0%** |
| `INVALID_GSTIN` | 4 | 4 | **100.0%** |
| `MISSING_PO` | 4 | 4 | **100.0%** |
| `NEAR_DUPLICATE` | 4 | 4 | **100.0%** |
| `OVER_CAR_BUDGET` | 3 | 3 | **100.0%** |
| `PRICE_MISMATCH` | 7 | 7 | **100.0%** |
| `QTY_MISMATCH` | 7 | 7 | **100.0%** |
| `UNKNOWN_VENDOR` | 4 | 4 | **100.0%** |
| `WRONG_GST_MATH` | 4 | 4 | **100.0%** |
| `WRONG_GST_SPLIT` | 6 | 6 | **100.0%** |

## 4. Honest Limitations & Edge-Case Analysis
1. **Stateful Ordering Dependency:** Duplicate detection (`EXACT_DUPLICATE`, `NEAR_DUPLICATE`) and cumulative vehicle budget checks (`OVER_CAR_BUDGET`) depend on arrival order. If two duplicate invoices arrive simultaneously in parallel webhook workers before the ledger write completes, a race condition could occur without a database row lock.
2. **Unknown Vendor State-Code Interaction (`INV_0173–0176`):** When an unapproved vendor submits an invoice with a Haryana (`06`) GSTIN against a PO originally raised for an inter-state vendor, both `UNKNOWN_VENDOR` and `WRONG_GST_SPLIT` fire simultaneously, pushing the invoice from `REVIEW` (50) to `ESCALATE` (70). While conservative and safe financially, a production rules engine can suppress secondary tax-split checks when the vendor itself is unknown.
3. **Text-Layer Assumption:** Our PDF extractor reads native PDF text layers. Scanned image-only PDFs or photographed garage bills would require a vision-LLM or OCR pre-pass (`Tesseract` / `AWS Textract`) and would exhibit lower field confidence on handwritten quantities.