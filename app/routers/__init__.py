from app.routers.dashboard import router as dashboard_router
from app.routers.customers import router as customers_router
from app.routers.products import router as products_router
from app.routers.invoices import router as invoices_router
from app.routers.payments import router as payments_router

__all__ = [
    "dashboard_router",
    "customers_router",
    "products_router",
    "invoices_router",
    "payments_router",
]
