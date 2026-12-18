"""Mount these routers in Member 1's app/main.py without changing shared core files."""
from fastapi import APIRouter
from app.modules.gig.router import router as gig_router
from app.modules.sourcing.router import router as sourcing_router
from app.modules.licensing.router import router as licensing_router
from app.modules.billing.router import router as billing_router
from app.modules.comms.router import router as comms_router
from app.modules.analytics.router import router as analytics_router
from app.modules.integration.router import router as integration_router
router=APIRouter()
for child in (gig_router,sourcing_router,licensing_router,billing_router,comms_router,analytics_router,integration_router):
    router.include_router(child)
