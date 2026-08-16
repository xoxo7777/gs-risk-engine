"""
Tests for VaR and Expected Shortfall calculations.

5 tests:
1. VaR at 95% returns the correct percentile
2. VaR at 99% returns the correct percentile
3. ES is the mean of the tail (outcomes worse than VaR)
4. ES > VaR at the same confidence level (for non-degenerate distributions)
5. All-zero P&L array returns 0 VaR
"""

import numpy as np
import pytest

from src.simulation.var_calculator import compute_var, compute_es, compute_pnl_percentiles


class TestVarCalculator:

    def _make_pnl(self, seed=0):
        """Create a standard PnL array for testing."""
        np.random.seed(seed)
        return np.random.normal(0, 1000, size=100_000)

    def test_var95_correct_percentile(self):
        """
        VaR95 should equal the negative of the 5th percentile of the PnL distribution.
        """
        np.random.seed(42)
        pnl = np.random.normal(0, 1000, size=100_000)

        var95 = compute_var(pnl, 0.95)
        expected = -np.percentile(pnl, 5.0)

        assert abs(var95 - expected) < 1e-9, (
            f"VaR95={var95:.6f} should equal -percentile(pnl, 5)={expected:.6f}"
        )
        assert var95 > 0, "VaR should be positive (represents a loss magnitude)"

    def test_var99_correct_percentile(self):
        """
        VaR99 should equal the negative of the 1st percentile of the PnL distribution.
        """
        np.random.seed(42)
        pnl = np.random.normal(0, 1000, size=100_000)

        var99 = compute_var(pnl, 0.99)
        expected = -np.percentile(pnl, 1.0)

        assert abs(var99 - expected) < 1e-9, (
            f"VaR99={var99:.6f} should equal -percentile(pnl, 1)={expected:.6f}"
        )
        assert var99 > var95 if (var95 := compute_var(pnl, 0.95)) else True

    def test_es_is_mean_of_tail(self):
        """
        ES should be the mean loss of the tail (observations worse than -VaR).
        """
        np.random.seed(42)
        pnl = np.random.normal(0, 1000, size=100_000)

        confidence = 0.95
        var = compute_var(pnl, confidence)
        es = compute_es(pnl, confidence)

        # Manual calculation
        tail = pnl[pnl <= -var]
        expected_es = -tail.mean() if len(tail) > 0 else var

        assert abs(es - expected_es) < 1e-9, (
            f"ES={es:.6f} should equal mean of tail={expected_es:.6f}"
        )

    def test_es_greater_than_var(self):
        """
        ES must be >= VaR at the same confidence level by definition.
        """
        np.random.seed(42)
        pnl = np.random.normal(0, 1000, size=100_000)

        for confidence in [0.90, 0.95, 0.99]:
            var = compute_var(pnl, confidence)
            es = compute_es(pnl, confidence)
            assert es >= var, (
                f"At confidence={confidence}, ES={es:.4f} should be >= VaR={var:.4f}"
            )

    def test_all_zero_pnl_returns_zero_var(self):
        """
        A portfolio with zero P&L (no risk) should return VaR=0 and ES=0.
        """
        pnl = np.zeros(10_000)

        var95 = compute_var(pnl, 0.95)
        es95 = compute_es(pnl, 0.95)

        assert var95 == 0.0, f"Zero PnL VaR95 should be 0, got {var95}"
        assert es95 == 0.0, f"Zero PnL ES95 should be 0, got {es95}"
