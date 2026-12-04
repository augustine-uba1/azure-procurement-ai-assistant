import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


@pytest.mark.parametrize(
    ("supplier_id", "name", "score", "tier"),
    [(884, "Northbridge Software", 28, "low"), (912, "Westfield Systems", 82, "high")],
)
def test_supplier_risk(supplier_id, name, score, tier):
    response = client.get(f"/suppliers/{supplier_id}/risk-score")
    assert response.status_code == 200
    assert response.json() == {
        "supplier_id": supplier_id,
        "supplier_name": name,
        "risk_score": score,
        "risk_tier": tier,
    }


def test_unknown_supplier():
    response = client.get("/suppliers/999/risk-score")
    assert response.status_code == 404
    assert response.json() == {"detail": "Supplier not found"}


@pytest.mark.parametrize("supplier_id", ["0", "-1", "abc", "1.5"])
def test_invalid_supplier_id(supplier_id):
    assert client.get(f"/suppliers/{supplier_id}/risk-score").status_code == 422


def test_browser_page():
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert 'for="supplier-id"' in response.text
    assert 'value="884"' in response.text
    assert "Look up" in response.text


def test_openapi_and_docs():
    assert client.get("/docs").status_code == 200
    schema = client.get("/openapi.json").json()
    assert "/" not in schema["paths"]
    operation = schema["paths"]["/suppliers/{supplier_id}/risk-score"]["get"]
    assert operation["operationId"] == "get_supplier_risk_score"
    assert {"200", "404", "422"} <= operation["responses"].keys()
    score = schema["components"]["schemas"]["SupplierRisk"]["properties"]["risk_score"]
    assert score["type"] == "integer"
    assert score["minimum"] == 0
    assert score["maximum"] == 100
