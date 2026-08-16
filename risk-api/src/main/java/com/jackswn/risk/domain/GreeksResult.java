package com.jackswn.risk.domain;

import java.io.Serializable;
import java.time.Instant;

/**
 * Holds the Black-Scholes Greeks for a single option position.
 *
 * delta  - rate of change of option price w.r.t. underlying price
 * gamma  - rate of change of delta w.r.t. underlying price
 * vega   - rate of change of option price w.r.t. volatility (per 1% move)
 * theta  - rate of change of option price w.r.t. time (per calendar day)
 * rho    - rate of change of option price w.r.t. risk-free rate (per 1% move)
 */
public record GreeksResult(
        String symbol,
        double delta,
        double gamma,
        double vega,
        double theta,
        double rho,
        String optionType,
        double underlyingPrice,
        double strikePrice,
        double timeToExpiry,
        double impliedVolatility,
        Instant computedAt
) implements Serializable {

    /**
     * Returns the dollar delta for a given quantity (delta * quantity * underlying price).
     */
    public double dollarDelta(double quantity) {
        return delta * quantity * underlyingPrice;
    }

    /**
     * Returns daily theta decay in dollar terms for a given quantity.
     */
    public double dailyThetaDollar(double quantity) {
        return theta * quantity;
    }
}
