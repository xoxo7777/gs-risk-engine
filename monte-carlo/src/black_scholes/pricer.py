"""
Black-Scholes option pricing and Greeks.

Formulae:
    d1 = (ln(S/K) + (r + 0.5*sigma^2)*T) / (sigma*sqrt(T))
    d2 = d1 - sigma*sqrt(T)

Call price:  C = S*N(d1) - K*exp(-rT)*N(d2)
Put price:   P = K*exp(-rT)*N(-d2) - S*N(-d1)

Greeks (per-unit, not per-contract):
    Delta:  dV/dS
    Gamma:  d²V/dS²   (same for call and put)
    Vega:   dV/dσ     (divided by 100 → per 1% vol move)
    Theta:  dV/dt     (divided by 365 → per calendar day)
    Rho:    dV/dr     (divided by 100 → per 1% rate move)
"""

import numpy as np
from scipy.stats import norm
from typing import Dict


def _d1_d2(S: float, K: float, T: float, r: float, sigma: float):
    """Compute d1 and d2 for Black-Scholes."""
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    return d1, d2


def bs_price(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    option_type: str = "call",
) -> float:
    """
    Compute Black-Scholes theoretical option price.

    Args:
        S:           current underlying spot price
        K:           strike price
        T:           time to expiry in years
        r:           continuously compounded risk-free rate (decimal)
        sigma:       annualised volatility (decimal)
        option_type: "call" or "put"

    Returns:
        Theoretical option price (always non-negative).

    Raises:
        ValueError: if option_type is not "call" or "put"
        ValueError: if any input is non-positive where required
    """
    _validate_inputs(S, K, T, sigma)
    option_type = option_type.lower()
    if option_type not in ("call", "put"):
        raise ValueError(f"option_type must be 'call' or 'put', got '{option_type}'")

    d1, d2 = _d1_d2(S, K, T, r, sigma)
    discount = np.exp(-r * T)

    if option_type == "call":
        price = S * norm.cdf(d1) - K * discount * norm.cdf(d2)
    else:
        price = K * discount * norm.cdf(-d2) - S * norm.cdf(-d1)

    return float(max(price, 0.0))


def bs_greeks(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    option_type: str = "call",
) -> Dict[str, float]:
    """
    Compute Black-Scholes Greeks for an option.

    Args:
        S:           current underlying spot price
        K:           strike price
        T:           time to expiry in years
        r:           continuously compounded risk-free rate (decimal)
        sigma:       annualised volatility (decimal)
        option_type: "call" or "put"

    Returns:
        dict with keys: delta, gamma, vega, theta, rho
        Vega is expressed per 1% change in vol (divided by 100).
        Theta is expressed per calendar day (divided by 365).
        Rho is expressed per 1% change in rate (divided by 100).

    Raises:
        ValueError: for invalid inputs
    """
    _validate_inputs(S, K, T, sigma)
    option_type = option_type.lower()
    if option_type not in ("call", "put"):
        raise ValueError(f"option_type must be 'call' or 'put', got '{option_type}'")

    d1, d2 = _d1_d2(S, K, T, r, sigma)
    discount = np.exp(-r * T)
    sqrt_T = np.sqrt(T)

    # Shared across call and put
    gamma = float(norm.pdf(d1) / (S * sigma * sqrt_T))
    vega = float(S * norm.pdf(d1) * sqrt_T / 100)

    if option_type == "call":
        delta = float(norm.cdf(d1))
        theta = float(
            (-(S * norm.pdf(d1) * sigma) / (2 * sqrt_T)
             - r * K * discount * norm.cdf(d2))
            / 365
        )
        rho = float(K * T * discount * norm.cdf(d2) / 100)
    else:
        delta = float(norm.cdf(d1) - 1)
        theta = float(
            (-(S * norm.pdf(d1) * sigma) / (2 * sqrt_T)
             + r * K * discount * norm.cdf(-d2))
            / 365
        )
        rho = float(-K * T * discount * norm.cdf(-d2) / 100)

    return {
        "delta": delta,
        "gamma": gamma,
        "vega": vega,
        "theta": theta,
        "rho": rho,
    }


def _validate_inputs(S: float, K: float, T: float, sigma: float) -> None:
    """Validate Black-Scholes inputs."""
    if S <= 0:
        raise ValueError(f"Spot price S must be positive, got {S}")
    if K <= 0:
        raise ValueError(f"Strike price K must be positive, got {K}")
    if T <= 0:
        raise ValueError(f"Time to expiry T must be positive, got {T}")
    if sigma <= 0:
        raise ValueError(f"Volatility sigma must be positive, got {sigma}")
