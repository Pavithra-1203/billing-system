import os
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import PaymentCreate, PaymentResponse
from app import crud

router = APIRouter(tags=["Payments"])
templates = Jinja2Templates(directory="app/templates")


# ============================================================================
# Web UI Views
# ============================================================================

@router.get("/payments", response_class=HTMLResponse, include_in_schema=False)
def payments_page(
    request: Request,
    invoice_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    payments, total = crud.get_payments(db, skip=0, limit=200, invoice_id=invoice_id)
    return templates.TemplateResponse(
        request=request,
        name="payments/list.html",
        context={
            "payments": payments,
            "total": total,
            "invoice_id": invoice_id,
            "active_tab": "payments",
            "currency_symbol": os.getenv("CURRENCY_SYMBOL", "$"),
            "company_name": os.getenv("COMPANY_NAME", "Billing System"),
        },
    )


# ============================================================================
# JSON REST API
# ============================================================================

@router.get("/api/v1/payments/", response_model=List[PaymentResponse])
def list_payments(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    invoice_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    """List payment transactions with optional invoice filtering."""
    payments, _ = crud.get_payments(db, skip=skip, limit=limit, invoice_id=invoice_id)
    return payments


@router.post("/api/v1/payments/", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
def create_payment(payment: PaymentCreate, db: Session = Depends(get_db)):
    """Record a new payment transaction against an invoice."""
    invoice = crud.get_invoice(db, payment.invoice_id)
    if not invoice:
        raise HTTPException(status_code=400, detail="Invalid invoice ID")

    if payment.amount <= 0:
        raise HTTPException(status_code=400, detail="Payment amount must be greater than zero")

    new_payment = crud.create_payment(db, payment)
    return new_payment


@router.get("/api/v1/payments/{payment_id}", response_model=PaymentResponse)
def get_payment(payment_id: int, db: Session = Depends(get_db)):
    """Get details of a payment transaction."""
    payment = crud.get_payment(db, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    return payment


@router.delete("/api/v1/payments/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_payment(payment_id: int, db: Session = Depends(get_db)):
    """Delete/refund a payment and update the associated invoice balance."""
    success = crud.delete_payment(db, payment_id)
    if not success:
        raise HTTPException(status_code=404, detail="Payment not found")
    return None
