# Home-Loan Income Assessor (India) — Open Rulebook v1

A small model adapted to assess Indian home-loan eligibility. Given a borrower profile it picks the income method, appraises monthly income, applies FOIR and LTV, and returns the eligible loan with its working.

Built for the Adaptive Intelligence Challenge using Adaption (Adaptive Data, AutoScientist, Visualize).

## Results (60 held-out cases, `eval.csv`, scored with `score.py`)

| Field | Base model | Adapted model |
|---|---|---|
| Method | TBD | TBD |
| Decision | TBD | TBD |
| Binding constraint | TBD | TBD |
| FOIR | TBD | TBD |
| LTV | TBD | TBD |
| Appraised income (within 2%) | TBD | TBD |
| Eligible loan (within 2%) | TBD | TBD |
| All fields correct | TBD | TBD |

Base model: Qwen/Qwen3.5-2B. Training: LoRA (r=32, alpha=64), 3 epochs, learning rate 5e-5, run with Adaption AutoScientist (Tiny) on 500 rulebook rows plus 500 general-purpose rows added by Adaption for diversity. Training recipe: chosen by AutoScientist (TBD).

## How Adaption was used

- **Adaptive Data:** uploaded the 500 cases, mapped prompt and completion, and ran the quality evaluation (initial grade 3/10; the grader is tuned for conversational text and these rows are terse and numeric). Adapted the data with Prompt Deduplication and Checklist verification; Adaption reported a 180% quality gain.
- **Blueprint:** one rule set telling the adaptation to follow Open Rulebook v1, keep every figure unchanged and keep the fixed output line order.
- **Visualize:** asked for row counts by Method and Decision. It returned 408 ELIGIBLE, 51 NOT_ELIGIBLE and 41 NOT_ASSESSABLE, which matches the generator.
- **Inspection before training:** compared original and enhanced completions side by side. The enhanced ones had changed margins, FOIR values and the output format, so training used the original completions.
- **AutoScientist (Tiny):** instruction tuning on Qwen3.5-2B with LoRA, with 500 general-purpose rows added by Adaption to meet the 1,000-row minimum.

## Open Rulebook v1

An illustrative, generic policy written for this project. It is not any lender's credit policy.

1. **Method**
   - Salaried: net monthly salary + 50% of average monthly variable pay.
   - Doctor, chartered accountant or architect with at least 1 ITR: 50% of latest-year gross receipts, divided by 12 (GROSS_RECEIPTS).
   - Other self-employed with 2 ITRs: cash profit = PAT + depreciation. If the latest year is lower than the previous year, use the latest year; otherwise the 2-year average. Divide by 12 (NET_PROFIT).
   - Otherwise, with 12 months of GST returns: turnover x margin (trader 8%, manufacturer 10%, services 15%; a professional without ITR 15%), divided by 12 (GST_SURROGATE).
   - Otherwise: NOT_ASSESSABLE.
2. **Rent**: add 70% of monthly rent only if documented.
3. **Appraised income**: round down to the nearest Rs 100.
4. **FOIR**: 50% below Rs 50,000; 55% up to Rs 1,00,000; 60% above.
5. **EMI capacity**: income x FOIR minus existing EMIs. Zero or less is NOT_ELIGIBLE.
6. **Tenure**: lowest of requested, 30 years, and years to age 60 (salaried) or 70 (self-employed). Under 5 years is NOT_ELIGIBLE.
7. **Income-based loan**: present value of EMI capacity at the quoted rate and tenure, rounded down to Rs 10,000.
8. **LTV**: 90% up to Rs 30 lakh property value, 80% up to Rs 75 lakh, 75% above.
9. **Eligible loan**: lowest of requested, LTV cap and income-based loan. The lowest one is the binding constraint.

## Data

- `train.csv`: 500 synthetic cases. `eval.csv`: 60 held-out cases with no overlap.
- Every borrower is invented by `generate.py` (fixed seeds). No customer or lender data.

- The data was profiled and adapted in Adaptive Data with a Blueprint. Training used the original completions, because the enhanced completions changed some figures and this task needs exact arithmetic.

## Reproduce

```
python generate.py                         # rebuilds train.csv and eval.csv
python score.py eval.csv predictions.csv   # predictions.csv columns: id,prediction
```

## Limits

Advisory only, never a sanction. Real lenders use their own policies, bureau checks and property checks. Loan arithmetic from a language model should be re-computed in code before use.
