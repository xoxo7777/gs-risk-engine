package com.jackswn.risk.domain;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.io.Serializable;
import java.util.List;

/**
 * Represents a financial portfolio containing one or more positions.
 */
public record Portfolio(
        @NotBlank String portfolioId,
        @NotBlank String ownerId,
        @NotNull @Valid List<Position> positions,
        @NotBlank String currency
) implements Serializable {

    /**
     * Computes the total notional value across all positions.
     */
    public double totalNotional() {
        return positions.stream()
                .mapToDouble(Position::notional)
                .sum();
    }

    /**
     * Computes total market value of all long positions.
     */
    public double longMarketValue() {
        return positions.stream()
                .filter(p -> p.quantity() > 0)
                .mapToDouble(Position::marketValue)
                .sum();
    }

    /**
     * Computes total market value of all short positions.
     */
    public double shortMarketValue() {
        return positions.stream()
                .filter(p -> p.quantity() < 0)
                .mapToDouble(Position::marketValue)
                .sum();
    }

    /**
     * Returns the number of positions in this portfolio.
     */
    public int positionCount() {
        return positions.size();
    }
}
