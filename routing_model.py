from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.sparse import hstack
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression


TEAM_ALIASES = {
    "Installs & Demo": "Installations",
    "Filters & Consumables": "Consumables",
}
METADATA_COLUMNS = ("channel", "product_family", "warranty_status", "source")
TEXT_COLUMNS = ("request_text", "product_family", "channel", "warranty_status", "source")
REVIEW_THRESHOLD = 0.70
FAULT_CUES = re.compile(
    r"\b(?:leak(?:s|ing)?|not working|stopped working|not turning on|"
    r"does not work|gone blank|error code|making (?:a )?(?:loud )?noise|"
    r"tripping (?:the )?mcb|smoke|burning smell|overheating|broken)\b",
    re.IGNORECASE,
)
WARRANTY_CASE_CUES = re.compile(
    r"\b(?:warranty|shield)\b.{0,35}\b(?:claim|coverage|register|status)\b|"
    r"\b(?:claim|coverage|register|status)\b.{0,35}\b(?:warranty|shield)\b",
    re.IGNORECASE,
)
INSTALLATION_CUES = re.compile(
    r"\b(?:installation|install|installing|wall.?mount(?:ing)?|demo)\b",
    re.IGNORECASE,
)
PAYMENT_ISSUE_CUES = re.compile(
    r"\b(?:invoice|gst|double charge|charged twice|refund|emi conversion|coupon)\b",
    re.IGNORECASE,
)


def canonical_team(value: str) -> str:
    return TEAM_ALIASES.get(value, value)


def training_text(frame: pd.DataFrame) -> list[str]:
    return (
        frame.loc[:, TEXT_COLUMNS]
        .fillna("")
        .astype(str)
        .agg(" ".join, axis=1)
        .tolist()
    )


def metadata_records(frame: pd.DataFrame) -> list[dict[str, str]]:
    metadata = frame.loc[:, METADATA_COLUMNS].fillna("").astype(str)
    return metadata.to_dict(orient="records")


def new_model_components() -> dict[str, Any]:
    return {
        "word_vectorizer": TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=2,
            max_features=60_000,
            sublinear_tf=True,
            strip_accents="unicode",
        ),
        "char_vectorizer": TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            min_df=2,
            max_features=70_000,
            sublinear_tf=True,
            strip_accents="unicode",
        ),
        "metadata_vectorizer": DictVectorizer(),
    }


def fit_model(frame: pd.DataFrame) -> dict[str, Any]:
    components = new_model_components()
    text = training_text(frame)
    metadata = metadata_records(frame)
    features = hstack(
        [
            components["word_vectorizer"].fit_transform(text),
            components["char_vectorizer"].fit_transform(text),
            components["metadata_vectorizer"].fit_transform(metadata),
        ]
    ).tocsr()
    labels = frame["team_label"].map(canonical_team)
    classifier = LogisticRegression(C=10, max_iter=2_000)
    classifier.fit(features, labels)
    components["classifier"] = classifier
    components["classes"] = classifier.classes_.tolist()
    return components


def transform_records(model: dict[str, Any], frame: pd.DataFrame):
    text = training_text(frame)
    metadata = metadata_records(frame)
    return hstack(
        [
            model["word_vectorizer"].transform(text),
            model["char_vectorizer"].transform(text),
            model["metadata_vectorizer"].transform(metadata),
        ]
    ).tocsr()


def explain_prediction(
    model: dict[str, Any],
    record: dict[str, Any],
    features,
    class_index: int,
    team_handles: dict[str, str],
) -> list[str]:
    word_vectorizer = model["word_vectorizer"]
    word_count = len(word_vectorizer.get_feature_names_out())
    word_features = features[:, :word_count]
    weights = model["classifier"].coef_[class_index, :word_count]
    contributions = word_features.multiply(weights).toarray().ravel()
    names = word_vectorizer.get_feature_names_out()

    cues: list[str] = []
    for index in np.argsort(contributions)[::-1]:
        cue = str(names[index]).strip()
        if contributions[index] <= 0 or len(cue) < 3 or not cue.isascii():
            continue
        if cue not in cues:
            cues.append(cue)
        if len(cues) == 3:
            break

    reasons = []
    if cues:
        reasons.append(
            "Message clues with the strongest influence: "
            + ", ".join(f"“{cue}”" for cue in cues)
            + "."
        )
    context = (
        f"Request context: {record['product_family']}; "
        f"{record['channel']} channel; {record['warranty_status'].replace('_', ' ')}."
    )
    reasons.append(context)

    team = model["classes"][class_index]
    scope = team_handles.get(team)
    if scope:
        reasons.append(f"Team scope: {scope}")
    return reasons


def apply_policy_guardrail(
    record: dict[str, Any], model_team: str
) -> tuple[str, str | None]:
    text = str(record["request_text"])
    if model_team != "Repairs" and FAULT_CUES.search(text):
        if WARRANTY_CASE_CUES.search(text):
            return model_team, (
                "Possible fault and warranty-claim intent conflict: the policy separates "
                "technician repairs from warranty claim and coverage requests. Please review."
            )
        return "Repairs", (
            "Policy adjustment: the message reports a product fault, which the routing "
            "policy assigns to Repairs. Confirm before routing."
        )

    if (
        model_team == "Billing"
        and INSTALLATION_CUES.search(text)
        and not PAYMENT_ISSUE_CUES.search(text)
    ):
        return "Installations", (
            "Policy adjustment: payment is mentioned with an installation request, but "
            "there is no stated payment problem. The policy routes installation work to "
            "Installations, not Billing. Confirm before routing."
        )
    return model_team, None


def predict_record(
    model: dict[str, Any],
    record: dict[str, Any],
    team_handles: dict[str, str],
) -> dict[str, Any]:
    frame = pd.DataFrame([{key: record[key] for key in TEXT_COLUMNS}])
    features = transform_records(model, frame)
    probabilities = model["classifier"].predict_proba(features)[0]
    order = np.argsort(probabilities)[::-1]
    model_index = int(order[0])
    model_team = model["classes"][model_index]
    team, policy_note = apply_policy_guardrail(record, model_team)
    class_index = model["classes"].index(team)
    confidence = float(probabilities[class_index])
    alternatives = [
        {
            "team": model["classes"][int(index)],
            "confidence": float(probabilities[index]),
        }
        for index in order
        if model["classes"][int(index)] != team
    ]
    alternatives = alternatives[:2]
    reasons = explain_prediction(
        model, record, features, model_index, {} if policy_note else team_handles
    )
    if policy_note:
        reasons.append(policy_note)
        reasons.append(f"Team scope: {team_handles.get(team, '')}")
    return {
        "request_id": record.get("request_id"),
        "team": team,
        "model_team": model_team,
        "policy_adjusted": policy_note is not None and team != model_team,
        "confidence": confidence,
        "model_confidence": float(probabilities[model_index]),
        "confidence_is_calibrated": False,
        "review_recommended": confidence < REVIEW_THRESHOLD or policy_note is not None,
        "policy_review_required": policy_note is not None,
        "reasons": reasons,
        "alternatives": alternatives,
    }


def load_team_handles(path: Path) -> dict[str, str]:
    teams = pd.read_csv(path).fillna("")
    return {
        canonical_team(row["team"]): row["handles"]
        for _, row in teams.iterrows()
    }
