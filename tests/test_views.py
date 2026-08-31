def test_dashboard_view(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "Financial Dashboard" in res.text


def test_customers_view(client):
    res = client.get("/customers")
    assert res.status_code == 200
    assert "Customer Directory" in res.text


def test_products_view(client):
    res = client.get("/products")
    assert res.status_code == 200
    assert "Products & Services Catalog" in res.text


def test_invoices_view(client):
    res = client.get("/invoices")
    assert res.status_code == 200
    assert "Invoices Ledger" in res.text


def test_invoice_create_view(client):
    res = client.get("/invoices/new")
    assert res.status_code == 200
    assert "Invoice Builder" in res.text


def test_payments_view(client):
    res = client.get("/payments")
    assert res.status_code == 200
    assert "Payments & Transactions Ledger" in res.text


def test_invoice_detail_and_print_views(client):
    # Create customer and invoice first
    cust_res = client.post("/api/v1/customers/", json={"name": "Alice Corp", "email": "alice@corp.com"})
    customer_id = cust_res.json()["id"]

    inv_res = client.post("/api/v1/invoices/", json={
        "customer_id": customer_id,
        "issue_date": "2026-08-30",
        "due_date": "2026-09-30",
        "status": "SENT",
        "items": [{"description": "Monthly Retainer", "quantity": 1, "unit_price": 2500, "tax_rate": 10}]
    })
    invoice_id = inv_res.json()["id"]

    # Detail page
    detail_res = client.get(f"/invoices/{invoice_id}")
    assert detail_res.status_code == 200
    assert "Monthly Retainer" in detail_res.text

    # Print page
    print_res = client.get(f"/invoices/{invoice_id}/print")
    assert print_res.status_code == 200
    assert "Monthly Retainer" in print_res.text
    assert "Alice Corp" in print_res.text

    # Customer profile page
    cust_page_res = client.get(f"/customers/{customer_id}")
    assert cust_page_res.status_code == 200
    assert "Alice Corp" in cust_page_res.text
