# Evidence: service routing

## Offline evaluation

**Target:** the original bot's `team_label` (initial queue), not `final_team`. The validation split is chronological: train on 9,384 requests created before 1 May 2026, test on the next 1,438 requests through 30 June 2026. All 1,438 validation rows are from CRM, matching the unlabelled July–September 2026 period.

| Measure | Result |
|---|---:|
| Exact team-label accuracy | **95.97%** (1,380 / 1,438) |
| Errors | 58 / 1,438 (4.03%) |
| Macro F1 | 95.75% |
| Review threshold | 70% model score |
| Requests at/above threshold | 1,376 / 1,438 (95.69%) |
| Accuracy within that group | 97.38% (1,340 / 1,376) |
| Sent for review below threshold | 62 / 1,438 (4.31%) |

Per-team results:

| Team | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Billing | 213 | 96.76% | 98.12% | 97.44% |
| Consumables | 208 | 94.71% | 94.71% | 94.71% |
| Installations | 149 | 93.63% | 98.66% | 96.08% |
| Product Advice | 150 | 95.30% | 94.67% | 94.98% |
| Repairs | 421 | 97.12% | 96.20% | 96.66% |
| Returns & Replacement | 166 | 98.10% | 93.37% | 95.68% |
| Warranty Claims | 131 | 93.98% | 95.42% | 94.70% |

The selected word + character n-gram model scored 95.97% with `C=10` on this holdout; a word-only `C=10` variant scored 94.85%. Threshold coverage is measured on the same holdout and is not an independently calibrated guarantee.

## How often it does not

- On the chronological holdout, **58 of 1,438** requests (4.03%) differ from the bot's label. The largest class-level precision gaps are for Installations and Warranty Claims; their per-class figures are shown above.
- At the 70% review threshold, **62** requests (4.31%) are held for human review. Among the 1,376 not flagged, **36** still disagree with the historical label (2.62%).
- Across all 10,822 resolution records, first and final teams differ on **22.83%** of requests. There are 3,902 transfer events (1,490 requests with one transfer and 1,206 with two), averaging 0.361 transfers per request. This is a material warning: matching the old bot is not the same as routing correctly.

The API returns model clues and alternatives, flags low scores, and makes no service-side decision about warranty eligibility or payment. Do not treat confidence as calibrated. Human review is appropriate when the request is ambiguous, has multiple intents, or conflicts with the team's written scope.

The UI/service applies only narrow written-policy guardrails after the label model: clear product-fault language is adjusted to Repairs; an installation request routed to Billing is adjusted to Installations when no actual payment issue is stated; explicit warranty-claim conflicts are held for review. The raw classifier route is returned as `model_team`, the adjusted recommendation as `team`, and every adjustment/conflict requires human confirmation. These policy checks do not change the scored `predictions.csv`; they are transparent operational safeguards, not additional benchmark accuracy claims.

## Financial evidence and assumptions

The pack contains 10,822 training requests spanning 15 months, about 721 requests/month or 8,658 annualized. At the observed 4.03% label disagreement rate, the validation result annualizes to about 349 disagreements. If (a deliberately conservative scenario) every disagreement incurred both a transfer (₹305) and an extra customer contact (₹260), that would be about **₹1.97 lakh/year**. A classifier disagreement is not necessarily a real misroute, so this is not a forecast or a saving claim.

The observed 3,902 historical transfers cost ₹11.90 lakh at the policy's ₹305 per transfer, or ₹9.52 lakh/year when annualized. That cost is not all preventable by a replacement, and may reflect product, policy or operational issues beyond initial routing. The service has no paid model/API usage; actual hosting and support costs have not been priced.

## Validation and submission checks

- `python -m pytest -q`: tests team alias handling, valid/invalid API inputs, reasons and review flag.
- `train_model.py`: recreates the time split, saved metric JSON, model artifact and predictions.
- `predictions.csv`: 2,178 rows, columns exactly `request_id,team`, row IDs in sample order, no missing values, and all teams in the supplied seven-name list.
- Resolution event timestamps from legacy Zoho are in UTC, but are not used in the chronological split. The split uses `created_at_ist`.

## Limitations

The evaluation tests agreement with a vendor bot, not correctness against an independently adjudicated route. The two-month holdout is one sample and does not establish a stable future error rate. The hidden outcome labels for the July–September blind set are unavailable; its score cannot be verified here. The text model can repeat historical misroutes, especially where customers mention payment as context rather than the actual issue. A shadow run must compare its first-team recommendation with eventual final team, transfers and customer contacts before automatic replacement.
