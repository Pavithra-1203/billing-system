import pytest
from datetime import date, timedelta

def test_partial_and_full_payment_flow(client):
    # 1. Setup Customer & Invoice
    cust_res = client.post("/api/v1/customers/", json={"name": "Payment Test Co", "email": "pay@test.com"})
    customer_id = cust_res.json()["id"]

    inv_res = client.post("/api/v1/invoices/", json={
        "customer_id": customer_id,
        "issue_date": str(date.today()),
        "due_date": str(date.today() + timedelta(days=30)),
        "status": "SENT",
        "discount_amount": 0.0,
        "items": [
            {"description": "Design System", "quantity": 1.0, "unit_price": 1000.0, "tax_rate": 0.0}
        ]
    })
    invoice_id = inv_res.json()["id"]
    assert inv_res.json()["total_amount"] == 1000.0
    assert inv_res.json()["status"] == "SENT"

    # 2. Record Partial Payment ($400)
    pay1_res = client.post("/api/v1/payments/", json={
        "invoice_id": invoice_id,
        "amount": 400.0,
        "payment_date": str(date.today()),
        "payment_method": "BANK_TRANSFER",
        "reference_number": "WIRE-001"
    })
    assert pay1_res.status_code == 201

    # Check Invoice status -> PARTIALLY_PAID
    inv_check1 = client.get(f"/api/v1/invoices/{invoice_id}").json()
    assert inv_check1["amount_paid"] == 400.0
    assert inv_check1["balance_due"] == 600.0
    assert inv_check1["status"] == "PARTIALLY_PAID"

    # 3. Record Remaining Payment ($600)
    pay2_res = client.post("/api/v1/payments/", json={
        "invoice_id": invoice_id,
        "amount": 600.0,
        "payment_date": str(date.today()),
        "payment_method": "CREDIT_CARD",
        "reference_number": "CC-9941"
    })
    assert pay2_res.status_code == 201

    # Check Invoice status -> PAID
    inv_check2 = client.get(f"/api/v1/invoices/{invoice_id}").json()
    assert inv_check2["amount_paid"] == 1000.0
    assert inv_check2["balance_due"] == 0.0
    assert inv_check2["status"] == "PAID"
    assert len(inv_check2["payments"]) == 2


def test_delete_payment(client):
    cust_res = client.post("/api/v1/customers/", json={"name": "Refund Client", "email": "refund@client.com"})
    customer_id = cust_res.json()["id"]

    inv_res = client.post("/api/v1/invoices/", json={
        "customer_id": customer_id,
        "issue_date": str(date.today()),
        "due_date": str(date.today() + timedelta(days=30)),
        "status": "SENT",
        "discount_amount": 0.0,
        "items": [{"description": "Audit", "quantity": 1.0, "unit_price": 500.0, "tax_rate": 0.0}]
    })
    invoice_id = inv_res.json()["id"]

    pay_res = client.post("/api/v1/payments/", json={
        "invoice_id": invoice_id,
        "amount": 500.0,
        "payment_date": str(date.today()),
        "payment_method": "CASH"
    })
    payment_id = pay_res.json()["id"]

    # Delete Payment
    del_res = client.delete(f"/api/v1/payments/{payment_id}")
    assert del_res.status_code == 204

    # Verify invoice status reverted
    inv_check = client.get(f"/api/v1/invoices/{invoice_id}").json()
    assert inv_check["amount_paid"] == 0.0
    assert inv_check["balance_due"] == 500.0
    assert inv_check["status"] == "SENT"
