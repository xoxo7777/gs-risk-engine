"""
Tests for the implied volatility solver.

4 tests:
1. Recovers input sigma within 1e-4 tolerance for ATM call
2. Handles deep ITM and deep OTM options correctly
3. Converges within reasonable iterations (no exception raised)
4. Raises ImpliedVolConvergenceError (or ValueError) when given an impossible price
"""

import numpy as np
import pytest

from src.black_scholes.pricer import bs_price
from src.black_scholes.implied_vol import implied_vol, ImpliedVolConvergenceError


# Standard parameters
S = 100.0
K = 100.0
T = 0.25
r = 0.05


class TestImpliedVol:

    def test_recovers_input_sigma_atm_call(self):
        """
        For an ATM call, implied_vol(bs_price(sigma)) should recover sigma within 1e-4.
        """
        true_sigma = 0.25
        market_price = bs_price(S=S, K=K, T=T, r=r, sigma=true_sigma, option_type="call")

        recovered = implied_vol(
            market_price=market_price,
            S=S, K=K, T=T, r=r,
            option_type="call",
        )

        assert abs(recovered - true_sigma) < 1e-4, (
            f"Recovered sigma {recovered:.6f} should be within 1e-4 of {true_sigma}"
        )

    def test_handles_deep_itm_and_otm(self):
        """
        Implied vol should recover correctly for deep ITM (S >> K) and deep OTM (S << K).
        Tolerance is relaxed to 1e-3 for extreme moneyness due to low vega.
        """
        true_sigma = 0.30

        # Deep ITM call: S = 200, K = 100
        itm_price = bs_price(S=200.0, K=100.0, T=T, r=r, sigma=true_sigma, option_type="call")
        itm_vol = implied_vol(
            market_price=itm_price, S=200.0, K=100.0, T=T, r=r, option_type="call"
        )
        assert abs(itm_vol - true_sigma) < 1e-3, (
            f"Deep ITM: recovered {itm_vol:.6f}, expected {true_sigma}"
        )

        # Deep OTM call: S = 100, K = 200
        otm_price = bs_price(S=100.0, K=200.0, T=T, r=r, sigma=true_sigma, option_type="call")
        if otm_price > 1e-6:  # only test if price is numerically meaningful
            otm_vol = implied_vol(
                market_price=otm_price, S=100.0, K=200.0, T=T, r=r, option_type="call"
            )
            assert abs(otm_vol - true_sigma) < 1e-3, (
                f"Deep OTM: recovered {otm_vol:.6f}, expected {true_sigma}"
            )

    def test_converges_in_reasonable_iterations(self):
        """
        The solver should converge without raising an exception for standard inputs.
        Tests multiple sigma values across the vol smile range.
        """
        test_sigmas = [0.05, 0.10, 0.20, 0.30, 0.50, 0.80]

        for sigma in test_sigmas:
            market_price = bs_price(S=S, K=K, T=T, r=r, sigma=sigma, option_type="call")
            try:
                recovered = implied_vol(
                    market_price=market_price,
                    S=S, K=K, T=T, r=r,
                    option_type="call",
                )
                assert abs(recovered - sigma) < 1e-4, (
                    f"sigma={sigma}: recovered={recovered:.6f}, diff={abs(recovered - sigma):.2e}"
                )
            except ImpliedVolConvergenceError as e:
                pytest.fail(f"Solver failed to converge for sigma={sigma}: {e}")

    def test_raises_on_impossible_price(self):
        """
        The solver should raise ValueError (below intrinsic) or
        ImpliedVolConvergenceError for prices that are impossible
        (e.g. higher than spot price for a call).
        """
        # Price higher than the spot (impossible for any finite vol call)
        impossible_price = S + 1.0  # $101 call on $100 stock — impossible

        with pytest.raises((ValueError, ImpliedVolConvergenceError)):
            implied_vol(
                market_price=impossible_price,
                S=S, K=K, T=T, r=r,
                option_type="call",
            )
