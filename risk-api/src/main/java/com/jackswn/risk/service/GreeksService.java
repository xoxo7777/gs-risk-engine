package com.jackswn.risk.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.jackswn.risk.domain.GreeksResult;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.util.UriComponentsBuilder;

import java.net.URI;
import java.time.Duration;
import java.time.Instant;
import java.util.Map;

/**
 * Service responsible for fetching Black-Scholes Greeks from the Python service,
 * with Redis caching at 5-minute TTL.
 */
@Service
public class GreeksService {

    private static final Logger log = LoggerFactory.getLogger(GreeksService.class);
    private static final String CACHE_KEY_PREFIX = "greeks:";

    private final WebClient monteCarloWebClient;
    private final RedisTemplate<String, Object> redisTemplate;
    private final ObjectMapper objectMapper;

    @Value("${risk.cache.greeks-ttl-seconds:300}")
    private long greeksTtlSeconds;

    public GreeksService(
            @Qualifier("monteCarloWebClient") WebClient monteCarloWebClient,
            RedisTemplate<String, Object> redisTemplate,
            ObjectMapper objectMapper) {
        this.monteCarloWebClient = monteCarloWebClient;
        this.redisTemplate = redisTemplate;
        this.objectMapper = objectMapper;
    }

    /**
     * Fetches Greeks for an option, using Redis cache keyed on the full parameter set.
     *
     * @param symbol      underlying symbol (for labelling)
     * @param S           underlying spot price
     * @param K           strike price
     * @param T           time to expiry in years
     * @param r           risk-free rate (annualised decimal)
     * @param sigma       implied volatility (annualised decimal)
     * @param optionType  "call" or "put"
     */
    public GreeksResult getGreeks(String symbol, double S, double K, double T,
                                   double r, double sigma, String optionType) {
        String cacheKey = buildCacheKey(symbol, S, K, T, r, sigma, optionType);

        Object cached = redisTemplate.opsForValue().get(cacheKey);
        if (cached != null) {
            log.debug("Cache hit for Greeks: {}", cacheKey);
            return objectMapper.convertValue(cached, GreeksResult.class);
        }

        log.info("Cache miss for Greeks {}, calling Python service", cacheKey);
        GreeksResult result = callGreeksEndpoint(symbol, S, K, T, r, sigma, optionType);

        redisTemplate.opsForValue().set(cacheKey, result, Duration.ofSeconds(greeksTtlSeconds));
        log.debug("Cached Greeks for key: {}", cacheKey);
        return result;
    }

    /**
     * Calls the /greeks endpoint on the Python service.
     */
    @SuppressWarnings("unchecked")
    private GreeksResult callGreeksEndpoint(String symbol, double S, double K, double T,
                                             double r, double sigma, String optionType) {
        URI uri = UriComponentsBuilder.fromPath("/greeks")
                .queryParam("S", S)
                .queryParam("K", K)
                .queryParam("T", T)
                .queryParam("r", r)
                .queryParam("sigma", sigma)
                .queryParam("type", optionType)
                .build()
                .toUri();

        Map<String, Object> response = monteCarloWebClient.get()
                .uri(uri)
                .retrieve()
                .bodyToMono(Map.class)
                .timeout(Duration.ofSeconds(10))
                .doOnError(e -> log.error("Greeks service error for {}: {}", symbol, e.getMessage()))
                .block();

        if (response == null) {
            throw new IllegalStateException("Null response from Greeks endpoint for symbol: " + symbol);
        }

        return new GreeksResult(
                symbol,
                toDouble(response.get("delta")),
                toDouble(response.get("gamma")),
                toDouble(response.get("vega")),
                toDouble(response.get("theta")),
                toDouble(response.get("rho")),
                optionType,
                S,
                K,
                T,
                sigma,
                Instant.now()
        );
    }

    /**
     * Builds a deterministic cache key from all greeks parameters.
     */
    private String buildCacheKey(String symbol, double S, double K, double T,
                                  double r, double sigma, String optionType) {
        return String.format("%s%s:%.4f:%.4f:%.6f:%.6f:%.6f:%s",
                CACHE_KEY_PREFIX, symbol, S, K, T, r, sigma, optionType);
    }

    /**
     * Evicts all cached Greeks for a given symbol prefix (not possible with Redis pattern-less delete;
     * this evicts the specific combination).
     */
    public void evictGreeksCache(String symbol, double S, double K, double T,
                                  double r, double sigma, String optionType) {
        String cacheKey = buildCacheKey(symbol, S, K, T, r, sigma, optionType);
        redisTemplate.delete(cacheKey);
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
