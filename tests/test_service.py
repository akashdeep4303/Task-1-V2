from fastapi.testclient import TestClient

from app import app
from routing_model import canonical_team


def test_renamed_teams_are_normalized():
    assert canonical_team("Installs & Demo") == "Installations"
    assert canonical_team("Filters & Consumables") == "Consumables"
    assert canonical_team("Repairs") == "Repairs"


def test_prediction_api_returns_team_and_readable_reasons():
    request = {
        "request_id": "DEMO-1",
        "channel": "whatsapp",
        "product_family": "Water Purifier",
        "warranty_status": "in_warranty",
        "request_text": "My purifier is leaking from the bottom and has stopped working.",
        "source": "crm",
    }

    with TestClient(app) as client:
        response = client.post("/api/predict", json=request)

    assert response.status_code == 200
    result = response.json()
    assert result["team"] in {
        "Installations",
        "Repairs",
        "Consumables",
        "Billing",
        "Returns & Replacement",
        "Warranty Claims",
        "Product Advice",
    }
    assert result["request_id"] == "DEMO-1"
    assert 0 <= result["confidence"] <= 1
    assert 0 <= result["model_confidence"] <= 1
    assert result["confidence_is_calibrated"] is False
    assert result["review_recommended"] is (
        result["confidence"] < 0.70 or result["policy_review_required"]
    )
    assert result["reasons"]
    assert all(isinstance(reason, str) and reason for reason in result["reasons"])
    assert len(result["alternatives"]) == 2


def test_policy_guardrail_routes_clear_fault_to_repairs():
    request = {
        "channel": "whatsapp",
        "product_family": "Water Purifier",
        "warranty_status": "in_warranty",
        "request_text": "My purifier is leaking from the bottom and has stopped working.",
        "source": "crm",
    }

    with TestClient(app) as client:
        response = client.post("/api/predict", json=request)

    result = response.json()
    assert response.status_code == 200
    assert result["team"] == "Repairs"
    assert result["policy_adjusted"] is True
    assert result["review_recommended"] is True
    assert any("Policy adjustment" in reason for reason in result["reasons"])


def test_payment_mention_does_not_make_installation_a_billing_case():
    request = {
        "channel": "chat",
        "product_family": "Water Purifier",
        "warranty_status": "in_warranty",
        "request_text": "When will the technician come to install the purifier? I paid via card.",
        "source": "crm",
    }

    with TestClient(app) as client:
        response = client.post("/api/predict", json=request)

    result = response.json()
    assert response.status_code == 200
    assert result["team"] == "Installations"
    assert result["policy_adjusted"] is True
    assert any("not Billing" in reason for reason in result["reasons"])


def test_prediction_api_rejects_invalid_channel():
    request = {
        "channel": "carrier pigeon",
        "product_family": "Water Purifier",
        "warranty_status": "in_warranty",
        "request_text": "Please call me.",
        "source": "crm",
    }

    with TestClient(app) as client:
        response = client.post("/api/predict", json=request)

    assert response.status_code == 422
