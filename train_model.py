from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

from routing_model import canonical_team, fit_model, transform_records


ROOT = Path(__file__).resolve().parent
DEFAULT_TRAIN = ROOT / "08758214-ae0c-4fb9-bd84-85d256f7b48f-train.csv"
DEFAULT_RESOLUTION = ROOT / "3b74ba57-8e89-48c7-becc-f229c8ddbdb4-resolution_log.csv"
DEFAULT_TEAMS = ROOT / "697fb5c8-4f7c-4152-9504-1065b9b4fa60-teams.csv"


def evaluate(frame: pd.DataFrame, resolution_path: Path) -> dict:
    data = frame.copy()
    data["created_at_ist"] = pd.to_datetime(data["created_at_ist"], errors="raise")
    cutoff = pd.Timestamp("2026-05-01")
    fit_rows = data[data["created_at_ist"] < cutoff]
    valid_rows = data[data["created_at_ist"] >= cutoff]
    if fit_rows.empty or valid_rows.empty:
        raise ValueError(f"Chronological validation requires rows on both sides of {cutoff.date()}")

    model = fit_model(fit_rows)
    features = transform_records(model, valid_rows)
    probabilities = model["classifier"].predict_proba(features)
    predicted = model["classifier"].classes_[probabilities.argmax(axis=1)]
    actual = valid_rows["team_label"].map(canonical_team).to_numpy()
    confidence = probabilities.max(axis=1)
    correct = predicted == actual
    report = classification_report(
        actual,
        predicted,
        labels=model["classes"],
        output_dict=True,
        zero_division=0,
    )

    resolution = pd.read_csv(resolution_path).fillna("")
    merged = data[["request_id"]].merge(resolution, on="request_id", validate="one_to_one")
    first = merged["first_team"].map(canonical_team)
    final = merged["final_team"].map(canonical_team)
    transfer_count = pd.to_numeric(merged["transfers"], errors="raise")
    return {
        "validation_cutoff": cutoff.strftime("%Y-%m-%d"),
        "fit_rows": int(len(fit_rows)),
        "validation_rows": int(len(valid_rows)),
        "validation_period_start": str(valid_rows["created_at_ist"].min()),
        "validation_period_end": str(valid_rows["created_at_ist"].max()),
        "accuracy": float(accuracy_score(actual, predicted)),
        "macro_f1": float(f1_score(actual, predicted, average="macro")),
        "errors": int((~correct).sum()),
        "class_report": report,
        "confidence_threshold": 0.70,
        "review_coverage": float((confidence >= 0.70).mean()),
        "accuracy_at_or_above_threshold": (
            float(correct[confidence >= 0.70].mean())
            if (confidence >= 0.70).any()
            else None
        ),
        "review_count": int((confidence < 0.70).sum()),
        "resolution_rows": int(len(merged)),
        "first_final_disagreement_rate": float((first != final).mean()),
        "mean_transfers": float(transfer_count.mean()),
        "transfer_counts": {
            str(int(key)): int(value)
            for key, value in transfer_count.value_counts().sort_index().items()
        },
        "note": (
            "The target is the vendor bot's initial team_label, not the resolution log's "
            "final_team. Confidence is an uncalibrated model probability."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate and train Kestrel's local routing model.")
    parser.add_argument("--train", type=Path, default=DEFAULT_TRAIN)
    parser.add_argument("--resolution", type=Path, default=DEFAULT_RESOLUTION)
    parser.add_argument("--teams", type=Path, default=DEFAULT_TEAMS)
    parser.add_argument("--artifact", type=Path, default=ROOT / "artifacts" / "routing-model.joblib")
    parser.add_argument("--evidence-dir", type=Path, default=ROOT / "evidence")
    parser.add_argument(
        "--predictions",
        type=Path,
        default=ROOT / "a85b92d4-2e95-4877-9628-629f67ec3dcf-test_unlabelled.csv",
    )
    parser.add_argument("--output", type=Path, default=ROOT / "predictions.csv")
    args = parser.parse_args()

    train = pd.read_csv(args.train).fillna("")
    stats = evaluate(train, args.resolution)
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    (args.evidence_dir / "validation_metrics.json").write_text(
        json.dumps(stats, indent=2) + "\n", encoding="utf-8"
    )

    model = fit_model(train)
    model["team_handles"] = {
        canonical_team(row["team"]): row["handles"]
        for _, row in pd.read_csv(args.teams).fillna("").iterrows()
    }
    args.artifact.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, args.artifact)

    requests = pd.read_csv(args.predictions).fillna("")
    features = transform_records(model, requests)
    labels = model["classifier"].predict(features)
    submission = pd.DataFrame({"request_id": requests["request_id"], "team": labels})
    submission.to_csv(args.output, index=False)
    print(
        f"Validation accuracy: {stats['accuracy']:.3%} "
        f"({stats['errors']}/{stats['validation_rows']} errors); "
        f"macro-F1: {stats['macro_f1']:.3%}"
    )
    print(
        f"Trained on {len(train):,} requests; predicted {len(submission):,} requests "
        f"to {args.output}"
    )
    print(f"Model: {args.artifact}")
    print(f"Validation evidence: {args.evidence_dir / 'validation_metrics.json'}")


if __name__ == "__main__":
    main()
