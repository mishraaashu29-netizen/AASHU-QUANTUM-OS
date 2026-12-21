package com.aashu.quantuminfinity

import org.junit.Assert.assertTrue
import org.junit.Test

class LocalMarketResearchTest {
    @Test
    fun blocksInsufficientHistory() {
        val candles = List(59) { MarketCandle(100.0, 101.0, 99.0, 100.0) }
        val report = LocalMarketResearch.analyze("BTCUSD", "5m", candles)
        assertTrue(report.contains("WAIT · INSUFFICIENT DATA"))
    }

    @Test
    fun blocksInvalidOhlc() {
        val candles = List(60) { MarketCandle(100.0, 99.0, 98.0, 98.5) }
        val report = LocalMarketResearch.analyze("BTCUSD", "5m", candles)
        assertTrue(report.contains("WAIT · INVALID OHLC"))
    }

    @Test
    fun reportsIndicatorsOnlyForValidHistory() {
        val candles = List(60) { MarketCandle(100.0, 101.0, 99.0, 100.0) }
        val report = LocalMarketResearch.analyze("BTCUSD", "5m", candles)
        assertTrue(report.contains("LOCAL OHLC RESEARCH"))
        assertTrue(report.contains("EMA20:"))
        assertTrue(report.contains("RSI14:"))
        assertTrue(report.contains("No entry, stop or target generated"))
    }
}
