"""
Tests for the Monte Carlo GBM simulation engine.

6 tests:
1. Simulation output shape is (num_sims,)
2. Mean PnL is near 0 when drift=0 for a single position
3. VaR95 < VaR99 (higher confidence = larger loss)
4. ES > VaR at the same confidence level
5. Long position with positive drift has positive mean PnL
6. Short position inverts the PnL sign
"""

import numpy as np
import pytest

from src.simulation.monte_carlo import run_simulations
from src.simulation.var_calculator import compute_var, compute_es


# Seed for reproducibility across all tests
RNG_SEED = 42


def make_position(
    symbol="AAPL",
    current_price=100.0,
    quantity=100.0,
    volatility=0.20,
    drift=0.0,
):
    return {
        "position_id": f"pos-{symbol}",
        "symbol": symbol,
        "instrument_type": "EQUITY",
        "quantity": quantity,
        "current_price": current_price,
        "notional": current_price * abs(quantity),
        "volatility": volatility,
        "drift": drift,
    }


class TestMonteCarloSimulation:

    def test_simulation_shape_correct(self):
        """Output array must have shape (num_sims,)."""
        np.random.seed(RNG_SEED)
        num_sims = 5000
        positions = [make_position()]
        pnl = run_simulations(positions, num_sims=num_sims, horizon_days=1)

        assert pnl.shape == (num_sims,), f"Expected shape ({num_sims},), got {pnl.shape}"
        assert pnl.dtype in (np.float64, np.float32)

    def test_mean_pnl_near_zero_for_zero_drift(self):
        """
        With drift=0, the expected value of GBM P&L is approx 0.
        Over 100k sims, the absolute mean should be < 2% of notional.
        """
        np.random.seed(RNG_SEED)
        num_sims = 100_000
        S0 = 100.0
        qty = 1.0
        positions = [make_position(current_price=S0, quantity=qty, drift=0.0, volatility=0.20)]
        pnl = run_simulations(positions, num_sims=num_sims, horizon_days=1)

        mean_pnl = np.mean(pnl)
        # For 1-day horizon, drift contribution is tiny; allow ±2 dollars on a $100 stock
        assert abs(mean_pnl) < 2.0, (
            f"Mean PnL with zero drift should be near 0, got {mean_pnl:.4f}"
        )

    def test_var95_less_than_var99(self):
        """VaR at 99% must be >= VaR at 95% (more conservative at higher confidence)."""
        np.random.seed(RNG_SEED)
        positions = [make_position(volatility=0.20, drift=0.0)]
        pnl = run_simulations(positions, num_sims=50_000, horizon_days=1)

        var95 = compute_var(pnl, 0.95)
        var99 = compute_var(pnl, 0.99)

        assert var99 >= var95, (
            f"VaR99 ({var99:.4f}) should be >= VaR95 ({var95:.4f})"
        )

    def test_es_greater_than_var_at_same_confidence(self):
        """Expected Shortfall must be >= VaR at the same confidence level."""
        np.random.seed(RNG_SEED)
        positions = [make_position(volatility=0.20, drift=0.0)]
        pnl = run_simulations(positions, num_sims=50_000, horizon_days=1)

        var95 = compute_var(pnl, 0.95)
        es95 = compute_es(pnl, 0.95)

        assert es95 >= var95, (
            f"ES95 ({es95:.4f}) should be >= VaR95 ({var95:.4f})"
        )

    def test_long_position_positive_drift_positive_mean_pnl(self):
        """
        Long position with strong positive drift (50% annual) should have
        positive mean P&L over a 21-day horizon.
        """
        np.random.seed(RNG_SEED)
        positions = [
            make_position(
                current_price=100.0,
                quantity=1000.0,  # long 1000 shares
                volatility=0.20,
                drift=0.50,  # 50% annual drift
            )
        ]
        pnl = run_simulations(positions, num_sims=50_000, horizon_days=21)

        mean_pnl = np.mean(pnl)
        assert mean_pnl > 0, (
            f"Long position with positive drift should have positive mean PnL, got {mean_pnl:.4f}"
        )

    def test_short_position_inverts_pnl(self):
        """
        Short position (-N) should produce the opposite PnL sign distribution
        compared to a long position (+N) with the same magnitude.
        Using the same random seed, long mean PnL should be ~= -short mean PnL.
        """
        num_sims = 50_000
        horizon = 5

        np.random.seed(RNG_SEED)
        long_pos = [make_position(current_price=100.0, quantity=100.0, drift=0.10)]
        long_pnl = run_simulations(long_pos, num_sims=num_sims, horizon_days=horizon)

        np.random.seed(RNG_SEED)
        short_pos = [make_position(current_price=100.0, quantity=-100.0, drift=0.10)]
        short_pnl = run_simulations(short_pos, num_sims=num_sims, horizon_days=horizon)

        long_mean = np.mean(long_pnl)
        short_mean = np.mean(short_pnl)

        # They should be negatives of each other
        assert abs(long_mean + short_mean) < 1e-6, (
            f"Long mean ({long_mean:.6f}) + short mean ({short_mean:.6f}) "
            f"should be ~0, got {long_mean + short_mean:.8f}"
        )
