import os
from typing import List, Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import InvoiceStatus, PaymentMethod
from app.schemas import InvoiceCreate, InvoiceUpdate, InvoiceResponse
from app import crud, services

router = APIRouter(tags=["Invoices"])
templates = Jinja2Templates(directory="app/templates")


# ============================================================================
# Web UI Views
# ============================================================================

@router.get("/invoices", response_class=HTMLResponse, include_in_schema=False)
def invoices_page(
    request: Request,
    search: Optional[str] = None,
    status_filter: Optional[InvoiceStatus] = None,
    customer_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    services.check_and_update_overdue_invoices(db)
    invoices, total = crud.get_invoices(
        db,
        skip=0,
        limit=200,
        customer_id=customer_id,
        status=status_filter,
        search=search,
    )
    customers, _ = crud.get_customers(db, limit=500)

    return templates.TemplateResponse(
        request=request,
        name="invoices/list.html",
        context={
            "invoices": invoices,
            "total": total,
            "search": search or "",
            "status_filter": status_filter,
            "customer_id": customer_id,
            "customers": customers,
            "active_tab": "invoices",
            "currency_symbol": os.getenv("CURRENCY_SYMBOL", "$"),
            "company_name": os.getenv("COMPANY_NAME", "Billing System"),
        },
    )


@router.get("/invoices/new", response_class=HTMLResponse, include_in_schema=False)
def invoice_create_page(request: Request, customer_id: Optional[int] = None, db: Session = Depends(get_db)):
    customers, _ = crud.get_customers(db, limit=500)
    products, _ = crud.get_products(db, limit=500, is_active=True)
    next_number = services.generate_invoice_number(db)

    return templates.TemplateResponse(
        request=request,
        name="invoices/create.html",
        context={
            "customers": customers,
            "products": products,
            "selected_customer_id": customer_id,
            "next_invoice_number": next_number,
            "today_date": date.today().isoformat(),
            "default_tax_rate": float(os.getenv("DEFAULT_TAX_RATE", 10.0)),
            "active_tab": "invoices",
            "currency_symbol": os.getenv("CURRENCY_SYMBOL", "$"),
            "company_name": os.getenv("COMPANY_NAME", "Billing System"),
        },
    )


@router.get("/invoices/{invoice_id}", response_class=HTMLResponse, include_in_schema=False)
def invoice_detail_page(invoice_id: int, request: Request, db: Session = Depends(get_db)):
    invoice = crud.get_invoice(db, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    payment_methods = list(PaymentMethod)

    return templates.TemplateResponse(
        request=request,
        name="invoices/detail.html",
        context={
            "invoice": invoice,
            "payment_methods": payment_methods,
            "active_tab": "invoices",
            "currency_symbol": os.getenv("CURRENCY_SYMBOL", "$"),
            "company_name": os.getenv("COMPANY_NAME", "Billing System"),
            "company_email": os.getenv("COMPANY_EMAIL", "billing@company.com"),
            "company_phone": os.getenv("COMPANY_PHONE", "+1 (555) 000-0000"),
            "company_address": os.getenv("COMPANY_ADDRESS", "100 Tech Park Blvd, San Francisco, CA"),
            "company_tax_id": os.getenv("COMPANY_TAX_ID", "TAX-00000000"),
        },
    )


@router.get("/invoices/{invoice_id}/print", response_class=HTMLResponse, include_in_schema=False)
def invoice_print_page(invoice_id: int, request: Request, db: Session = Depends(get_db)):
    invoice = crud.get_invoice(db, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    return templates.TemplateResponse(
        request=request,
        name="invoices/print.html",
        context={
            "invoice": invoice,
            "currency_symbol": os.getenv("CURRENCY_SYMBOL", "$"),
            "company_name": os.getenv("COMPANY_NAME", "Apex Dynamics Ltd."),
            "company_email": os.getenv("COMPANY_EMAIL", "billing@apexdynamics.com"),
            "company_phone": os.getenv("COMPANY_PHONE", "+1 (555) 019-2834"),
            "company_address": os.getenv("COMPANY_ADDRESS", "100 Tech Park Blvd, Suite 400, San Francisco, CA 94107"),
            "company_tax_id": os.getenv("COMPANY_TAX_ID", "US-892347102"),
        },
    )


# ============================================================================
# JSON REST API
# ============================================================================

@router.get("/api/v1/invoices/", response_model=List[InvoiceResponse])
def list_invoices(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    customer_id: Optional[int] = None,
    status: Optional[InvoiceStatus] = None,
    search: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    """List invoices with filtering by customer, status, search string, or date range."""
    services.check_and_update_overdue_invoices(db)
    invoices, _ = crud.get_invoices(
        db,
        skip=skip,
        limit=limit,
        customer_id=customer_id,
        status=status,
        search=search,
        start_date=start_date,
        end_date=end_date,
    )
    return invoices


@router.post("/api/v1/invoices/", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
def create_invoice(invoice_data: InvoiceCreate, db: Session = Depends(get_db)):
    """Create a new invoice with itemized entries and computed totals."""
    customer = crud.get_customer(db, invoice_data.customer_id)
    if not customer:
        raise HTTPException(status_code=400, detail="Invalid customer ID")

    invoice_number = services.generate_invoice_number(db)
    subtotal, tax_amount, total_amount = services.calculate_invoice_totals(
        invoice_data.items, invoice_data.discount_amount
    )

    new_invoice = crud.create_invoice(
        db=db,
        invoice_data=invoice_data,
        invoice_number=invoice_number,
        subtotal=subtotal,
        tax_amount=tax_amount,
        total_amount=total_amount,
    )
    return new_invoice


@router.get("/api/v1/invoices/{invoice_id}", response_model=InvoiceResponse)
def get_invoice(invoice_id: int, db: Session = Depends(get_db)):
    """Retrieve full invoice details, line items, and payment history."""
    invoice = crud.get_invoice(db, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice


@router.put("/api/v1/invoices/{invoice_id}", response_model=InvoiceResponse)
def update_invoice(invoice_id: int, invoice_data: InvoiceUpdate, db: Session = Depends(get_db)):
    """Update invoice metadata or line items and recalculate totals."""
    existing = crud.get_invoice(db, invoice_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Invoice not found")

    subtotal, tax_amount, total_amount = None, None, None
    if invoice_data.items is not None:
        discount = invoice_data.discount_amount if invoice_data.discount_amount is not None else existing.discount_amount
        subtotal, tax_amount, total_amount = services.calculate_invoice_totals(invoice_data.items, discount)
    elif invoice_data.discount_amount is not None:
        # Recompute totals using existing items
        items_create = [
            type("ItemObj", (), {
                "quantity": it.quantity,
                "unit_price": it.unit_price,
                "tax_rate": it.tax_rate,
            })()
            for it in existing.items
        ]
        subtotal, tax_amount, total_amount = services.calculate_invoice_totals(items_create, invoice_data.discount_amount)

    updated = crud.update_invoice(
        db=db,
        invoice_id=invoice_id,
        invoice_data=invoice_data,
        subtotal=subtotal,
        tax_amount=tax_amount,
        total_amount=total_amount,
    )
    return updated


@router.patch("/api/v1/invoices/{invoice_id}/status", response_model=InvoiceResponse)
def update_invoice_status(invoice_id: int, status_update: InvoiceStatus, db: Session = Depends(get_db)):
    """Update the status of an invoice (e.g. SENT, CANCELLED)."""
    updated = crud.update_invoice_status(db, invoice_id, status_update)
    if not updated:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return updated


@router.delete("/api/v1/invoices/{invoice_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_invoice(invoice_id: int, db: Session = Depends(get_db)):
    """Delete an invoice."""
    success = crud.delete_invoice(db, invoice_id)
    if not success:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return None
