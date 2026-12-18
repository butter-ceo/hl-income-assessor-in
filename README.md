# Home-Loan Income Assessor (India) — Open Rulebook v1

A small open model (LoRA adapter on Qwen3.5-2B) that assesses Indian home-loan eligibility. Given a borrower profile it picks the income method, appraises monthly income, applies FOIR and LTV, and returns the eligible loan with its working.

Built for the Adaptive Intelligence Challenge using Adaption (Adaptive Data, Blueprint, Visualize, AutoScientist).

- Code, data, rulebook and scoring script: https://github.com/butter-ceo/hl-income-assessor-in
- Hugging Face: https://huggingface.co/butterceo/hl-income-assessor-in
- Kaggle: https://www.kaggle.com/models/butterceo/hl-income-assessor-in

## Results

60 held-out cases (`eval.csv`), never seen in training, scored per field with `score.py`. Both models got the same prompt with no extra instructions.

| Field | Base (Qwen3.5-2B) | Adapted |
|---|---|---|
| Method | 0/60 (0%) | 59/60 (98.3%) |
| Decision | 0/60 (0%) | 59/60 (98.3%) |
| Binding constraint | 0/50 (0%) | 44/50 (88.0%) |
| FOIR | 0/54 (0%) | 44/54 (81.5%) |
| Tenure | 0/51 (0%) | 42/51 (82.4%) |
| LTV | 0/50 (0%) | 40/50 (80.0%) |
| Appraised income (within 2%) | 0/54 (0%) | 42/54 (77.8%) |
| Eligible loan (within 2%) | 0/50 (0%) | 20/50 (40.0%) |
| All fields correct | 0/60 (0%) | 17/60 (28.3%) |

How to read this:

- The base model scores zero because it does not know the rulebook or the output format. It invents its own eligibility tests and never states a method or decision in a form the scorer can read. Its score reflects both gaps, not arithmetic alone.
- The adapted model has learned the rules and the format: method and decision are right in 59 of 60 cases.
- The weak spot is the final loan amount (40%). It depends on a present-value calculation that a 2B model only approximates. Use the model for method, income and decision, and recompute the loan amount in code.

Adaption's own measure, the AutoScientist win rate on this dataset, was 26 for the base model and 74 for the adapted model.

## Training

- Base model: Qwen3.5-2B (the adapter config names `togethercomputer/Qwen3.5-2B`; the evaluation above loaded `Qwen/Qwen3.5-2B`).
- Method: supervised fine-tuning with LoRA (r=32, alpha=64, dropout 0.05), 3 epochs, 75 steps, peak learning rate 1.5e-4, run with Adaption AutoScientist (Tiny).
- Data: 500 rulebook rows plus 500 general-purpose rows added by Adaption to meet its 1,000-row minimum.
- Loss: training 1.40 to 0.57; validation 0.75 to 0.74.

## How Adaption was used

- **Adaptive Data:** uploaded the 500 cases, mapped prompt and completion, and ran the quality evaluation (initial grade 3/10; the grader is tuned for conversational text and these rows are terse and numeric). Adapted the data with Prompt Deduplication and Checklist verification; Adaption reported a 180% quality gain.
- **Blueprint:** one rule set telling the adaptation to follow Open Rulebook v1, keep every figure unchanged and keep the fixed output line order.
- **Visualize:** asked for row counts by Method and Decision. It returned 408 ELIGIBLE, 51 NOT_ELIGIBLE and 41 NOT_ASSESSABLE, which matches the generator.
- **Inspection before training:** compared original and enhanced completions side by side. The enhanced ones had changed margins, FOIR values and the output format, so training used the original completions.
- **AutoScientist (Tiny):** instruction tuning on Qwen3.5-2B with LoRA.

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

## Example

Prompt:

```
Assess home-loan eligibility under Open Rulebook v1.
Applicant: Self-employed, services business, age 37
ITR: 2 years filed. PAT previous year Rs 15,70,000, latest year Rs 11,50,000. Depreciation previous year Rs 50,000, latest year Rs 1,60,000
GST turnover (last 12 months): not available
Rental income: none
Existing EMIs: Rs 0 per month
Property value: Rs 2,70,00,000
Loan requested: Rs 1,59,00,000 for 20 years at 9.0% p.a.
```

Adapted model output (the correct loan amount is Rs 72,70,000; every other line is right):

```
Method: NET_PROFIT
Working: cash profit (PAT + depreciation) fell from Rs 16,20,000 to Rs 13,10,000, so only the latest year is used: Rs 13,10,000 a year = Rs 1,09,166 a month.
Appraised monthly income: Rs 1,09,100
FOIR: 60%
EMI capacity: Rs 65,460 - existing EMIs Rs 0 = Rs 65,460
Tenure: 20 years
Income-based eligibility: Rs 68,30,000
LTV cap: 75% = Rs 2,02,50,000
Eligible loan: Rs 68,30,000
Binding constraint: INCOME
Decision: ELIGIBLE
```

## Reproduce

```
python generate.py                         # rebuilds train.csv and eval.csv
python score.py eval.csv predictions.csv   # predictions.csv columns: id,prediction
```

`hl_eval_base_vs_adapted.ipynb` runs both models on a Kaggle T4 GPU and prints the table above.

## Limits

Advisory only, never a sanction. Real lenders use their own policies, bureau checks and property checks. Loan amounts from this model must be recomputed in code before use.
