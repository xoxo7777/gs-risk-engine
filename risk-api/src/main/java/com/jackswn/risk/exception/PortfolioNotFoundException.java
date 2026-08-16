package com.jackswn.risk.exception;

/**
 * Thrown when a requested portfolio cannot be found.
 */
public class PortfolioNotFoundException extends RuntimeException {

    public PortfolioNotFoundException(String message) {
        super(message);
    }

    public PortfolioNotFoundException(String message, Throwable cause) {
        super(message, cause);
    }
}
