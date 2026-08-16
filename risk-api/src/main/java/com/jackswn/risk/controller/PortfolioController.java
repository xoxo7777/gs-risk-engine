package com.jackswn.risk.controller;

import com.jackswn.risk.domain.Portfolio;
import com.jackswn.risk.domain.Position;
import com.jackswn.risk.service.PortfolioService;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for portfolio CRUD operations.
 */
@RestController
@RequestMapping("/portfolios")
public class PortfolioController {

    private final PortfolioService portfolioService;

    public PortfolioController(PortfolioService portfolioService) {
        this.portfolioService = portfolioService;
    }

    /**
     * POST /portfolios — Create a new portfolio.
     */
    @PostMapping
    public ResponseEntity<Portfolio> createPortfolio(@Valid @RequestBody Portfolio portfolio) {
        Portfolio created = portfolioService.createPortfolio(portfolio);
        return ResponseEntity.status(HttpStatus.CREATED).body(created);
    }

    /**
     * GET /portfolios/{portfolioId} — Retrieve a portfolio by ID.
     */
    @GetMapping("/{portfolioId}")
    public ResponseEntity<Portfolio> getPortfolio(@PathVariable String portfolioId) {
        return ResponseEntity.ok(portfolioService.getPortfolio(portfolioId));
    }

    /**
     * PUT /portfolios/{portfolioId} — Full update of a portfolio.
     */
    @PutMapping("/{portfolioId}")
    public ResponseEntity<Portfolio> updatePortfolio(
            @PathVariable String portfolioId,
            @Valid @RequestBody Portfolio portfolio) {
        return ResponseEntity.ok(portfolioService.updatePortfolio(portfolioId, portfolio));
    }

    /**
     * DELETE /portfolios/{portfolioId} — Delete a portfolio.
     */
    @DeleteMapping("/{portfolioId}")
    public ResponseEntity<Void> deletePortfolio(@PathVariable String portfolioId) {
        portfolioService.deletePortfolio(portfolioId);
        return ResponseEntity.noContent().build();
    }

    /**
     * GET /portfolios?ownerId={ownerId} — List portfolios by owner; if no ownerId, list all.
     */
    @GetMapping
    public ResponseEntity<List<Portfolio>> listPortfolios(
            @RequestParam(required = false) String ownerId) {
        List<Portfolio> portfolios = (ownerId != null && !ownerId.isBlank())
                ? portfolioService.listByOwner(ownerId)
                : portfolioService.listAll();
        return ResponseEntity.ok(portfolios);
    }

    /**
     * POST /portfolios/{portfolioId}/positions — Add a position to an existing portfolio.
     */
    @PostMapping("/{portfolioId}/positions")
    public ResponseEntity<Portfolio> addPosition(
            @PathVariable String portfolioId,
            @Valid @RequestBody Position position) {
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(portfolioService.addPosition(portfolioId, position));
    }

    /**
     * DELETE /portfolios/{portfolioId}/positions/{positionId} — Remove a specific position.
     */
    @DeleteMapping("/{portfolioId}/positions/{positionId}")
    public ResponseEntity<Portfolio> removePosition(
            @PathVariable String portfolioId,
            @PathVariable String positionId) {
        return ResponseEntity.ok(portfolioService.removePosition(portfolioId, positionId));
    }
}
