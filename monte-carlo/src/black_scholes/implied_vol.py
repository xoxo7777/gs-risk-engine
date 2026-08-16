"""
Implied volatility solver using Newton-Raphson iteration.

Given a market option price, finds the volatility sigma* such that:
    bs_price(S, K, T, r, sigma*, option_type) = market_price

Newton-Raphson update step:
    sigma_{n+1} = sigma_n - (bs_price(sigma_n) - market_price) / vega(sigma_n)

Convergence criterion: |f(sigma_n)| < tolerance

Falls back gracefully if vega is near zero (deep ITM/OTM) by using bisection
on the residual interval to avoid division by zero.
"""

import numpy as np
from src.black_scholes.pricer import bs_price, bs_greeks
from src.config import settings


class ImpliedVolConvergenceError(Exception):
    """Raised when the implied vol solver fails to converge."""
    pass


def implied_vol(
    market_price: float,
    S: float,
    K: float,
    T: float,
    r: float,
    option_type: str = "call",
    max_iterations: int = None,
    tolerance: float = None,
    initial_guess: float = None,
) -> float:
    """
    Solve for implied volatility via Newton-Raphson with bisection fallback.

    Args:
        market_price:   observed market price of the option
        S:              underlying spot price
        K:              strike price
        T:              time to expiry in years
        r:              risk-free rate (decimal)
        option_type:    "call" or "put"
        max_iterations: maximum NR iterations (default from config)
        tolerance:      convergence tolerance on price residual (default from config)
        initial_guess:  starting sigma (default from config)

    Returns:
        Implied volatility as a positive decimal (e.g. 0.25 = 25%)

    Raises:
        ValueError:                  if market_price <= 0 or inputs invalid
        ImpliedVolConvergenceError:  if solver fails to converge in max_iterations
    """
    if max_iterations is None:
        max_iterations = settings.implied_vol_max_iterations
    if tolerance is None:
        tolerance = settings.implied_vol_tolerance
    if initial_guess is None:
        initial_guess = settings.implied_vol_initial_guess

    if market_price <= 0:
        raise ValueError(f"market_price must be positive, got {market_price}")
    if S <= 0:
        raise ValueError(f"Spot price S must be positive, got {S}")
    if K <= 0:
        raise ValueError(f"Strike price K must be positive, got {K}")
    if T <= 0:
        raise ValueError(f"Time to expiry T must be positive, got {T}")

    option_type = option_type.lower()

    # Intrinsic value lower bound check
    if option_type == "call":
        intrinsic = max(S - K * np.exp(-r * T), 0.0)
    else:
        intrinsic = max(K * np.exp(-r * T) - S, 0.0)

    if market_price < intrinsic - 1e-6:
        raise ValueError(
            f"market_price {market_price:.6f} is below intrinsic value {intrinsic:.6f}"
        )

    sigma = initial_guess

    for iteration in range(max_iterations):
        try:
            price = bs_price(S, K, T, r, sigma, option_type)
            greeks = bs_greeks(S, K, T, r, sigma, option_type)
            # vega from bs_greeks is per 1% move, convert back to per unit
            vega_per_unit = greeks["vega"] * 100
        except (ValueError, FloatingPointError, ZeroDivisionError):
            raise ImpliedVolConvergenceError(
                f"Numerical error at iteration {iteration}, sigma={sigma:.6f}"
            )

        residual = price - market_price

        if abs(residual) < tolerance:
            return float(sigma)

        # Newton-Raphson step; fall back to bisection if vega too small
        if abs(vega_per_unit) < 1e-10:
            # Bisection fallback: halve the step towards a better region
            sigma = _bisection_step(
                market_price, S, K, T, r, option_type, sigma, tolerance
            )
        else:
            sigma_new = sigma - residual / vega_per_unit
            # Keep sigma in (0, 10] — 1000% vol is the practical upper bound
            sigma = float(np.clip(sigma_new, 1e-6, 10.0))

    raise ImpliedVolConvergenceError(
        f"Implied vol did not converge in {max_iterations} iterations. "
        f"Last sigma={sigma:.6f}, market_price={market_price:.6f}"
    )


def _bisection_step(
    market_price: float,
    S: float,
    K: float,
    T: float,
    r: float,
    option_type: str,
    current_sigma: float,
    tolerance: float,
    max_bisection_iters: int = 200,
) -> float:
    """
    Bisection method for implied vol when Newton-Raphson stalls.

    Searches for sigma in [1e-6, 10.0] such that bs_price matches market_price.
    """
    low, high = 1e-6, 10.0

    for _ in range(max_bisection_iters):
        mid = (low + high) / 2.0
        price_mid = bs_price(S, K, T, r, mid, option_type)
        residual = price_mid - market_price

        if abs(residual) < tolerance:
            return mid

        price_low = bs_price(S, K, T, r, low, option_type)
        if (price_low - market_price) * residual < 0:
            high = mid
        else:
            low = mid

    raise ImpliedVolConvergenceError(
        f"Bisection fallback failed to converge. "
        f"market_price={market_price:.6f}, final interval=[{low:.6f}, {high:.6f}]"
    )
