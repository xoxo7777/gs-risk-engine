"""
Tests for Black-Scholes pricer (bs_price and bs_greeks).

8 tests:
1. Call price > 0 for ATM option
2. Put price > 0 for ATM option
3. Put-call parity: C - P = S - K*exp(-rT)
4. Deep ITM call delta near 1
5. ATM call delta near 0.5
6. Gamma is positive for both call and put
7. Vega is positive for both call and put
8. Theta is negative for long call (time decay)
"""

import numpy as np
import pytest

from src.black_scholes.pricer import bs_price, bs_greeks


# Standard ATM parameters for most tests
S = 100.0   # spot
K = 100.0   # strike (ATM)
T = 0.25    # 3 months
r = 0.05    # 5% risk-free rate
sigma = 0.20  # 20% volatility


class TestBlackScholesPricer:

    def test_call_price_positive(self):
        """ATM call option must have a strictly positive price."""
        price = bs_price(S=S, K=K, T=T, r=r, sigma=sigma, option_type="call")
        assert price > 0, f"Call price must be positive, got {price}"

    def test_put_price_positive(self):
        """ATM put option must have a strictly positive price."""
        price = bs_price(S=S, K=K, T=T, r=r, sigma=sigma, option_type="put")
        assert price > 0, f"Put price must be positive, got {price}"

    def test_put_call_parity(self):
        """
        Put-call parity: C - P = S - K * exp(-r*T)
        Must hold within floating-point tolerance.
        """
        call = bs_price(S=S, K=K, T=T, r=r, sigma=sigma, option_type="call")
        put = bs_price(S=S, K=K, T=T, r=r, sigma=sigma, option_type="put")
        lhs = call - put
        rhs = S - K * np.exp(-r * T)
        assert abs(lhs - rhs) < 1e-10, (
            f"Put-call parity violated: C-P={lhs:.10f}, S-K*e^(-rT)={rhs:.10f}"
        )

    def test_deep_itm_call_delta_near_one(self):
        """
        Deep in-the-money call (S >> K) has delta very close to 1.
        """
        greeks = bs_greeks(S=200.0, K=100.0, T=T, r=r, sigma=sigma, option_type="call")
        assert greeks["delta"] > 0.99, (
            f"Deep ITM call delta should be near 1, got {greeks['delta']:.6f}"
        )

    def test_atm_call_delta_near_half(self):
        """
        At-the-money call has delta near 0.5 (slightly above due to log-normal skew).
        """
        greeks = bs_greeks(S=S, K=K, T=T, r=r, sigma=sigma, option_type="call")
        assert 0.45 <= greeks["delta"] <= 0.60, (
            f"ATM call delta should be near 0.5, got {greeks['delta']:.6f}"
        )

    def test_gamma_positive_for_call_and_put(self):
        """
        Gamma is always positive for long options (both call and put).
        Gamma is the same for call and put by put-call parity.
        """
        call_greeks = bs_greeks(S=S, K=K, T=T, r=r, sigma=sigma, option_type="call")
        put_greeks = bs_greeks(S=S, K=K, T=T, r=r, sigma=sigma, option_type="put")

        assert call_greeks["gamma"] > 0, (
            f"Call gamma must be positive, got {call_greeks['gamma']}"
        )
        assert put_greeks["gamma"] > 0, (
            f"Put gamma must be positive, got {put_greeks['gamma']}"
        )
        # Gamma is identical for call and put
        assert abs(call_greeks["gamma"] - put_greeks["gamma"]) < 1e-12, (
            "Gamma must be equal for call and put"
        )

    def test_vega_positive_for_call_and_put(self):
        """
        Vega is always positive for long options — higher vol = higher option value.
        """
        call_greeks = bs_greeks(S=S, K=K, T=T, r=r, sigma=sigma, option_type="call")
        put_greeks = bs_greeks(S=S, K=K, T=T, r=r, sigma=sigma, option_type="put")

        assert call_greeks["vega"] > 0, (
            f"Call vega must be positive, got {call_greeks['vega']}"
        )
        assert put_greeks["vega"] > 0, (
            f"Put vega must be positive, got {put_greeks['vega']}"
        )
        # Vega is identical for call and put by put-call parity
        assert abs(call_greeks["vega"] - put_greeks["vega"]) < 1e-12, (
            "Vega must be equal for call and put"
        )

    def test_theta_negative_for_long_call(self):
        """
        Theta (time decay) is negative for long call options —
        option value decreases as time passes (all else equal).
        Theta is expressed per calendar day.
        """
        greeks = bs_greeks(S=S, K=K, T=T, r=r, sigma=sigma, option_type="call")
        assert greeks["theta"] < 0, (
            f"Long call theta must be negative (time decay), got {greeks['theta']:.6f}"
        )
