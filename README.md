# ⚡ Modern Billing & Invoicing System

A production-ready, full-featured Billing and Invoicing management system built with **FastAPI**, **SQLAlchemy**, **Pydantic v2**, and modern server-rendered **Jinja2** templates.

![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-009688.svg?style=flat&logo=FastAPI&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB.svg?style=flat&logo=python&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0+-red.svg?style=flat)
![License](https://img.shields.io/badge/License-MIT-blue.svg)

---

## 🌟 Key Features

- 📊 **Executive Financial Dashboard**: Real-time KPI cards for Revenue, Total Invoiced, Outstanding Balances, and Overdue tracking with visual monthly revenue charts.
- 👥 **Customer Relationship Management**: Directory of clients, company metadata, contact information, tax identification, and lifetime invoice records.
- 📦 **Products & Services Catalog**: Predefined pricing, default tax rates, and SKUs with one-click selection during invoice creation.
- 📄 **Interactive Invoice Builder**: Dynamic line item management, automatic subtotal, tax and discount computations, and automatic sequence generation (`INV-YYYYMM-0001`).
- 🖨 **Printable & PDF-Ready Invoices**: Clean, client-facing invoice view ready for printing or exporting to PDF with company branding and payment instructions.
- 💳 **Payment Lifecycle & Allocation**: Record multi-method payments (Bank Transfer, Credit Card, Cash, etc.) with automatic invoice status updates (`DRAFT` → `SENT` → `PARTIALLY_PAID` → `PAID` / `OVERDUE`).
- ⚡ **Dual Interface (Web UI + REST API)**: Full web UI dashboard alongside Swagger/OpenAPI documentation at `/docs`.

---

## 📁 Directory Structure

```
billing-system/
│
├── app/
│   ├── __init__.py
│   ├── main.py             # FastAPI entrypoint, middleware, static/template mounting
│   ├── database.py         # Database engine, sessionmaker, and Base ORM
│   ├── models.py           # Customer, Product, Invoice, InvoiceItem, Payment models
│   ├── schemas.py          # Pydantic request/response schemas
│   ├── crud.py             # Database CRUD functions
│   ├── services.py         # Number generation, calculations, overdue checker, analytics
│   ├── routers/            # Route handlers (UI views & API endpoints)
│   │   ├── __init__.py
│   │   ├── dashboard.py    # Dashboard metrics & analytics
│   │   ├── customers.py    # Customer management
│   │   ├── products.py     # Product & service catalog
│   │   ├── invoices.py     # Invoice builder & printable invoice
│   │   └── payments.py     # Payment transactions ledger
│   ├── templates/          # Jinja2 HTML templates
│   │   ├── base.html
│   │   ├── dashboard.html
│   │   ├── customers/
│   │   ├── products/
│   │   ├── invoices/
│   │   └── payments/
│   └── static/             # Static assets
│       ├── css/style.css   # Dark fintech theme & print styles
│       └── js/main.js      # Dynamic item row manager, totals calculator, modals
│
├── tests/                  # Automated pytest test suite
│   ├── __init__.py
│   ├── conftest.py         # In-memory SQLite & TestClient fixtures
│   ├── test_customers.py
│   ├── test_products.py
│   ├── test_invoices.py
│   └── test_payments.py
│
├── .env                    # Local environment variables
├── .env.example            # Sample configuration
├── .gitignore              # Ignored files (venv, db, caches)
├── requirements.txt        # Project dependencies
└── README.md               # Documentation
```

---

## 🚀 Quickstart Guide

### 1. Prerequisites
- Python 3.10+
- `venv` module

### 2. Setup Environment & Install Dependencies

```bash
# Clone or navigate to the repository
cd billing-system

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` (or customize `.env` directly):

```bash
cp .env.example .env
```

Key environment configurations:
```ini
APP_NAME=Billing System
DATABASE_URL=sqlite:///./billing.db
COMPANY_NAME=Apex Dynamics Ltd.
COMPANY_EMAIL=billing@apexdynamics.com
CURRENCY_SYMBOL=$
DEFAULT_TAX_RATE=10.0
```

### 4. Run the Application

```bash
# Start the Uvicorn development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- 🌐 **Web Dashboard**: [http://localhost:8000](http://localhost:8000)
- 📚 **Swagger API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- 📖 **ReDoc API Docs**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## 🧪 Running Automated Tests

Run the complete test suite with `pytest`:

```bash
venv/bin/pytest -v
```

---

## 📡 REST API Overview

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/dashboard/stats` | Retrieve financial summary & KPIs |
| `GET` | `/api/v1/customers/` | List all customers (with search & status filters) |
| `POST` | `/api/v1/customers/` | Create a new customer |
| `GET` | `/api/v1/customers/{id}` | Get customer profile and financial summary |
| `PUT` | `/api/v1/customers/{id}` | Update customer details |
| `DELETE` | `/api/v1/customers/{id}` | Delete a customer |
| `GET` | `/api/v1/products/` | List products & services |
| `POST` | `/api/v1/products/` | Create product/service |
| `GET` | `/api/v1/invoices/` | List invoices with status & date filters |
| `POST` | `/api/v1/invoices/` | Create invoice with itemized lines |
| `GET` | `/api/v1/invoices/{id}` | Get detailed invoice with line items |
| `PUT` | `/api/v1/invoices/{id}` | Update invoice & recalculate |
| `PATCH` | `/api/v1/invoices/{id}/status` | Update invoice status |
| `POST` | `/api/v1/payments/` | Record payment transaction |
| `GET` | `/api/v1/payments/` | List payment transactions |

---

## 📄 License
MIT License
