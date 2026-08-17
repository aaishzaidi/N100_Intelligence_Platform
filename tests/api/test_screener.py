from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_screener_valid_filter():
    response = client.get("/api/v1/screener?min_roe=15")
    assert response.status_code == 200
    data = response.json()
    assert "results" in data
    for comp in data["results"]:
        assert comp["return_on_equity_pct"] >= 15

def test_screener_invalid_param():
    response = client.get("/api/v1/screener?min_roe=-5000")
    assert response.status_code == 400