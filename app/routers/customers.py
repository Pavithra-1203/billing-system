import os
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import CustomerStatus
from app.schemas import CustomerCreate, CustomerUpdate, CustomerResponse
from app import crud

router = APIRouter(tags=["Customers"])
templates = Jinja2Templates(directory="app/templates")


# ============================================================================
# Web UI Views
# ============================================================================

@router.get("/customers", response_class=HTMLResponse, include_in_schema=False)
def customers_page(
    request: Request,
    search: Optional[str] = None,
    status_filter: Optional[CustomerStatus] = None,
    db: Session = Depends(get_db),
):
    customers, total = crud.get_customers(db, skip=0, limit=200, search=search, status=status_filter)
    # Augment with financial summary
    customer_list = []
    for c in customers:
        fin = crud.get_customer_financial_summary(db, c.id)
        customer_list.append({
            "model": c,
            "financial": fin,
        })

    return templates.TemplateResponse(
        request=request,
        name="customers/list.html",
        context={
            "customers": customer_list,
            "total": total,
            "search": search or "",
            "status_filter": status_filter,
            "active_tab": "customers",
            "currency_symbol": os.getenv("CURRENCY_SYMBOL", "$"),
            "company_name": os.getenv("COMPANY_NAME", "Billing System"),
        },
    )


@router.get("/customers/{customer_id}", response_class=HTMLResponse, include_in_schema=False)
def customer_detail_page(customer_id: int, request: Request, db: Session = Depends(get_db)):
    customer = crud.get_customer(db, customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    fin = crud.get_customer_financial_summary(db, customer_id)
    invoices, _ = crud.get_invoices(db, customer_id=customer_id, limit=50)

    return templates.TemplateResponse(
        request=request,
        name="customers/detail.html",
        context={
            "customer": customer,
            "financial": fin,
            "invoices": invoices,
            "active_tab": "customers",
            "currency_symbol": os.getenv("CURRENCY_SYMBOL", "$"),
            "company_name": os.getenv("COMPANY_NAME", "Billing System"),
        },
    )


# ============================================================================
# JSON REST API
# ============================================================================

@router.get("/api/v1/customers/", response_model=List[CustomerResponse])
def list_customers(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    search: Optional[str] = None,
    status: Optional[CustomerStatus] = None,
    db: Session = Depends(get_db),
):
    """Retrieve all customers with optional search filtering."""
    customers, _ = crud.get_customers(db, skip=skip, limit=limit, search=search, status=status)
    results = []
    for c in customers:
        fin = crud.get_customer_financial_summary(db, c.id)
        resp = CustomerResponse.model_validate(c)
        resp.total_invoiced = fin["total_invoiced"]
        resp.total_paid = fin["total_paid"]
        resp.outstanding_balance = fin["outstanding_balance"]
        results.append(resp)
    return results


@router.post("/api/v1/customers/", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer(customer: CustomerCreate, db: Session = Depends(get_db)):
    """Create a new customer account."""
    existing = crud.get_customer_by_email(db, customer.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Customer with email '{customer.email}' already exists."
        )
    new_customer = crud.create_customer(db, customer)
    return CustomerResponse.model_validate(new_customer)


@router.get("/api/v1/customers/{customer_id}", response_model=CustomerResponse)
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    """Get customer details and financial metrics by ID."""
    customer = crud.get_customer(db, customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    fin = crud.get_customer_financial_summary(db, customer_id)
    resp = CustomerResponse.model_validate(customer)
    resp.total_invoiced = fin["total_invoiced"]
    resp.total_paid = fin["total_paid"]
    resp.outstanding_balance = fin["outstanding_balance"]
    return resp


@router.put("/api/v1/customers/{customer_id}", response_model=CustomerResponse)
def update_customer(customer_id: int, customer_data: CustomerUpdate, db: Session = Depends(get_db)):
    """Update customer information."""
    if customer_data.email:
        existing = crud.get_customer_by_email(db, customer_data.email)
        if existing and existing.id != customer_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Customer with email '{customer_data.email}' already exists."
            )

    updated = crud.update_customer(db, customer_id, customer_data)
    if not updated:
        raise HTTPException(status_code=404, detail="Customer not found")

    fin = crud.get_customer_financial_summary(db, customer_id)
    resp = CustomerResponse.model_validate(updated)
    resp.total_invoiced = fin["total_invoiced"]
    resp.total_paid = fin["total_paid"]
    resp.outstanding_balance = fin["outstanding_balance"]
    return resp


@router.delete("/api/v1/customers/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(customer_id: int, db: Session = Depends(get_db)):
    """Delete a customer and associated records."""
    success = crud.delete_customer(db, customer_id)
    if not success:
        raise HTTPException(status_code=404, detail="Customer not found")
    return None
