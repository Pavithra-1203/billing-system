import os
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import ProductCreate, ProductUpdate, ProductResponse
from app import crud

router = APIRouter(tags=["Products & Services"])
templates = Jinja2Templates(directory="app/templates")


# ============================================================================
# Web UI Views
# ============================================================================

@router.get("/products", response_class=HTMLResponse, include_in_schema=False)
def products_page(
    request: Request,
    search: Optional[str] = None,
    active_only: Optional[bool] = None,
    db: Session = Depends(get_db),
):
    products, total = crud.get_products(db, skip=0, limit=200, search=search, is_active=active_only)
    return templates.TemplateResponse(
        request=request,
        name="products/list.html",
        context={
            "products": products,
            "total": total,
            "search": search or "",
            "active_tab": "products",
            "currency_symbol": os.getenv("CURRENCY_SYMBOL", "$"),
            "company_name": os.getenv("COMPANY_NAME", "Billing System"),
        },
    )


# ============================================================================
# JSON REST API
# ============================================================================

@router.get("/api/v1/products/", response_model=List[ProductResponse])
def list_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
):
    """List all products/services in catalog."""
    products, _ = crud.get_products(db, skip=skip, limit=limit, search=search, is_active=is_active)
    return products


@router.post("/api/v1/products/", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    """Create a new product or service item."""
    if product.sku:
        existing = crud.get_product_by_sku(db, product.sku)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product with SKU '{product.sku}' already exists."
            )
    new_product = crud.create_product(db, product)
    return new_product


@router.get("/api/v1/products/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    """Get single product details."""
    product = crud.get_product(db, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.put("/api/v1/products/{product_id}", response_model=ProductResponse)
def update_product(product_id: int, product_data: ProductUpdate, db: Session = Depends(get_db)):
    """Update existing product details."""
    if product_data.sku:
        existing = crud.get_product_by_sku(db, product_data.sku)
        if existing and existing.id != product_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product with SKU '{product_data.sku}' already exists."
            )
    updated = crud.update_product(db, product_id, product_data)
    if not updated:
        raise HTTPException(status_code=404, detail="Product not found")
    return updated


@router.delete("/api/v1/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    """Delete a product from the catalog."""
    success = crud.delete_product(db, product_id)
    if not success:
        raise HTTPException(status_code=404, detail="Product not found")
    return None
