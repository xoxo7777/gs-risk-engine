package com.jackswn.risk.controller;

import com.jackswn.risk.domain.RiskMetrics;
import com.jackswn.risk.service.RiskCalculationService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

/**
 * REST controller exposing risk calculation endpoints.
 */
@RestController
@RequestMapping("/risk")
public class RiskController {

    private final RiskCalculationService riskCalculationService;

    public RiskController(RiskCalculationService riskCalculationService) {
        this.riskCalculationService = riskCalculationService;
    }

    /**
     * GET /risk/{portfolioId}/var
     * Returns the VaR at 95% and 99% confidence for the portfolio.
     * Result is cached in Redis for 5 minutes.
     */
    @GetMapping("/{portfolioId}/var")
    public ResponseEntity<Map<String, Object>> getVaR(@PathVariable String portfolioId) {
        RiskMetrics metrics = riskCalculationService.computeRiskMetrics(portfolioId);
        return ResponseEntity.ok(Map.of(
                "portfolioId", metrics.portfolioId(),
                "var95", metrics.var95(),
                "var99", metrics.var99(),
                "computedAt", metrics.computedAt().toString()
        ));
    }

    /**
     * GET /risk/{portfolioId}/full-report
     * Returns full risk report: VaR, ES, delta equivalent, total notional, PnL percentiles.
     */
    @GetMapping("/{portfolioId}/full-report")
    public ResponseEntity<RiskMetrics> getFullReport(@PathVariable String portfolioId) {
        RiskMetrics metrics = riskCalculationService.computeRiskMetrics(portfolioId);
        return ResponseEntity.ok(metrics);
    }

    /**
     * POST /risk/{portfolioId}/recompute
     * Forces recomputation bypassing cache.
     */
    @PostMapping("/{portfolioId}/recompute")
    public ResponseEntity<RiskMetrics> recompute(@PathVariable String portfolioId) {
        RiskMetrics metrics = riskCalculationService.recomputeRiskMetrics(portfolioId);
        return ResponseEntity.ok(metrics);
    }

    /**
     * DELETE /risk/{portfolioId}/cache
     * Evicts cached risk metrics for a portfolio.
     */
    @DeleteMapping("/{portfolioId}/cache")
    public ResponseEntity<Map<String, String>> evictCache(@PathVariable String portfolioId) {
        riskCalculationService.evictCache(portfolioId);
        return ResponseEntity.ok(Map.of(
                "portfolioId", portfolioId,
                "message", "Cache evicted successfully"
        ));
    }
}
