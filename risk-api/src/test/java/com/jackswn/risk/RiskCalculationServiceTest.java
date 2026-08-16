package com.jackswn.risk;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.datatype.jsr310.JavaTimeModule;
import com.jackswn.risk.domain.Portfolio;
import com.jackswn.risk.domain.Position;
import com.jackswn.risk.domain.RiskMetrics;
import com.jackswn.risk.service.PortfolioService;
import com.jackswn.risk.service.RiskCalculationService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.data.redis.core.ValueOperations;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Mono;

import java.time.Instant;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class RiskCalculationServiceTest {

    @Mock
    private PortfolioService portfolioService;

    @Mock
    private WebClient monteCarloWebClient;

    @Mock
    private WebClient.RequestBodyUriSpec requestBodyUriSpec;

    @Mock
    private WebClient.RequestBodySpec requestBodySpec;

    @Mock
    private WebClient.ResponseSpec responseSpec;

    @Mock
    private RedisTemplate<String, Object> redisTemplate;

    @Mock
    private ValueOperations<String, Object> valueOperations;

    private RiskCalculationService riskCalculationService;

    private Portfolio samplePortfolio;
    private Map<String, Object> simulationResponse;

    @BeforeEach
    void setUp() {
        ObjectMapper objectMapper = new ObjectMapper();
        objectMapper.registerModule(new JavaTimeModule());

        riskCalculationService = new RiskCalculationService(
                portfolioService, monteCarloWebClient, redisTemplate, objectMapper);

        ReflectionTestUtils.setField(riskCalculationService, "varTtlSeconds", 300L);
        ReflectionTestUtils.setField(riskCalculationService, "numSimulations", 10000);
        ReflectionTestUtils.setField(riskCalculationService, "horizonDays", 1);

        Position position = new Position("pos-1", "AAPL", Position.InstrumentType.EQUITY, 100, 150.0, 15000.0);
        samplePortfolio = new Portfolio("port-test", "owner-1", List.of(position), "USD");

        simulationResponse = Map.of(
                "var95", 1500.0,
                "var99", 2200.0,
                "es95", 1800.0,
                "es99", 2600.0,
                "pnl_percentiles", Map.of("1.0", -3000.0, "5.0", -1500.0, "50.0", 50.0, "95.0", 1200.0)
        );

        when(redisTemplate.opsForValue()).thenReturn(valueOperations);
    }

    @Test
    @DisplayName("Cache hit returns cached metrics without calling Monte Carlo service")
    void testCacheHit() {
        RiskMetrics cachedMetrics = new RiskMetrics(
                "port-test", 1500.0, 2200.0, 1800.0, 2600.0,
                15000.0, 15000.0, Instant.now(), Map.of());

        when(valueOperations.get("risk:metrics:port-test")).thenReturn(cachedMetrics);

        RiskMetrics result = riskCalculationService.computeRiskMetrics("port-test");

        assertThat(result).isNotNull();
        assertThat(result.portfolioId()).isEqualTo("port-test");
        // Monte Carlo WebClient should NOT be called
        verify(monteCarloWebClient, never()).post();
    }

    @Test
    @DisplayName("Cache miss triggers Monte Carlo service call")
    void testCacheMissCallsMonteCarloService() {
        when(valueOperations.get(anyString())).thenReturn(null);
        when(portfolioService.getPortfolio("port-test")).thenReturn(samplePortfolio);

        when(monteCarloWebClient.post()).thenReturn(requestBodyUriSpec);
        when(requestBodyUriSpec.uri("/simulate")).thenReturn(requestBodySpec);
        when(requestBodySpec.bodyValue(any())).thenReturn(requestBodySpec);
        when(requestBodySpec.retrieve()).thenReturn(responseSpec);
        when(responseSpec.bodyToMono(Map.class)).thenReturn(Mono.just(simulationResponse));

        RiskMetrics result = riskCalculationService.computeRiskMetrics("port-test");

        assertThat(result).isNotNull();
        verify(monteCarloWebClient, times(1)).post();
        verify(valueOperations, times(1)).set(eq("risk:metrics:port-test"), any(), any());
    }

    @Test
    @DisplayName("VaR95 must be less than or equal to VaR99")
    void testVaR95LessThanVaR99() {
        when(valueOperations.get(anyString())).thenReturn(null);
        when(portfolioService.getPortfolio("port-test")).thenReturn(samplePortfolio);

        when(monteCarloWebClient.post()).thenReturn(requestBodyUriSpec);
        when(requestBodyUriSpec.uri("/simulate")).thenReturn(requestBodySpec);
        when(requestBodySpec.bodyValue(any())).thenReturn(requestBodySpec);
        when(requestBodySpec.retrieve()).thenReturn(responseSpec);
        when(responseSpec.bodyToMono(Map.class)).thenReturn(Mono.just(simulationResponse));

        RiskMetrics result = riskCalculationService.computeRiskMetrics("port-test");

        assertThat(result.var95()).isLessThanOrEqualTo(result.var99());
    }

    @Test
    @DisplayName("ES at same confidence level must be >= VaR")
    void testEsGreaterThanOrEqualToVar() {
        when(valueOperations.get(anyString())).thenReturn(null);
        when(portfolioService.getPortfolio("port-test")).thenReturn(samplePortfolio);

        when(monteCarloWebClient.post()).thenReturn(requestBodyUriSpec);
        when(requestBodyUriSpec.uri("/simulate")).thenReturn(requestBodySpec);
        when(requestBodySpec.bodyValue(any())).thenReturn(requestBodySpec);
        when(requestBodySpec.retrieve()).thenReturn(responseSpec);
        when(responseSpec.bodyToMono(Map.class)).thenReturn(Mono.just(simulationResponse));

        RiskMetrics result = riskCalculationService.computeRiskMetrics("port-test");

        assertThat(result.es95()).isGreaterThanOrEqualTo(result.var95());
        assertThat(result.es99()).isGreaterThanOrEqualTo(result.var99());
    }

    @Test
    @DisplayName("Short position (negative quantity) is handled correctly and produces valid metrics")
    void testNegativePositionHandled() {
        Position shortPosition = new Position("pos-short", "TSLA", Position.InstrumentType.EQUITY,
                -50, 800.0, -40000.0);
        Portfolio shortPortfolio = new Portfolio("port-short", "owner-2", List.of(shortPosition), "USD");

        Map<String, Object> shortResponse = Map.of(
                "var95", 900.0,
                "var99", 1400.0,
                "es95", 1100.0,
                "es99", 1650.0,
                "pnl_percentiles", Map.of("5.0", 1200.0, "95.0", -1100.0)
        );

        when(valueOperations.get(anyString())).thenReturn(null);
        when(portfolioService.getPortfolio("port-short")).thenReturn(shortPortfolio);

        when(monteCarloWebClient.post()).thenReturn(requestBodyUriSpec);
        when(requestBodyUriSpec.uri("/simulate")).thenReturn(requestBodySpec);
        when(requestBodySpec.bodyValue(any())).thenReturn(requestBodySpec);
        when(requestBodySpec.retrieve()).thenReturn(responseSpec);
        when(responseSpec.bodyToMono(Map.class)).thenReturn(Mono.just(shortResponse));

        RiskMetrics result = riskCalculationService.computeRiskMetrics("port-short");

        assertThat(result).isNotNull();
        assertThat(result.var95()).isGreaterThan(0);
        assertThat(result.var99()).isGreaterThanOrEqualTo(result.var95());
    }
}
