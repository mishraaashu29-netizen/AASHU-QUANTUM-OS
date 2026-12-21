package com.aashu.quantuminfinity

import org.junit.Assert.assertTrue
import org.junit.Test

class PortfolioRiskResearchTest {
    @Test
    fun calculatesWeightedHistoricalVolatility() {
        val a = List(45) { i -> val p = 100.0 + i * i * 0.1; MarketCandle(p, p + 1, p - 1, p) }
        val b = List(45) { i -> val p = 200.0 + i * i * 0.15; MarketCandle(p, p + 1, p - 1, p) }
        val report = PortfolioRiskResearch.report(mapOf("AAA" to a, "BBB" to b), listOf(0.6, 0.4))
        assertTrue(report.contains("Estimated daily volatility"))
        assertTrue(report.contains("Annualized volatility"))
    }

    @Test
    fun rejectsWeightsThatDoNotSumToOne() {
        val a = List(40) { MarketCandle(100.0, 101.0, 99.0, 100.0) }
        val report = PortfolioRiskResearch.report(mapOf("AAA" to a, "BBB" to a), listOf(0.2, 0.2))
        assertTrue(report.contains("weights must sum"))
    }
}
