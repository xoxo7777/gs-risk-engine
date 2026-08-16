package com.jackswn.risk.service;

import com.jackswn.risk.domain.Portfolio;
import com.jackswn.risk.domain.Position;
import com.jackswn.risk.exception.PortfolioNotFoundException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.stream.Collectors;

/**
 * In-memory CRUD service for portfolios.
 * Uses a ConcurrentHashMap — no database required for this service tier.
 */
@Service
public class PortfolioService {

    private static final Logger log = LoggerFactory.getLogger(PortfolioService.class);

    private final Map<String, Portfolio> portfolioStore = new ConcurrentHashMap<>();

    /**
     * Creates a new portfolio. If no portfolioId is provided, one is generated.
     */
    public Portfolio createPortfolio(Portfolio portfolio) {
        String id = (portfolio.portfolioId() == null || portfolio.portfolioId().isBlank())
                ? UUID.randomUUID().toString()
                : portfolio.portfolioId();

        Portfolio toStore = new Portfolio(id, portfolio.ownerId(), portfolio.positions(), portfolio.currency());
        portfolioStore.put(id, toStore);
        log.info("Created portfolio: {}", id);
        return toStore;
    }

    /**
     * Retrieves a portfolio by ID.
     *
     * @throws PortfolioNotFoundException if not found
     */
    public Portfolio getPortfolio(String portfolioId) {
        Portfolio p = portfolioStore.get(portfolioId);
        if (p == null) {
            throw new PortfolioNotFoundException("Portfolio not found: " + portfolioId);
        }
        return p;
    }

    /**
     * Updates an existing portfolio (full replacement).
     *
     * @throws PortfolioNotFoundException if not found
     */
    public Portfolio updatePortfolio(String portfolioId, Portfolio updated) {
        if (!portfolioStore.containsKey(portfolioId)) {
            throw new PortfolioNotFoundException("Portfolio not found: " + portfolioId);
        }
        Portfolio toStore = new Portfolio(portfolioId, updated.ownerId(), updated.positions(), updated.currency());
        portfolioStore.put(portfolioId, toStore);
        log.info("Updated portfolio: {}", portfolioId);
        return toStore;
    }

    /**
     * Deletes a portfolio by ID.
     *
     * @throws PortfolioNotFoundException if not found
     */
    public void deletePortfolio(String portfolioId) {
        Portfolio removed = portfolioStore.remove(portfolioId);
        if (removed == null) {
            throw new PortfolioNotFoundException("Portfolio not found: " + portfolioId);
        }
        log.info("Deleted portfolio: {}", portfolioId);
    }

    /**
     * Lists all portfolios belonging to a specific owner.
     */
    public List<Portfolio> listByOwner(String ownerId) {
        return portfolioStore.values().stream()
                .filter(p -> ownerId.equals(p.ownerId()))
                .collect(Collectors.toList());
    }

    /**
     * Lists all portfolios.
     */
    public List<Portfolio> listAll() {
        return new ArrayList<>(portfolioStore.values());
    }

    /**
     * Adds a single position to an existing portfolio.
     */
    public Portfolio addPosition(String portfolioId, Position position) {
        Portfolio existing = getPortfolio(portfolioId);
        List<Position> updatedPositions = new ArrayList<>(existing.positions());
        updatedPositions.add(position);
        Portfolio updated = new Portfolio(portfolioId, existing.ownerId(), updatedPositions, existing.currency());
        portfolioStore.put(portfolioId, updated);
        log.info("Added position {} to portfolio {}", position.positionId(), portfolioId);
        return updated;
    }

    /**
     * Removes a position from a portfolio by positionId.
     */
    public Portfolio removePosition(String portfolioId, String positionId) {
        Portfolio existing = getPortfolio(portfolioId);
        List<Position> updatedPositions = existing.positions().stream()
                .filter(p -> !p.positionId().equals(positionId))
                .collect(Collectors.toList());
        Portfolio updated = new Portfolio(portfolioId, existing.ownerId(), updatedPositions, existing.currency());
        portfolioStore.put(portfolioId, updated);
        log.info("Removed position {} from portfolio {}", positionId, portfolioId);
        return updated;
    }

    /**
     * Returns the total number of portfolios currently stored.
     */
    public int count() {
        return portfolioStore.size();
    }
}
