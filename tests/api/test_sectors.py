from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_get_all_sectors():
    response = client.get("/api/v1/sectors")
    assert response.status_code == 200
    sectors = response.json()
    assert isinstance(sectors, list)
    assert len(sectors) in [10, 11]  # Support 10 or 11 depending on data snapshot