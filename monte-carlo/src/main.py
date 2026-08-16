from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config import settings
from src.api.simulate import router as simulate_router
from src.api.greeks import router as greeks_router
from src.api.health import router as health_router

app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description=(
        "Monte Carlo simulation engine for Value at Risk (VaR), "
        "Expected Shortfall (ES/CVaR), and Black-Scholes Greeks computation."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(simulate_router)
app.include_router(greeks_router)
app.include_router(health_router)
