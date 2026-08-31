from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from app.models import CustomerStatus, InvoiceStatus, PaymentMethod


# ============================================================================
# Customer Schemas
# ============================================================================

class CustomerBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, json_schema_extra={"example": "Acme Corporation"})
    email: EmailStr = Field(..., json_schema_extra={"example": "contact@acme.com"})
    phone: Optional[str] = Field(None, max_length=50, json_schema_extra={"example": "+1 (555) 123-4567"})
    company: Optional[str] = Field(None, max_length=255, json_schema_extra={"example": "Acme Corp"})
    address: Optional[str] = Field(None, max_length=255, json_schema_extra={"example": "123 Business Ave"})
    city: Optional[str] = Field(None, max_length=100, json_schema_extra={"example": "New York"})
    state: Optional[str] = Field(None, max_length=100, json_schema_extra={"example": "NY"})
    postal_code: Optional[str] = Field(None, max_length=30, json_schema_extra={"example": "10001"})
    country: Optional[str] = Field("United States", max_length=100)
    tax_id: Optional[str] = Field(None, max_length=100, json_schema_extra={"example": "EIN-123456789"})
    status: CustomerStatus = Field(CustomerStatus.ACTIVE)


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    tax_id: Optional[str] = None
    status: Optional[CustomerStatus] = None


class CustomerResponse(CustomerBase):
    id: int
    created_at: datetime
    updated_at: datetime
    total_invoiced: Optional[float] = 0.0
    total_paid: Optional[float] = 0.0
    outstanding_balance: Optional[float] = 0.0

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Product Schemas
# ============================================================================

class ProductBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, json_schema_extra={"example": "Web Development Consulting"})
    sku: Optional[str] = Field(None, max_length=100, json_schema_extra={"example": "SRV-DEV-01"})
    description: Optional[str] = Field(None, json_schema_extra={"example": "Custom web application development per hour"})
    unit_price: float = Field(..., ge=0.0, json_schema_extra={"example": 150.0})
    tax_rate: float = Field(0.0, ge=0.0, le=100.0, json_schema_extra={"example": 10.0})
    unit: str = Field("item", max_length=50, json_schema_extra={"example": "hour"})
    is_active: bool = Field(True)


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    sku: Optional[str] = None
    description: Optional[str] = None
    unit_price: Optional[float] = Field(None, ge=0.0)
    tax_rate: Optional[float] = Field(None, ge=0.0, le=100.0)
    unit: Optional[str] = None
    is_active: Optional[bool] = None


class ProductResponse(ProductBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Invoice Item Schemas
# ============================================================================

class InvoiceItemBase(BaseModel):
    product_id: Optional[int] = None
    description: str = Field(..., min_length=1, max_length=255, json_schema_extra={"example": "Frontend Development"})
    quantity: float = Field(..., gt=0.0, json_schema_extra={"example": 10.0})
    unit_price: float = Field(..., ge=0.0, json_schema_extra={"example": 150.0})
    tax_rate: float = Field(0.0, ge=0.0, le=100.0, json_schema_extra={"example": 10.0})


class InvoiceItemCreate(InvoiceItemBase):
    pass


class InvoiceItemResponse(InvoiceItemBase):
    id: int
    invoice_id: int
    tax_amount: float
    subtotal: float
    total: float

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Payment Schemas
# ============================================================================

class PaymentBase(BaseModel):
    invoice_id: int
    amount: float = Field(..., gt=0.0, json_schema_extra={"example": 500.0})
    payment_date: date = Field(default_factory=date.today)
    payment_method: PaymentMethod = Field(PaymentMethod.BANK_TRANSFER)
    reference_number: Optional[str] = Field(None, max_length=100, json_schema_extra={"example": "TXN-984210"})
    notes: Optional[str] = None


class PaymentCreate(PaymentBase):
    pass


class PaymentResponse(PaymentBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Invoice Schemas
# ============================================================================

class InvoiceBase(BaseModel):
    customer_id: int
    issue_date: date = Field(default_factory=date.today)
    due_date: date
    status: InvoiceStatus = Field(InvoiceStatus.DRAFT)
    currency: str = Field("USD", max_length=10)
    discount_amount: float = Field(0.0, ge=0.0)
    notes: Optional[str] = None
    terms: Optional[str] = None


class InvoiceCreate(InvoiceBase):
    items: List[InvoiceItemCreate] = Field(..., min_length=1)


class InvoiceUpdate(BaseModel):
    customer_id: Optional[int] = None
    issue_date: Optional[date] = None
    due_date: Optional[date] = None
    status: Optional[InvoiceStatus] = None
    discount_amount: Optional[float] = Field(None, ge=0.0)
    notes: Optional[str] = None
    terms: Optional[str] = None
    items: Optional[List[InvoiceItemCreate]] = None


class InvoiceResponse(InvoiceBase):
    id: int
    invoice_number: str
    subtotal: float
    tax_amount: float
    total_amount: float
    amount_paid: float
    balance_due: float
    created_at: datetime
    updated_at: datetime
    customer: Optional[CustomerResponse] = None
    items: List[InvoiceItemResponse] = []
    payments: List[PaymentResponse] = []

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Dashboard & Analytics Schemas
# ============================================================================

class MonthlyRevenueItem(BaseModel):
    month: str  # YYYY-MM
    revenue: float
    invoiced: float


class DashboardStatsResponse(BaseModel):
    total_revenue: float
    total_invoiced: float
    total_outstanding: float
    overdue_amount: float
    overdue_invoices_count: int
    total_customers: int
    active_invoices_count: int
    monthly_trend: List[MonthlyRevenueItem]
    recent_invoices: List[InvoiceResponse]
    recent_payments: List[PaymentResponse]
