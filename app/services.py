from datetime import date, datetime, timedelta
from typing import List, Tuple, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_
from app.models import Invoice, InvoiceItem, Payment, Customer, InvoiceStatus, CustomerStatus
from app.schemas import InvoiceItemCreate


def generate_invoice_number(db: Session) -> str:
    """Generate sequential invoice number: INV-YYYYMM-XXXX."""
    today = date.today()
    prefix = f"INV-{today.strftime('%Y%m')}-"
    
    # Find highest number for this month
    latest_invoice = (
        db.query(Invoice.invoice_number)
        .filter(Invoice.invoice_number.like(f"{prefix}%"))
        .order_by(desc(Invoice.invoice_number))
        .first()
    )

    if latest_invoice and latest_invoice[0]:
        try:
            last_seq = int(latest_invoice[0].split("-")[-1])
            seq = last_seq + 1
        except ValueError:
            seq = 1
    else:
        seq = 1

    return f"{prefix}{seq:04d}"


def calculate_invoice_totals(
    items: List[InvoiceItemCreate],
    discount_amount: float = 0.0
) -> Tuple[float, float, float]:
    """Calculate subtotal, tax_amount, total_amount from items and discount."""
    subtotal = 0.0
    tax_amount = 0.0

    for item in items:
        item_sub = round(item.quantity * item.unit_price, 2)
        item_tax = round(item_sub * (item.tax_rate / 100.0), 2)
        subtotal += item_sub
        tax_amount += item_tax

    subtotal = round(subtotal, 2)
    tax_amount = round(tax_amount, 2)
    total_amount = max(0.0, round(subtotal + tax_amount - discount_amount, 2))

    return subtotal, tax_amount, total_amount


def check_and_update_overdue_invoices(db: Session) -> int:
    """Mark invoices past due date as OVERDUE if they are still unpaid or partially paid."""
    today = date.today()
    overdue_invoices = (
        db.query(Invoice)
        .filter(
            Invoice.due_date < today,
            Invoice.status.in_([InvoiceStatus.SENT, InvoiceStatus.PARTIALLY_PAID, InvoiceStatus.DRAFT]),
            Invoice.amount_paid < Invoice.total_amount
        )
        .all()
    )

    count = 0
    for inv in overdue_invoices:
        inv.status = InvoiceStatus.OVERDUE
        count += 1

    if count > 0:
        db.commit()
    return count


def get_dashboard_analytics(db: Session) -> Dict[str, Any]:
    """Compute financial summary and KPIs for the dashboard."""
    check_and_update_overdue_invoices(db)

    # Total Revenue (sum of all payments)
    total_revenue = db.query(func.coalesce(func.sum(Payment.amount), 0.0)).scalar() or 0.0

    # Total Invoiced (non-cancelled)
    total_invoiced = (
        db.query(func.coalesce(func.sum(Invoice.total_amount), 0.0))
        .filter(Invoice.status != InvoiceStatus.CANCELLED)
        .scalar()
        or 0.0
    )

    # Total Outstanding
    total_outstanding = max(0.0, total_invoiced - total_revenue)

    # Overdue stats
    overdue_invoices = db.query(Invoice).filter(Invoice.status == InvoiceStatus.OVERDUE).all()
    overdue_count = len(overdue_invoices)
    overdue_amount = sum(inv.balance_due for inv in overdue_invoices)

    # Customers count
    total_customers = db.query(Customer).filter(Customer.status == CustomerStatus.ACTIVE).count()

    # Active invoices (not paid or cancelled)
    active_invoices_count = (
        db.query(Invoice)
        .filter(Invoice.status.in_([InvoiceStatus.DRAFT, InvoiceStatus.SENT, InvoiceStatus.PARTIALLY_PAID, InvoiceStatus.OVERDUE]))
        .count()
    )

    # Recent Invoices
    recent_invoices = (
        db.query(Invoice)
        .order_by(desc(Invoice.created_at))
        .limit(5)
        .all()
    )

    # Recent Payments
    recent_payments = (
        db.query(Payment)
        .order_by(desc(Payment.created_at))
        .limit(5)
        .all()
    )

    # Monthly Trend (Past 6 months)
    monthly_trend = []
    today = date.today()
    for i in range(5, -1, -1):
        # Calculate target month
        # Approximate 30 days per month for start date
        month_date = (today.replace(day=1) - timedelta(days=i * 28)).replace(day=1)
        # Next month start
        if month_date.month == 12:
            next_month = month_date.replace(year=month_date.year + 1, month=1)
        else:
            next_month = month_date.replace(month=month_date.month + 1)

        month_label = month_date.strftime("%b %Y")

        # Invoiced in this month
        inv_month_total = (
            db.query(func.coalesce(func.sum(Invoice.total_amount), 0.0))
            .filter(
                Invoice.issue_date >= month_date,
                Invoice.issue_date < next_month,
                Invoice.status != InvoiceStatus.CANCELLED,
            )
            .scalar()
            or 0.0
        )

        # Paid in this month
        pay_month_total = (
            db.query(func.coalesce(func.sum(Payment.amount), 0.0))
            .filter(
                Payment.payment_date >= month_date,
                Payment.payment_date < next_month,
            )
            .scalar()
            or 0.0
        )

        monthly_trend.append({
            "month": month_label,
            "invoiced": round(float(inv_month_total), 2),
            "revenue": round(float(pay_month_total), 2),
        })

    return {
        "total_revenue": round(float(total_revenue), 2),
        "total_invoiced": round(float(total_invoiced), 2),
        "total_outstanding": round(float(total_outstanding), 2),
        "overdue_amount": round(float(overdue_amount), 2),
        "overdue_invoices_count": overdue_count,
        "total_customers": total_customers,
        "active_invoices_count": active_invoices_count,
        "monthly_trend": monthly_trend,
        "recent_invoices": recent_invoices,
        "recent_payments": recent_payments,
    }
