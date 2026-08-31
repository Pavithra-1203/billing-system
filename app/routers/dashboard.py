import os
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.services import get_dashboard_analytics

router = APIRouter(tags=["Dashboard"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
def dashboard_view(request: Request, db: Session = Depends(get_db)):
    """Render the main financial and operations dashboard."""
    stats = get_dashboard_analytics(db)
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "stats": stats,
            "active_tab": "dashboard",
            "currency_symbol": os.getenv("CURRENCY_SYMBOL", "$"),
            "company_name": os.getenv("COMPANY_NAME", "Billing System"),
        },
    )


@router.get("/api/v1/dashboard/stats")
def get_dashboard_stats_api(db: Session = Depends(get_db)):
    """Get dashboard KPI metrics and monthly financial charts as JSON."""
    return get_dashboard_analytics(db)
