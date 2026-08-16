"""
Request schemas for the Monte Carlo service API.
"""

from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class PositionRequest(BaseModel):
    """A single financial position included in a simulation request."""

    position_id: str = Field(..., description="Unique identifier for the position")
    symbol: str = Field(..., description="Ticker symbol, e.g. 'AAPL'")
    instrument_type: str = Field(
        default="EQUITY",
        description="Instrument type: EQUITY, OPTION, BOND, FX",
    )
    quantity: float = Field(..., description="Number of units; negative for short positions")
    current_price: float = Field(..., gt=0, description="Current market price per unit")
    notional: float = Field(default=0.0, description="Notional value of the position")
    volatility: float = Field(
        default=0.20,
        gt=0,
        le=10.0,
        description="Annualised volatility as decimal, e.g. 0.20 for 20%",
    )
    drift: float = Field(
        default=0.07,
        description="Annualised expected return as decimal, e.g. 0.07 for 7%",
    )

    @field_validator("instrument_type")
    @classmethod
    def validate_instrument_type(cls, v: str) -> str:
        allowed = {"EQUITY", "OPTION", "BOND", "FX"}
        upper = v.upper()
        if upper not in allowed:
            raise ValueError(f"instrument_type must be one of {allowed}")
        return upper


class SimulationRequest(BaseModel):
    """Request body for the /simulate endpoint."""

    positions: List[PositionRequest] = Field(
        ...,
        min_length=1,
        description="List of positions to include in the simulation",
    )
    num_sims: int = Field(
        default=10000,
        ge=100,
        le=1_000_000,
        description="Number of Monte Carlo paths (100 to 1,000,000)",
    )
    horizon_days: int = Field(
        default=1,
        ge=1,
        le=252,
        description="Risk horizon in trading days (1 to 252)",
    )
