package com.jackswn.risk.domain;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;

import java.io.Serializable;

/**
 * Represents a single financial position in a portfolio.
 */
public record Position(
        @NotBlank String positionId,
        @NotBlank String symbol,
        @NotNull InstrumentType instrumentType,
        double quantity,
        @Positive double currentPrice,
        double notional
) implements Serializable {

    public enum InstrumentType {
        EQUITY,
        OPTION,
        BOND,
        FX
    }

    /**
     * Computes the market value of this position.
     */
    public double marketValue() {
        return currentPrice * Math.abs(quantity);
    }

    /**
     * Returns true if this is a short position.
     */
    public boolean isShort() {
        return quantity < 0;
    }
}
