package com.jackswn.risk;

import com.jackswn.risk.domain.Portfolio;
import com.jackswn.risk.domain.Position;
import com.jackswn.risk.exception.PortfolioNotFoundException;
import com.jackswn.risk.service.PortfolioService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.*;

class PortfolioServiceTest {

    private PortfolioService portfolioService;

    private Position samplePosition() {
        return new Position("pos-1", "AAPL", Position.InstrumentType.EQUITY, 100, 150.0, 15000.0);
    }

    private Portfolio samplePortfolio(String portfolioId, String ownerId) {
        return new Portfolio(portfolioId, ownerId, List.of(samplePosition()), "USD");
    }

    @BeforeEach
    void setUp() {
        portfolioService = new PortfolioService();
    }

    @Test
    @DisplayName("Create portfolio assigns ID and stores it")
    void testCreatePortfolio() {
        Portfolio input = samplePortfolio("port-1", "owner-A");
        Portfolio created = portfolioService.createPortfolio(input);

        assertThat(created).isNotNull();
        assertThat(created.portfolioId()).isEqualTo("port-1");
        assertThat(created.ownerId()).isEqualTo("owner-A");
        assertThat(created.positions()).hasSize(1);
        assertThat(portfolioService.count()).isEqualTo(1);
    }

    @Test
    @DisplayName("Get portfolio returns stored portfolio")
    void testGetPortfolio() {
        portfolioService.createPortfolio(samplePortfolio("port-2", "owner-B"));
        Portfolio retrieved = portfolioService.getPortfolio("port-2");

        assertThat(retrieved.portfolioId()).isEqualTo("port-2");
        assertThat(retrieved.ownerId()).isEqualTo("owner-B");
        assertThat(retrieved.currency()).isEqualTo("USD");
    }

    @Test
    @DisplayName("Get non-existent portfolio throws PortfolioNotFoundException")
    void testGetNonExistentPortfolioThrows() {
        assertThatThrownBy(() -> portfolioService.getPortfolio("does-not-exist"))
                .isInstanceOf(PortfolioNotFoundException.class)
                .hasMessageContaining("does-not-exist");
    }

    @Test
    @DisplayName("Update portfolio replaces existing content")
    void testUpdatePortfolio() {
        portfolioService.createPortfolio(samplePortfolio("port-3", "owner-C"));

        Position newPosition = new Position("pos-2", "GOOGL", Position.InstrumentType.EQUITY, 50, 2800.0, 140000.0);
        Portfolio updated = new Portfolio("port-3", "owner-C", List.of(newPosition), "EUR");

        Portfolio result = portfolioService.updatePortfolio("port-3", updated);

        assertThat(result.portfolioId()).isEqualTo("port-3");
        assertThat(result.currency()).isEqualTo("EUR");
        assertThat(result.positions()).hasSize(1);
        assertThat(result.positions().get(0).symbol()).isEqualTo("GOOGL");
    }

    @Test
    @DisplayName("Delete portfolio removes it from store")
    void testDeletePortfolio() {
        portfolioService.createPortfolio(samplePortfolio("port-4", "owner-D"));
        assertThat(portfolioService.count()).isEqualTo(1);

        portfolioService.deletePortfolio("port-4");
        assertThat(portfolioService.count()).isEqualTo(0);

        assertThatThrownBy(() -> portfolioService.getPortfolio("port-4"))
                .isInstanceOf(PortfolioNotFoundException.class);
    }

    @Test
    @DisplayName("List by owner returns only matching portfolios")
    void testListByOwner() {
        portfolioService.createPortfolio(samplePortfolio("port-5a", "owner-E"));
        portfolioService.createPortfolio(samplePortfolio("port-5b", "owner-E"));
        portfolioService.createPortfolio(samplePortfolio("port-5c", "owner-F"));

        List<Portfolio> ownerEPortfolios = portfolioService.listByOwner("owner-E");
        assertThat(ownerEPortfolios).hasSize(2);
        assertThat(ownerEPortfolios).allMatch(p -> p.ownerId().equals("owner-E"));

        List<Portfolio> ownerFPortfolios = portfolioService.listByOwner("owner-F");
        assertThat(ownerFPortfolios).hasSize(1);

        List<Portfolio> ownerGPortfolios = portfolioService.listByOwner("owner-G");
        assertThat(ownerGPortfolios).isEmpty();
    }
}
