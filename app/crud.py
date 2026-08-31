from typing import List, Optional, Tuple
from datetime import date
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, func, desc
from app.models import Customer, Product, Invoice, InvoiceItem, Payment, InvoiceStatus, CustomerStatus
from app.schemas import CustomerCreate, CustomerUpdate, ProductCreate, ProductUpdate, InvoiceCreate, InvoiceUpdate, PaymentCreate


# ============================================================================
# Customer CRUD
# ============================================================================

def get_customer(db: Session, customer_id: int) -> Optional[Customer]:
    return db.query(Customer).filter(Customer.id == customer_id).first()


def get_customer_by_email(db: Session, email: str) -> Optional[Customer]:
    return db.query(Customer).filter(Customer.email == email).first()


def get_customers(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    status: Optional[CustomerStatus] = None,
) -> Tuple[List[Customer], int]:
    query = db.query(Customer)
    if search:
        search_fmt = f"%{search}%"
        query = query.filter(
            or_(
                Customer.name.ilike(search_fmt),
                Customer.email.ilike(search_fmt),
                Customer.company.ilike(search_fmt),
                Customer.phone.ilike(search_fmt),
            )
        )
    if status:
        query = query.filter(Customer.status == status)

    total = query.count()
    customers = query.order_by(Customer.name.asc()).offset(skip).limit(limit).all()
    return customers, total


def create_customer(db: Session, customer: CustomerCreate) -> Customer:
    db_customer = Customer(**customer.model_dump())
    db.add(db_customer)
    db.commit()
    db.refresh(db_customer)
    return db_customer


def update_customer(db: Session, customer_id: int, customer_data: CustomerUpdate) -> Optional[Customer]:
    db_customer = get_customer(db, customer_id)
    if not db_customer:
        return None

    update_dict = customer_data.model_dump(exclude_unset=True)
    for field, value in update_dict.items():
        setattr(db_customer, field, value)

    db.commit()
    db.refresh(db_customer)
    return db_customer


def delete_customer(db: Session, customer_id: int) -> bool:
    db_customer = get_customer(db, customer_id)
    if not db_customer:
        return False
    db.delete(db_customer)
    db.commit()
    return True


def get_customer_financial_summary(db: Session, customer_id: int) -> dict:
    invoices = db.query(Invoice).filter(Invoice.customer_id == customer_id).all()
    total_invoiced = sum(inv.total_amount for inv in invoices if inv.status != InvoiceStatus.CANCELLED)
    total_paid = sum(inv.amount_paid for inv in invoices if inv.status != InvoiceStatus.CANCELLED)
    outstanding = max(0.0, total_invoiced - total_paid)
    return {
        "total_invoiced": round(total_invoiced, 2),
        "total_paid": round(total_paid, 2),
        "outstanding_balance": round(outstanding, 2),
        "invoice_count": len(invoices),
    }


# ============================================================================
# Product CRUD
# ============================================================================

def get_product(db: Session, product_id: int) -> Optional[Product]:
    return db.query(Product).filter(Product.id == product_id).first()


def get_product_by_sku(db: Session, sku: str) -> Optional[Product]:
    if not sku:
        return None
    return db.query(Product).filter(Product.sku == sku).first()


def get_products(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
) -> Tuple[List[Product], int]:
    query = db.query(Product)
    if search:
        search_fmt = f"%{search}%"
        query = query.filter(
            or_(
                Product.name.ilike(search_fmt),
                Product.sku.ilike(search_fmt),
                Product.description.ilike(search_fmt),
            )
        )
    if is_active is not None:
        query = query.filter(Product.is_active == is_active)

    total = query.count()
    products = query.order_by(Product.name.asc()).offset(skip).limit(limit).all()
    return products, total


def create_product(db: Session, product: ProductCreate) -> Product:
    db_product = Product(**product.model_dump())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product


def update_product(db: Session, product_id: int, product_data: ProductUpdate) -> Optional[Product]:
    db_product = get_product(db, product_id)
    if not db_product:
        return None

    update_dict = product_data.model_dump(exclude_unset=True)
    for field, value in update_dict.items():
        setattr(db_product, field, value)

    db.commit()
    db.refresh(db_product)
    return db_product


def delete_product(db: Session, product_id: int) -> bool:
    db_product = get_product(db, product_id)
    if not db_product:
        return False
    db.delete(db_product)
    db.commit()
    return True


# ============================================================================
# Invoice CRUD
# ============================================================================

def get_invoice(db: Session, invoice_id: int) -> Optional[Invoice]:
    return (
        db.query(Invoice)
        .options(
            joinedload(Invoice.customer),
            joinedload(Invoice.items),
            joinedload(Invoice.payments),
        )
        .filter(Invoice.id == invoice_id)
        .first()
    )


def get_invoice_by_number(db: Session, invoice_number: str) -> Optional[Invoice]:
    return (
        db.query(Invoice)
        .options(
            joinedload(Invoice.customer),
            joinedload(Invoice.items),
            joinedload(Invoice.payments),
        )
        .filter(Invoice.invoice_number == invoice_number)
        .first()
    )


def get_invoices(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    customer_id: Optional[int] = None,
    status: Optional[InvoiceStatus] = None,
    search: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> Tuple[List[Invoice], int]:
    query = (
        db.query(Invoice)
        .options(
            joinedload(Invoice.customer),
            joinedload(Invoice.items),
            joinedload(Invoice.payments),
        )
    )

    if customer_id:
        query = query.filter(Invoice.customer_id == customer_id)
    if status:
        query = query.filter(Invoice.status == status)
    if start_date:
        query = query.filter(Invoice.issue_date >= start_date)
    if end_date:
        query = query.filter(Invoice.issue_date <= end_date)
    if search:
        search_fmt = f"%{search}%"
        query = query.join(Invoice.customer).filter(
            or_(
                Invoice.invoice_number.ilike(search_fmt),
                Customer.name.ilike(search_fmt),
                Customer.company.ilike(search_fmt),
            )
        )

    total = query.count()
    invoices = query.order_by(desc(Invoice.issue_date), desc(Invoice.id)).offset(skip).limit(limit).all()
    return invoices, total


def create_invoice(
    db: Session,
    invoice_data: InvoiceCreate,
    invoice_number: str,
    subtotal: float,
    tax_amount: float,
    total_amount: float,
) -> Invoice:
    db_invoice = Invoice(
        invoice_number=invoice_number,
        customer_id=invoice_data.customer_id,
        issue_date=invoice_data.issue_date,
        due_date=invoice_data.due_date,
        status=invoice_data.status,
        currency=invoice_data.currency,
        discount_amount=invoice_data.discount_amount,
        notes=invoice_data.notes,
        terms=invoice_data.terms,
        subtotal=subtotal,
        tax_amount=tax_amount,
        total_amount=total_amount,
        amount_paid=0.0,
    )
    db.add(db_invoice)
    db.flush()

    for item_data in invoice_data.items:
        item_subtotal = round(item_data.quantity * item_data.unit_price, 2)
        item_tax = round(item_subtotal * (item_data.tax_rate / 100.0), 2)
        item_total = round(item_subtotal + item_tax, 2)

        db_item = InvoiceItem(
            invoice_id=db_invoice.id,
            product_id=item_data.product_id,
            description=item_data.description,
            quantity=item_data.quantity,
            unit_price=item_data.unit_price,
            tax_rate=item_data.tax_rate,
            tax_amount=item_tax,
            subtotal=item_subtotal,
            total=item_total,
        )
        db.add(db_item)

    db.commit()
    db.refresh(db_invoice)
    return db_invoice


def update_invoice(
    db: Session,
    invoice_id: int,
    invoice_data: InvoiceUpdate,
    subtotal: Optional[float] = None,
    tax_amount: Optional[float] = None,
    total_amount: Optional[float] = None,
) -> Optional[Invoice]:
    db_invoice = get_invoice(db, invoice_id)
    if not db_invoice:
        return None

    update_dict = invoice_data.model_dump(exclude_unset=True, exclude={"items"})
    for field, value in update_dict.items():
        setattr(db_invoice, field, value)

    if invoice_data.items is not None:
        # Replace items
        db.query(InvoiceItem).filter(InvoiceItem.invoice_id == invoice_id).delete()
        for item_data in invoice_data.items:
            item_subtotal = round(item_data.quantity * item_data.unit_price, 2)
            item_tax = round(item_subtotal * (item_data.tax_rate / 100.0), 2)
            item_total = round(item_subtotal + item_tax, 2)

            db_item = InvoiceItem(
                invoice_id=db_invoice.id,
                product_id=item_data.product_id,
                description=item_data.description,
                quantity=item_data.quantity,
                unit_price=item_data.unit_price,
                tax_rate=item_data.tax_rate,
                tax_amount=item_tax,
                subtotal=item_subtotal,
                total=item_total,
            )
            db.add(db_item)

    if subtotal is not None:
        db_invoice.subtotal = subtotal
    if tax_amount is not None:
        db_invoice.tax_amount = tax_amount
    if total_amount is not None:
        db_invoice.total_amount = total_amount

    # Recalculate status based on payment if total changed
    if db_invoice.amount_paid >= db_invoice.total_amount and db_invoice.total_amount > 0:
        db_invoice.status = InvoiceStatus.PAID
    elif db_invoice.amount_paid > 0:
        db_invoice.status = InvoiceStatus.PARTIALLY_PAID

    db.commit()
    db.refresh(db_invoice)
    return db_invoice


def delete_invoice(db: Session, invoice_id: int) -> bool:
    db_invoice = get_invoice(db, invoice_id)
    if not db_invoice:
        return False
    db.delete(db_invoice)
    db.commit()
    return True


def update_invoice_status(db: Session, invoice_id: int, status: InvoiceStatus) -> Optional[Invoice]:
    db_invoice = get_invoice(db, invoice_id)
    if not db_invoice:
        return None
    db_invoice.status = status
    db.commit()
    db.refresh(db_invoice)
    return db_invoice


# ============================================================================
# Payment CRUD
# ============================================================================

def get_payment(db: Session, payment_id: int) -> Optional[Payment]:
    return (
        db.query(Payment)
        .options(joinedload(Payment.invoice))
        .filter(Payment.id == payment_id)
        .first()
    )


def get_payments(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    invoice_id: Optional[int] = None,
) -> Tuple[List[Payment], int]:
    query = db.query(Payment).options(joinedload(Payment.invoice).joinedload(Invoice.customer))
    if invoice_id:
        query = query.filter(Payment.invoice_id == invoice_id)

    total = query.count()
    payments = query.order_by(desc(Payment.payment_date), desc(Payment.id)).offset(skip).limit(limit).all()
    return payments, total


def create_payment(db: Session, payment: PaymentCreate) -> Payment:
    db_payment = Payment(**payment.model_dump())
    db.add(db_payment)
    db.flush()

    # Update invoice amount_paid and status
    invoice = get_invoice(db, payment.invoice_id)
    if invoice:
        total_payments = db.query(func.coalesce(func.sum(Payment.amount), 0.0)).filter(Payment.invoice_id == invoice.id).scalar()
        invoice.amount_paid = float(total_payments)
        if invoice.amount_paid >= invoice.total_amount:
            invoice.status = InvoiceStatus.PAID
        elif invoice.amount_paid > 0:
            invoice.status = InvoiceStatus.PARTIALLY_PAID

    db.commit()
    db.refresh(db_payment)
    return db_payment


def delete_payment(db: Session, payment_id: int) -> bool:
    payment = get_payment(db, payment_id)
    if not payment:
        return False

    invoice_id = payment.invoice_id
    db.delete(payment)
    db.flush()

    invoice = get_invoice(db, invoice_id)
    if invoice:
        total_payments = db.query(func.coalesce(func.sum(Payment.amount), 0.0)).filter(Payment.invoice_id == invoice.id).scalar()
        invoice.amount_paid = float(total_payments)
        if invoice.amount_paid >= invoice.total_amount and invoice.total_amount > 0:
            invoice.status = InvoiceStatus.PAID
        elif invoice.amount_paid > 0:
            invoice.status = InvoiceStatus.PARTIALLY_PAID
        else:
            invoice.status = InvoiceStatus.SENT if invoice.status in [InvoiceStatus.PAID, InvoiceStatus.PARTIALLY_PAID] else invoice.status

    db.commit()
    return True
