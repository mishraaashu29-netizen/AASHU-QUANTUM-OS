package com.aashu.quantuminfinity

import org.junit.Assert.assertTrue
import org.junit.Test

class CorrelationResearchTest {
    @Test
    fun detectsStrongPositiveCorrelation() {
        val a = List(40) { i -> val p = 100.0 + i * i; MarketCandle(p, p + 1, p - 1, p) }
        val b = List(40) { i -> val p = 200.0 + i * i * 2; MarketCandle(p, p + 1, p - 1, p) }
        val report = CorrelationResearch.report(mapOf("AAA" to a, "BBB" to b))
        assertTrue(report.contains("strong positive"))
    }

    @Test
    fun refusesInsufficientHistory() {
        val a = List(20) { MarketCandle(100.0, 101.0, 99.0, 100.0) }
        val report = CorrelationResearch.report(mapOf("AAA" to a, "BBB" to a))
        assertTrue(report.contains("WAIT"))
    }
}
