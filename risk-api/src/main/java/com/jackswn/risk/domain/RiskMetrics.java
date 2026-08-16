package com.jackswn.risk.domain;

import java.io.Serializable;
import java.time.Instant;
import java.util.Map;

/**
 * Holds the computed risk metrics for a portfolio.
 * VaR and ES are expressed as positive numbers representing losses.
 */
public record RiskMetrics(
        String portfolioId,
        double var95,
        double var99,
        double es95,
        double es99,
        double totalNotional,
        double deltaEquiv,
        Instant computedAt,
        Map<String, Double> pnlPercentiles
) implements Serializable {

    /**
     * Returns a human-readable summary of key risk numbers.
     */
    public String summary() {
        return String.format(
                "Portfolio %s | VaR95=%.2f | VaR99=%.2f | ES95=%.2f | ES99=%.2f | Notional=%.2f",
                portfolioId, var95, var99, es95, es99, totalNotional
        );
    }

    /**
     * Returns true if VaR99 is correctly greater than or equal to VaR95.
     */
    public boolean isConsistent() {
        return var99 >= var95 && es95 >= var95 && es99 >= var99;
    }
}
