# Kestrel Home service routing

A local, no-API-key service that recommends one of the seven stable team names for a service request. It uses a TF-IDF word/character model and logistic regression; it does not send requests to an external service or store requests.

## At a glance

| | Result |
|---|---:|
| Chronological holdout agreement with the historical bot's initial team | **95.97%** (1,380 / 1,438) |
| Expected blind-set exact accuracy | **95%** |
| Vendor licence cost at stake | **₹3.2 lakh/year** (₹26,667/month) |
| Paid model/API inference cost | **₹0/month**; hosting and support not yet priced |

**Important:** this score measures agreement with the old bot's initial queue, not independently verified routing correctness. Historical first and final teams differ on 22.83% of requests. Recommendation: run a two-week shadow trial before switching off the vendor bot; do not treat the licence amount as realized savings.

## How routing works

The same trained classifier is used for offline predictions and the live service. The live path adds explicit policy checks and asks an employee to confirm policy adjustments; the scored `predictions.csv` stays aligned to the historical-label task.

```mermaid
flowchart LR
    A[Request text and context] --> B[Word and character TF-IDF]
    B --> C[Local logistic-regression classifier]
    C --> D{Output path}
    D -->|Batch scoring| E[Top team label]
    E --> F[predictions.csv]
    D -->|Employee screen / API| G[Policy guardrails]
    G --> H{Policy adjustment or conflict?}
    H -->|Yes| I[Show model route and policy reason]
    I --> J[Employee confirms]
    H -->|No| K{Model score below 70%?}
    K -->|Yes| L[Flag for human review]
    K -->|No| M[Show recommendation and reasons]
```

Batch predictions reproduce historical `team_label` with renamed teams normalized. The live service can adjust a clear fault to Repairs or an installation request away from Billing, but marks that result for confirmation. A low model score is a review signal, not a calibrated probability.

### Start here

- [Decision memo to Ritu](./memo-to-ritu.md)
- [Evaluation, error patterns, costs and limitations](./evidence.md)
- [Submission responses and Monday handoff](./submission_form.md)
- [`predictions.csv`](./predictions.csv) — one predicted team per blind-set request

## Run the service

The local API and employee screen can be run without a paid AI key. For installation and setup instructions, see [Run locally](#run-locally).

## Run locally

Use Python 3.10 or newer. Keep the supplied data pack in this directory (the CSV filenames below are part of the pack).

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python train_model.py
python app.py
```

Open <http://127.0.0.1:8000>. Training writes the local model to `artifacts/routing-model.joblib` and the blind-set predictions to `predictions.csv`. The model artifact is ignored by Git; regenerate it from the supplied training data on each machine. `predictions.csv` is intentionally not ignored.

To re-run tests:

```bash
python -m pytest -q
```

## API

`POST /api/predict` accepts one request as JSON:

```json
{
  "request_id": "SR-DEMO-1",
  "channel": "whatsapp",
  "product_family": "Water Purifier",
  "warranty_status": "in_warranty",
  "request_text": "The purifier is leaking from the bottom.",
  "source": "crm"
}
```

The response contains the suggested `team`, its score, two alternatives, readable message clues and the team's documented scope. It also returns `model_team` separately: narrow policy checks may adjust a clear fault to Repairs or a paid installation request away from Billing. Any policy adjustment or policy conflict requires human confirmation; scores below 70% are also flagged. Scores are uncalibrated probabilities, not guarantees. Invalid records receive a validation error; if the model has not been trained, the API reports a clear 503 and tells the operator how to proceed.

The API uses the original seven `team` names in `teams.csv`. The two later names in the training export are normalized to their stable names: `Installs & Demo` → `Installations` and `Filters & Consumables` → `Consumables`.

## What the evaluation means

The submission target is `team_label`, which Tanmay confirmed is the vendor bot's **initial queue**. It is not the final resolution team and is not proof that the original route was right. `predictions.csv` reproduces this target for scoring. The screen service layers narrow operations-policy checks on top and requires confirmation for policy adjustments rather than silently presenting the historical queue as unquestioned truth. A chronological holdout (requests created on or after 1 May 2026) is used instead of a random split. See [evidence.md](./evidence.md) and `evidence/validation_metrics.json` for the scores and transfer analysis.

The test period is later than the training period. Its labels are not available in this pack. `predictions.csv` follows the sample's exact two-column shape and original row order.

## Files and data handling

- `train_model.py`, `routing_model.py`: reproducible evaluation, training and prediction.
- `app.py`, `static/index.html`: local API and single-screen user interface.
- `memo-to-ritu.md`: decision and operating recommendation.
- `evidence.md`, `evidence/validation_metrics.json`: evidence and limits.
- `submission_form.md`: completed score estimate, assumptions and AI-use disclosure.
- `predictions.csv`: predictions for all supplied unlabelled requests.

The supplied service data is operationally sensitive. Keep the pack and generated model within the engagement team; do not push them to a public repository. This app makes no external API calls and does not log or persist the request body.
