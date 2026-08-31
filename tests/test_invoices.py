import pytest
from datetime import date, timedelta

def test_create_invoice_calculations(client):
    # 1. Create a customer
    cust_res = client.post("/api/v1/customers/", json={"name": "Tech Innovators", "email": "tech@innovate.com"})
    customer_id = cust_res.json()["id"]

    # 2. Create invoice
    payload = {
        "customer_id": customer_id,
        "issue_date": str(date.today()),
        "due_date": str(date.today() + timedelta(days=30)),
        "status": "SENT",
        "currency": "USD",
        "discount_amount": 50.0,
        "notes": "Thank you!",
        "terms": "Net 30",
        "items": [
            {
                "description": "Backend Development",
                "quantity": 10.0,
                "unit_price": 100.0,  # subtotal = 1000.0, tax = 10% -> 100.0, total = 1100.0
                "tax_rate": 10.0
            },
            {
                "description": "UI Design",
                "quantity": 5.0,
                "unit_price": 80.0,   # subtotal = 400.0, tax = 0% -> 0.0, total = 400.0
                "tax_rate": 0.0
            }
        ]
    }
    response = client.post("/api/v1/invoices/", json=payload)
    assert response.status_code == 201
    data = response.json()

    assert data["subtotal"] == 1400.0
    assert data["tax_amount"] == 100.0
    assert data["discount_amount"] == 50.0
    # Total = 1400 + 100 - 50 = 1450.0
    assert data["total_amount"] == 1450.0
    assert data["balance_due"] == 1450.0
    assert data["amount_paid"] == 0.0
    assert data["invoice_number"].startswith("INV-")
    assert len(data["items"]) == 2


def test_update_invoice_status(client):
    cust_res = client.post("/api/v1/customers/", json={"name": "Client X", "email": "x@client.com"})
    customer_id = cust_res.json()["id"]

    inv_res = client.post("/api/v1/invoices/", json={
        "customer_id": customer_id,
        "issue_date": str(date.today()),
        "due_date": str(date.today() + timedelta(days=15)),
        "status": "DRAFT",
        "discount_amount": 0.0,
        "items": [{"description": "Consulting", "quantity": 1, "unit_price": 200, "tax_rate": 0}]
    })
    invoice_id = inv_res.json()["id"]
    assert inv_res.json()["status"] == "DRAFT"

    patch_res = client.patch(f"/api/v1/invoices/{invoice_id}/status?status_update=SENT")
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "SENT"


def test_delete_invoice(client):
    cust_res = client.post("/api/v1/customers/", json={"name": "Client Y", "email": "y@client.com"})
    customer_id = cust_res.json()["id"]

    inv_res = client.post("/api/v1/invoices/", json={
        "customer_id": customer_id,
        "issue_date": str(date.today()),
        "due_date": str(date.today() + timedelta(days=15)),
        "status": "DRAFT",
        "discount_amount": 0.0,
        "items": [{"description": "Consulting", "quantity": 1, "unit_price": 200, "tax_rate": 0}]
    })
    invoice_id = inv_res.json()["id"]

    del_res = client.delete(f"/api/v1/invoices/{invoice_id}")
    assert del_res.status_code == 204

    get_res = client.get(f"/api/v1/invoices/{invoice_id}")
    assert get_res.status_code == 404
