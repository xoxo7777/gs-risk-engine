"""
Value at Risk (VaR) and Expected Shortfall (ES/CVaR) calculations.

Definitions:
  VaR(alpha): the loss L such that P(PnL <= -L) = 1 - alpha
              Expressed as a POSITIVE number representing the loss threshold.
              e.g. VaR95 = 1000 means there is a 5% chance of losing more than 1000.

  ES(alpha):  the expected loss given that losses exceed VaR(alpha).
              Also expressed as a POSITIVE number.
              ES >= VaR always holds by definition.
"""

import numpy as np
from typing import Dict


def compute_var(pnl: np.ndarray, confidence: float) -> float:
    """
    Compute Value at Risk at the given confidence level.

    VaR is the negative of the (1 - confidence) percentile of the PnL distribution.
    Convention: a positive return means a loss (sign-flipped for risk reporting).

    Args:
        pnl:        array of simulated P&L values (negative = loss)
        confidence: confidence level, e.g. 0.95 for 95% VaR

    Returns:
        VaR as a positive number (magnitude of the loss at the given percentile).
        Returns 0.0 if the computed VaR would be negative (profit scenario).
    """
    if len(pnl) == 0:
        return 0.0
    percentile_level = (1.0 - confidence) * 100.0
    raw = float(np.percentile(pnl, percentile_level))
    return float(-raw)


def compute_es(pnl: np.ndarray, confidence: float) -> float:
    """
    Compute Expected Shortfall (CVaR) at the given confidence level.

    ES is the expected P&L conditional on being in the worst (1 - confidence)
    fraction of outcomes, expressed as a positive loss number.

    Args:
        pnl:        array of simulated P&L values (negative = loss)
        confidence: confidence level, e.g. 0.95 for 95% ES

    Returns:
        ES as a positive number. Returns VaR if no tail observations found.
    """
    if len(pnl) == 0:
        return 0.0

    var = compute_var(pnl, confidence)
    # Tail: all outcomes worse than (or equal to) -VaR
    tail = pnl[pnl <= -var]

    if len(tail) == 0:
        return var

    return float(-tail.mean())


def compute_var_and_es(
    pnl: np.ndarray,
    confidence_levels: list,
) -> Dict[str, float]:
    """
    Compute both VaR and ES for multiple confidence levels in one call.

    Args:
        pnl:               array of simulated P&L values
        confidence_levels: list of confidence levels, e.g. [0.95, 0.99]

    Returns:
        dict with keys like 'var_0.95', 'es_0.95', 'var_0.99', 'es_0.99'
    """
    results = {}
    for alpha in confidence_levels:
        label = f"{alpha:.0%}".replace("%", "pct").lower()
        alpha_str = str(int(alpha * 100))
        results[f"var{alpha_str}"] = compute_var(pnl, alpha)
        results[f"es{alpha_str}"] = compute_es(pnl, alpha)
    return results


def compute_pnl_percentiles(pnl: np.ndarray) -> Dict[str, float]:
    """
    Compute a set of standard P&L percentiles for reporting.

    Returns:
        dict keyed by percentile string, values are P&L amounts.
    """
    if len(pnl) == 0:
        return {}

    percentiles = [1, 5, 10, 25, 50, 75, 90, 95, 99]
    return {str(p): float(np.percentile(pnl, p)) for p in percentiles}
