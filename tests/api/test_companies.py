from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_list_companies():
    response = client.get("/api/v1/companies")
    assert response.status_code == 200
    companies = response.json()
    assert isinstance(companies, list)
    assert len(companies) == 92

def test_single_company_valid():
    response = client.get("/api/v1/companies/TCS")
    assert response.status_code == 200
    data = response.json()
    assert data["profile"]["id"] == "TCS"

def test_single_company_invalid():
    response = client.get("/api/v1/companies/INVALID_TICKER")
    assert response.status_code == 404