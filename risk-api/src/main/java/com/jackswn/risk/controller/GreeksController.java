package com.jackswn.risk.controller;

import com.jackswn.risk.domain.GreeksResult;
import com.jackswn.risk.service.GreeksService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

/**
 * REST controller for Black-Scholes Greeks calculations.
 */
@RestController
@RequestMapping("/greeks")
public class GreeksController {

    private final GreeksService greeksService;

    public GreeksController(GreeksService greeksService) {
        this.greeksService = greeksService;
    }

    /**
     * GET /greeks/{symbol}?S=&K=&T=&r=&sigma=&type=call|put
     *
     * Fetches Black-Scholes Greeks for the given option parameters.
     * Results are cached in Redis for 5 minutes.
     *
     * @param symbol     underlying symbol (e.g. "AAPL")
     * @param S          spot price of the underlying
     * @param K          strike price
     * @param T          time to expiry in years (e.g. 0.25 for 3 months)
     * @param r          risk-free rate as decimal (e.g. 0.05 for 5%)
     * @param sigma      implied volatility as decimal (e.g. 0.20 for 20%)
     * @param type       "call" or "put" (default: "call")
     */
    @GetMapping("/{symbol}")
    public ResponseEntity<GreeksResult> getGreeks(
            @PathVariable String symbol,
            @RequestParam double S,
            @RequestParam double K,
            @RequestParam double T,
            @RequestParam double r,
            @RequestParam double sigma,
            @RequestParam(defaultValue = "call") String type) {

        if (S <= 0) throw new IllegalArgumentException("Spot price S must be positive");
        if (K <= 0) throw new IllegalArgumentException("Strike price K must be positive");
        if (T <= 0) throw new IllegalArgumentException("Time to expiry T must be positive");
        if (sigma <= 0) throw new IllegalArgumentException("Volatility sigma must be positive");
        if (!type.equalsIgnoreCase("call") && !type.equalsIgnoreCase("put")) {
            throw new IllegalArgumentException("Option type must be 'call' or 'put'");
        }

        GreeksResult result = greeksService.getGreeks(symbol, S, K, T, r, sigma, type.toLowerCase());
        return ResponseEntity.ok(result);
    }
}
