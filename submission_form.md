# Kestrel Home routing — submission responses

## What did you build, and what business outcome does it move? State the number and the money.

I built a local seven-team service-request router: a TF-IDF word/character model, a single-record API, and an employee screen that gives a recommendation, message clues, alternatives, and policy-review warnings. It runs without a paid inference API. `predictions.csv` contains one prediction for each of the 2,178 supplied unlabelled requests.

The model reached **95.97% exact agreement** with historical initial-queue labels on a chronological holdout, above the requested 90% agreement bar. The potential direct commercial outcome is avoiding the **₹3.2 lakh/year** vendor licence, or ₹26,667/month, if a shadow trial establishes that replacement is safe. Model/API inference costs **₹0/month**; infrastructure, monitoring, and human support have not been priced, so that is not a total-run-cost or net-savings claim.

There is a material reason not to book those savings yet: first and final teams differ on **22.83%** of historical requests. Transfers alone cost an estimated ₹11.90 lakh over the 15-month log at ₹305 each (₹9.52 lakh annualized), but those costs are not all attributable to the initial router or recoverable by this model. I recommend a two-week shadow run before cancelling or switching off the bot.

## What score do you expect `predictions.csv` to get on the hidden outcomes, on which metric, and why that metric? Say how you estimated it.

**Point estimate: 95% exact accuracy**, with a reasonable expectation range of roughly 94–97%. Accuracy is the primary metric because the requested outcome is one exact team name per row and the client's stated bar is percentage agreement with the historical labels. Macro F1 is a useful secondary check against the largest classes dominating the result.

I estimated this from a chronological holdout: trained on 9,384 requests created before 1 May 2026 and evaluated on the next 1,438 requests through 30 June 2026. Exact accuracy was 95.97% (1,380 correct; 58 errors), with 95.75% macro F1. The holdout and blind set are both CRM records, and the blind period follows the training period. This is one two-month sample, not a guarantee. Crucially, the hidden labels are outcomes of the old bot's initial queue, not independently verified correct destinations.

## How do you know it works? Sample size, how you checked, error rate, and the kind of case it gets wrong.

I used a time-ordered rather than random split to avoid validating on earlier or mixed-period requests: 9,384 fit rows and 1,438 later CRM validation rows. The model was checked against the exact normalized `team_label`. On this holdout it made **58 errors out of 1,438 (4.03%)**. At the UI's 70% model-score threshold, 62 cases (4.31%) were flagged for review; 36 of the remaining 1,376 still disagreed with the old bot. The score is not calibrated.

I also checked per-team precision/recall, the 10,822-row resolution log, submission IDs/order/team names, and exercised the API and UI with tests. `python -m pytest -q` passes 5 tests. `predictions.csv` has 2,178 rows in sample order, the exact `request_id,team` columns, and only the seven allowed names.

Typical weak cases are overlapping intents or misleading repeated words. Actual holdout errors include repair requests phrased as “payment done,” fault reports bundled with a filter-change reminder, and multi-intent messages mixing a warranty question with a spare-part request. Some replacement requests also mention a scheduled installation or an accessory. These short messages can make the strongest text cue point to the wrong queue. On the full resolution log the first and final teams differ in 22.83% of requests. A mismatch to the old queue is not necessarily a model mistake about the right destination, and a match is not proof of correctness.

## Did you change, narrow, or push back on the client's ask? What, when, and why.

Yes. At the start I treated `team_label` as the requested scoring target because Tanmay confirmed it records the vendor bot's initial queue. I did **not** substitute `final_team`: doing so would answer a different scoring question. I did, however, push back on the email's premise that 90% label match alone proves the vendor bot can safely be switched off. The resolution log shows substantial later transfers, so a high match to the initial queue can preserve existing misroutes.

I kept the blind-set predictions faithful to the stated label target. Separately, the employee service makes narrow written-policy adjustments for clear faults or installation requests misclassified as Billing, shows the model's original route, and requires human confirmation for adjustments or policy conflicts. I recommend a two-week shadow run measuring final team, transfers, and repeat contacts before cutover.

## What is wrong with what you are handing us? Be specific: bugs, shortcuts, things you know are off.

- The 95.97% is measured against the old bot's initial labels, not adjudicated ground truth. Hidden-set performance and operational routing quality remain unknown.
- Validation is one two-month chronological window with 1,438 rows. It cannot establish future stability or seasonal performance.
- Logistic-regression probabilities are **uncalibrated**. The 70% flag is a triage heuristic based on this holdout, not a probability guarantee.
- The policy checks are narrow text-pattern rules. They can miss paraphrases or trigger on irrelevant context; adjusted recommendations are therefore explicitly flagged for human confirmation. They do not alter `predictions.csv`.
- Explanations identify influential text features and team scope; they are not causal explanations or proof that a route is right.
- The local app has not had a production security, load, privacy-retention, or integration review. It does not persist requests, but production hosting, access control, monitoring, and support still need design and costing.
- ₹0/month refers only to paid model/API inference. It excludes hosting, operations, and any existing Copilot subscription cost.
- The revenue/cost scenarios in the evidence are not savings forecasts: label disagreements are not necessarily misroutes, and logged transfer costs are not all avoidable.

## What did you deliberately leave out, and why that rather than something else?

I left out a paid generative-model API and automatic final-team prediction. The classifier is small, fast, reproducible locally, and already clears the stated label-agreement bar without request data leaving the machine. A paid API would add variable cost without evidence of better routing. Predicting `final_team` would also replace the requested initial-queue target with a different outcome and risk learning the resolution process rather than routing at intake.

I also left out automatic acceptance of policy-adjusted routes, warranty eligibility decisions, CRM integration, and a production deployment. These require operational validation or business rules beyond the supplied labels. The service is a working local demo, not a fully governed production replacement.

## Anything you built or found that nobody asked for?

- A local, no-paid-API endpoint and screen with reasons, competing routes, and human-review flags.
- Transparent policy checks for clear fault and installation-vs-payment conflicts, with the original model route retained for comparison.
- A finding from the resolution log: **22.83%** of requests have different first and final teams; 3,902 transfers imply about ₹11.90 lakh in transfer handling cost over 15 months at the policy rate. This is an investigation lead, not a savings claim.
- A testable evaluation/training script, per-team metrics, and reproducible evidence files.

## Tools, models, and cost disclosure

- **Tools used:** Copilot SDK in VS Code for coding and analysis assistance; Python, pandas, scikit-learn, SciPy, FastAPI, and joblib for the local workflow; Playwright for UI/API checks; FFmpeg and macOS text-to-speech for the narrated screen recording.
- **Model used in the product:** local scikit-learn logistic regression over word and character TF-IDF features. No external model/API is called.
- **Cost:** no task-specific paid inference API or model charges; inference/API cost is ₹0/month. Hosting and human operating costs are unpriced. Existing Copilot subscription costs are not separately attributed to this work.
- **What helped:** local feature-based classification provided a fast reproducible baseline; chronological validation exposed what the agreement number actually measures; browser testing exposed a purifier-fault case that needed an explicit policy review path.
- **What wasted time / was discarded:** a blanket keyword rule that forced fault-sounding messages to Repairs looked sensible but reduced holdout label accuracy from 95.97% to 91.93%, so it was discarded for the scored predictions. A paid generative model was not pursued because no measured benefit justified its cost. A direct `pytest` invocation initially had an import-path issue; `python -m pytest` resolved it.

## Screen recording

The narrated walkthrough is [demo.mp4](./demo.mp4) (2 minutes 12 seconds). The standalone narration is [demo_narration.mp3](./demo_narration.mp3), with its text in [demo_narration.txt](./demo_narration.txt).

## Monday handoff — the three things to know

1. Do not switch off the vendor bot based only on the 95.97% score. It measures agreement with the old bot's initial queue, not verified routing correctness; 22.83% of historical first teams differ from final teams.
2. Run a two-week shadow trial before cutover. Compare suggested first team with agent first route, final team, transfers, and repeat contacts; have the service desk review every low-score or policy-adjusted case.
3. Reproduce and cost the setup before deployment. From this folder, follow `README.md`; `python train_model.py` regenerates the model, evidence, and blind-set `predictions.csv`. Inference uses no paid API, but hosting, monitoring, privacy/access controls, and support are not yet costed or production-reviewed.

## Honest time spent

**3 hours.**
