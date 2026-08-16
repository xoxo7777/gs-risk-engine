package com.jackswn.risk.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.jackswn.risk.domain.Portfolio;
import com.jackswn.risk.domain.Position;
import com.jackswn.risk.domain.RiskMetrics;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.cache.annotation.CacheEvict;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Mono;

import java.time.Duration;
import java.time.Instant;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * Orchestrates risk calculation: fetches portfolio, delegates Monte Carlo simulation
 * to the Python service, caches results in Redis.
 */
@Service
public class RiskCalculationService {

    private static final Logger log = LoggerFactory.getLogger(RiskCalculationService.class);
    private static final String CACHE_KEY_PREFIX = "risk:metrics:";

    private final PortfolioService portfolioService;
    private final WebClient monteCarloWebClient;
    private final RedisTemplate<String, Object> redisTemplate;
    private final ObjectMapper objectMapper;

    @Value("${risk.cache.var-ttl-seconds:300}")
    private long varTtlSeconds;

    @Value("${risk.simulation.num-simulations:10000}")
    private int numSimulations;

    @Value("${risk.simulation.horizon-days:1}")
    private int horizonDays;

    public RiskCalculationService(
            PortfolioService portfolioService,
            @Qualifier("monteCarloWebClient") WebClient monteCarloWebClient,
            RedisTemplate<String, Object> redisTemplate,
            ObjectMapper objectMapper) {
        this.portfolioService = portfolioService;
        this.monteCarloWebClient = monteCarloWebClient;
        this.redisTemplate = redisTemplate;
        this.objectMapper = objectMapper;
    }

    /**
     * Computes or retrieves cached risk metrics for a portfolio.
     * Cache key: risk:metrics:{portfolioId}
     */
    public RiskMetrics computeRiskMetrics(String portfolioId) {
        String cacheKey = CACHE_KEY_PREFIX + portfolioId;

        // Check cache first
        Object cached = redisTemplate.opsForValue().get(cacheKey);
        if (cached != null) {
            log.info("Cache hit for portfolio risk metrics: {}", portfolioId);
            return objectMapper.convertValue(cached, RiskMetrics.class);
        }

        log.info("Cache miss for portfolio risk metrics: {}, calling Monte Carlo service", portfolioId);
        Portfolio portfolio = portfolioService.getPortfolio(portfolioId);
        RiskMetrics metrics = callMonteCarloService(portfolio);

        // Store in Redis with TTL
        redisTemplate.opsForValue().set(cacheKey, metrics, Duration.ofSeconds(varTtlSeconds));
        log.info("Cached risk metrics for portfolio: {}", portfolioId);

        return metrics;
    }

    /**
     * Forces re-computation (bypasses cache) and stores fresh result.
     */
    public RiskMetrics recomputeRiskMetrics(String portfolioId) {
        String cacheKey = CACHE_KEY_PREFIX + portfolioId;
        redisTemplate.delete(cacheKey);

        Portfolio portfolio = portfolioService.getPortfolio(portfolioId);
        RiskMetrics metrics = callMonteCarloService(portfolio);

        redisTemplate.opsForValue().set(cacheKey, metrics, Duration.ofSeconds(varTtlSeconds));
        log.info("Recomputed and cached risk metrics for portfolio: {}", portfolioId);
        return metrics;
    }

    /**
     * Evicts the cached risk metrics for a portfolio (e.g., after position changes).
     */
    public void evictCache(String portfolioId) {
        String cacheKey = CACHE_KEY_PREFIX + portfolioId;
        Boolean deleted = redisTemplate.delete(cacheKey);
        log.info("Evicted cache for portfolio {}: {}", portfolioId, deleted);
    }

    /**
     * Calls the Python Monte Carlo service to run simulations.
     */
    private RiskMetrics callMonteCarloService(Portfolio portfolio) {
        List<Map<String, Object>> positionsPayload = buildPositionsPayload(portfolio.positions());

        Map<String, Object> request = new HashMap<>();
        request.put("positions", positionsPayload);
        request.put("num_sims", numSimulations);
        request.put("horizon_days", horizonDays);

        log.info("Calling Monte Carlo service for portfolio {} with {} positions, {} sims",
                portfolio.portfolioId(), positionsPayload.size(), numSimulations);

        Map<String, Object> response = monteCarloWebClient.post()
                .uri("/simulate")
                .bodyValue(request)
                .retrieve()
                .bodyToMono(Map.class)
                .timeout(Duration.ofSeconds(30))
                .doOnError(e -> log.error("Monte Carlo service error for portfolio {}: {}", portfolio.portfolioId(), e.getMessage()))
                .block();

        return parseSimulationResponse(portfolio, response);
    }

    /**
     * Converts portfolio positions to the payload format expected by the Python service.
     */
    private List<Map<String, Object>> buildPositionsPayload(List<Position> positions) {
        return positions.stream().map(pos -> {
            Map<String, Object> posMap = new HashMap<>();
            posMap.put("position_id", pos.positionId());
            posMap.put("symbol", pos.symbol());
            posMap.put("instrument_type", pos.instrumentType().name());
            posMap.put("quantity", pos.quantity());
            posMap.put("current_price", pos.currentPrice());
            posMap.put("notional", pos.notional());
            // Default vol/drift; could be enriched from market data service
            posMap.put("volatility", 0.20);
            posMap.put("drift", 0.07);
            return posMap;
        }).collect(Collectors.toList());
    }

    /**
     * Parses the simulation response from the Python service into a RiskMetrics domain object.
     */
    @SuppressWarnings("unchecked")
    private RiskMetrics parseSimulationResponse(Portfolio portfolio, Map<String, Object> response) {
        if (response == null) {
            throw new IllegalStateException("Null response from Monte Carlo service for portfolio: " + portfolio.portfolioId());
        }

        double var95 = toDouble(response.get("var95"));
        double var99 = toDouble(response.get("var99"));
        double es95 = toDouble(response.get("es95"));
        double es99 = toDouble(response.get("es99"));

        Map<String, Double> pnlPercentiles = new HashMap<>();
        Object percentilesObj = response.get("pnl_percentiles");
        if (percentilesObj instanceof Map) {
            ((Map<?, ?>) percentilesObj).forEach((k, v) -> pnlPercentiles.put(k.toString(), toDouble(v)));
        }

        // Delta equivalent: sum of (quantity * currentPrice) for all equity/FX positions
        double deltaEquiv = portfolio.positions().stream()
                .filter(p -> p.instrumentType() == Position.InstrumentType.EQUITY
                        || p.instrumentType() == Position.InstrumentType.FX)
                .mapToDouble(p -> p.quantity() * p.currentPrice())
                .sum();

        return new RiskMetrics(
                portfolio.portfolioId(),
                var95,
                var99,
                es95,
                es99,
                portfolio.totalNotional(),
                deltaEquiv,
                Instant.now(),
                pnlPercentiles
        );
    }

    private double toDouble(Object value) {
        if (value == null) return 0.0;
        if (value instanceof Number) return ((Number) value).doubleValue();
        try {
            return Double.parseDouble(value.toString());
        } catch (NumberFormatException e) {
            return 0.0;
        }
    }
}
