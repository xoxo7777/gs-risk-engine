"""
Monte Carlo simulation engine using Geometric Brownian Motion (GBM).

GBM model: S_T = S_0 * exp((mu - 0.5 * sigma^2) * T + sigma * sqrt(T) * Z)
where Z ~ N(0, 1)

This models log-normal asset price dynamics, the foundation of Black-Scholes.
"""

from typing import List, Dict, Any

import numpy as np

from src.config import settings


def run_simulations(
    positions: List[Dict[str, Any]],
    num_sims: int,
    horizon_days: int,
) -> np.ndarray:
    """
    Run Monte Carlo GBM simulations for a portfolio of positions.

    Each position is evolved independently using GBM. Total portfolio P&L
    is the sum of individual position P&Ls.

    For correlated simulations across positions, see correlation_model.py.

    Args:
        positions:     list of position dicts with keys:
                         - current_price (float): S_0
                         - quantity (float): number of units (negative = short)
                         - volatility (float, optional): annual vol, default 0.20
                         - drift (float, optional): annual drift, default 0.07
        num_sims:      number of Monte Carlo paths to simulate
        horizon_days:  risk horizon in trading days

    Returns:
        np.ndarray of shape (num_sims,) containing portfolio P&L for each path.
        Negative values represent losses.
    """
    T = horizon_days / settings.trading_days_per_year  # convert to years

    pnl = np.zeros(num_sims)

    for pos in positions:
        S0 = float(pos["current_price"])
        sigma = float(pos.get("volatility", settings.default_annual_volatility))
        mu = float(pos.get("drift", settings.default_annual_drift))
        quantity = float(pos["quantity"])

        # Simulate terminal prices using GBM
        Z = np.random.standard_normal(num_sims)
        S_T = S0 * np.exp((mu - 0.5 * sigma**2) * T + sigma * np.sqrt(T) * Z)

        # Position P&L: (terminal price - initial price) * quantity
        position_pnl = (S_T - S0) * quantity
        pnl += position_pnl

    return pnl


def run_correlated_simulations(
    positions: List[Dict[str, Any]],
    num_sims: int,
    horizon_days: int,
    correlation_matrix: np.ndarray,
) -> np.ndarray:
    """
    Run Monte Carlo simulations with correlated asset returns.

    Uses Cholesky decomposition to generate correlated standard normal variates.

    Args:
        positions:           list of position dicts (see run_simulations)
        num_sims:            number of simulation paths
        horizon_days:        risk horizon in trading days
        correlation_matrix:  n x n correlation matrix for the positions

    Returns:
        np.ndarray of shape (num_sims,) containing correlated portfolio P&L.
    """
    from src.simulation.correlation_model import CorrelationModel

    T = horizon_days / settings.trading_days_per_year
    n = len(positions)

    # Build volatility vector
    vols = np.array([float(p.get("volatility", settings.default_annual_volatility)) for p in positions])

    # Build covariance matrix from correlation and vols
    cov_model = CorrelationModel(correlation_matrix, vols)
    correlated_Z = cov_model.generate_correlated_returns(num_sims)  # shape (num_sims, n)

    pnl = np.zeros(num_sims)

    for i, pos in enumerate(positions):
        S0 = float(pos["current_price"])
        sigma = float(pos.get("volatility", settings.default_annual_volatility))
        mu = float(pos.get("drift", settings.default_annual_drift))
        quantity = float(pos["quantity"])

        Z_i = correlated_Z[:, i]
        S_T = S0 * np.exp((mu - 0.5 * sigma**2) * T + sigma * np.sqrt(T) * Z_i)
        pnl += (S_T - S0) * quantity

    return pnl
