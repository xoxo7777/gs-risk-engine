"""
POST /simulate — Run Monte Carlo simulation and return VaR, ES, and P&L percentiles.
"""

import logging
from fastapi import APIRouter, HTTPException

from src.schemas.requests import SimulationRequest
from src.schemas.responses import SimulationResponse
from src.simulation.monte_carlo import run_simulations
from src.simulation.var_calculator import compute_var, compute_es, compute_pnl_percentiles
from src.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/simulate",
    response_model=SimulationResponse,
    summary="Run Monte Carlo risk simulation",
    description=(
        "Runs a Monte Carlo GBM simulation for a portfolio of positions. "
        "Returns VaR and ES at 95% and 99% confidence levels, plus P&L percentiles."
    ),
)
def simulate(request: SimulationRequest) -> SimulationResponse:
    """
    Run Monte Carlo simulation for portfolio risk.

    Each position is simulated independently using GBM:
        S_T = S_0 * exp((mu - 0.5*sigma^2)*T + sigma*sqrt(T)*Z)

    Returns VaR and ES at standard confidence levels.
    """
    logger.info(
        "Simulation request: %d positions, %d sims, %d-day horizon",
        len(request.positions),
        request.num_sims,
        request.horizon_days,
    )

    try:
        # Convert Pydantic models to plain dicts for the simulation engine
        positions_dicts = [pos.model_dump() for pos in request.positions]

        pnl_array = run_simulations(
            positions=positions_dicts,
            num_sims=request.num_sims,
            horizon_days=request.horizon_days,
        )

        var95 = compute_var(pnl_array, 0.95)
        var99 = compute_var(pnl_array, 0.99)
        es95 = compute_es(pnl_array, 0.95)
        es99 = compute_es(pnl_array, 0.99)
        pnl_percentiles = compute_pnl_percentiles(pnl_array)

        logger.info(
            "Simulation complete: VaR95=%.2f VaR99=%.2f ES95=%.2f ES99=%.2f",
            var95, var99, es95, es99,
        )

        return SimulationResponse(
            var95=var95,
            var99=var99,
            es95=es95,
            es99=es99,
            pnl_percentiles=pnl_percentiles,
            num_simulations=request.num_sims,
            horizon_days=request.horizon_days,
        )

    except Exception as e:
        logger.exception("Simulation failed: %s", str(e))
        raise HTTPException(status_code=500, detail=f"Simulation error: {str(e)}")
