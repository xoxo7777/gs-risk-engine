"""
GET /greeks — Compute Black-Scholes Greeks for an option.
"""

import logging
from fastapi import APIRouter, Query, HTTPException
from typing import Literal

from src.schemas.responses import GreeksResponse
from src.black_scholes.pricer import bs_greeks

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/greeks",
    response_model=GreeksResponse,
    summary="Compute Black-Scholes Greeks",
    description=(
        "Returns Delta, Gamma, Vega, Theta, and Rho for a European option "
        "using the Black-Scholes model. Vega is per 1% vol move, "
        "Theta is per calendar day, Rho is per 1% rate move."
    ),
)
def get_greeks(
    S: float = Query(..., gt=0, description="Underlying spot price"),
    K: float = Query(..., gt=0, description="Strike price"),
    T: float = Query(..., gt=0, description="Time to expiry in years"),
    r: float = Query(..., description="Risk-free rate as decimal (e.g. 0.05 for 5%)"),
    sigma: float = Query(..., gt=0, description="Implied volatility as decimal (e.g. 0.20 for 20%)"),
    type: str = Query(default="call", description="Option type: 'call' or 'put'"),
) -> GreeksResponse:
    """
    Compute Black-Scholes Greeks for a European option.

    Example: GET /greeks?S=100&K=100&T=0.25&r=0.05&sigma=0.20&type=call
    """
    option_type = type.lower()
    if option_type not in ("call", "put"):
        raise HTTPException(
            status_code=422,
            detail=f"'type' must be 'call' or 'put', got '{type}'",
        )

    logger.info(
        "Greeks request: S=%.2f K=%.2f T=%.4f r=%.4f sigma=%.4f type=%s",
        S, K, T, r, sigma, option_type,
    )

    try:
        greeks = bs_greeks(S=S, K=K, T=T, r=r, sigma=sigma, option_type=option_type)

        return GreeksResponse(
            delta=greeks["delta"],
            gamma=greeks["gamma"],
            vega=greeks["vega"],
            theta=greeks["theta"],
            rho=greeks["rho"],
        )

    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.exception("Greeks computation failed: %s", str(e))
        raise HTTPException(status_code=500, detail=f"Greeks computation error: {str(e)}")
