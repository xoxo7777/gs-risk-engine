"""
Response schemas for the Monte Carlo service API.
"""

from typing import Dict, Optional
from pydantic import BaseModel, Field


class SimulationResponse(BaseModel):
    """Response for the /simulate endpoint containing risk metrics."""

    var95: float = Field(..., description="Value at Risk at 95% confidence (positive = loss)")
    var99: float = Field(..., description="Value at Risk at 99% confidence (positive = loss)")
    es95: float = Field(..., description="Expected Shortfall at 95% confidence (positive = loss)")
    es99: float = Field(..., description="Expected Shortfall at 99% confidence (positive = loss)")
    pnl_percentiles: Dict[str, float] = Field(
        ...,
        description="P&L distribution percentiles (keys are percentile strings like '5', '50', '95')",
    )
    num_simulations: int = Field(..., description="Actual number of simulations run")
    horizon_days: int = Field(..., description="Risk horizon used in the simulation")


class GreeksResponse(BaseModel):
    """Response for the /greeks endpoint."""

    delta: float = Field(..., description="Delta: dV/dS, rate of change w.r.t. underlying price")
    gamma: float = Field(..., description="Gamma: d²V/dS², rate of change of delta")
    vega: float = Field(..., description="Vega: dV/dσ per 1% vol move")
    theta: float = Field(..., description="Theta: dV/dt per calendar day")
    rho: float = Field(..., description="Rho: dV/dr per 1% rate move")


class HealthResponse(BaseModel):
    """Response for the /health endpoint."""

    status: str = Field(..., description="Service status: 'UP' or 'DOWN'")
    service: str = Field(..., description="Service name")
    version: str = Field(..., description="Service version")
