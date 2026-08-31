import pytest

def test_create_customer(client):
    payload = {
        "name": "Acme Innovations",
        "email": "info@acme.com",
        "phone": "+1 (555) 012-3456",
        "company": "Acme Corp",
        "address": "123 Market St",
        "city": "San Francisco",
        "state": "CA",
        "postal_code": "94105",
        "country": "United States",
        "tax_id": "US-1234567",
        "status": "ACTIVE"
    }
    response = client.post("/api/v1/customers/", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Acme Innovations"
    assert data["email"] == "info@acme.com"
    assert data["id"] is not None


def test_create_customer_duplicate_email(client):
    payload = {
        "name": "Customer One",
        "email": "dup@acme.com",
    }
    res1 = client.post("/api/v1/customers/", json=payload)
    assert res1.status_code == 201

    res2 = client.post("/api/v1/customers/", json=payload)
    assert res2.status_code == 400
    assert "already exists" in res2.json()["detail"]


def test_get_customer(client):
    payload = {"name": "Beta LLC", "email": "contact@beta.com"}
    create_res = client.post("/api/v1/customers/", json=payload)
    customer_id = create_res.json()["id"]

    get_res = client.get(f"/api/v1/customers/{customer_id}")
    assert get_res.status_code == 200
    assert get_res.json()["name"] == "Beta LLC"
    assert "outstanding_balance" in get_res.json()


def test_update_customer(client):
    payload = {"name": "Gamma Inc", "email": "gamma@corp.com"}
    create_res = client.post("/api/v1/customers/", json=payload)
    customer_id = create_res.json()["id"]

    update_payload = {"name": "Gamma Solutions Inc", "phone": "+1 800 555 0199"}
    update_res = client.put(f"/api/v1/customers/{customer_id}", json=update_payload)
    assert update_res.status_code == 200
    assert update_res.json()["name"] == "Gamma Solutions Inc"
    assert update_res.json()["phone"] == "+1 800 555 0199"


def test_delete_customer(client):
    payload = {"name": "Delta Corp", "email": "delta@corp.com"}
    create_res = client.post("/api/v1/customers/", json=payload)
    customer_id = create_res.json()["id"]

    del_res = client.delete(f"/api/v1/customers/{customer_id}")
    assert del_res.status_code == 204

    get_res = client.get(f"/api/v1/customers/{customer_id}")
    assert get_res.status_code == 404
