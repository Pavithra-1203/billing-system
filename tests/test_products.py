import pytest

def test_create_product(client):
    payload = {
        "name": "Cloud Infrastructure Setup",
        "sku": "SRV-CLOUD-01",
        "description": "Initial setup of VPC and cluster",
        "unit_price": 500.0,
        "tax_rate": 10.0,
        "unit": "service",
        "is_active": True
    }
    response = client.post("/api/v1/products/", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Cloud Infrastructure Setup"
    assert data["sku"] == "SRV-CLOUD-01"
    assert data["unit_price"] == 500.0


def test_create_product_duplicate_sku(client):
    payload = {
        "name": "Service A",
        "sku": "DUP-SKU-1",
        "unit_price": 100.0,
    }
    res1 = client.post("/api/v1/products/", json=payload)
    assert res1.status_code == 201

    res2 = client.post("/api/v1/products/", json=payload)
    assert res2.status_code == 400
    assert "already exists" in res2.json()["detail"]


def test_list_and_filter_products(client):
    client.post("/api/v1/products/", json={"name": "Alpha Item", "sku": "A1", "unit_price": 50.0})
    client.post("/api/v1/products/", json={"name": "Beta Item", "sku": "B1", "unit_price": 150.0})

    res = client.get("/api/v1/products/?search=Beta")
    assert res.status_code == 200
    assert len(res.json()) == 1
    assert res.json()[0]["name"] == "Beta Item"
