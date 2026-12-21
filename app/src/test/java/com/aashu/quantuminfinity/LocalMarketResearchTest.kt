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
    fun blocksInvalidOhlcAndVolume() {
        val invalidOhlc = List(60) { MarketCandle(100.0, 99.0, 98.0, 98.5) }
        assertTrue(LocalMarketResearch.analyze("BTCUSD", "5m", invalidOhlc).contains("WAIT · INVALID OHLCV"))

        val invalidVolume = List(60) { MarketCandle(100.0, 101.0, 99.0, 100.0, -1.0) }
        assertTrue(LocalMarketResearch.analyze("BTCUSD", "5m", invalidVolume).contains("WAIT · INVALID OHLCV"))
    }

    @Test
    fun reportsIndicatorsOnlyForValidHistory() {
        val candles = List(60) { MarketCandle(100.0, 101.0, 99.0, 100.0) }
        val report = LocalMarketResearch.analyze("BTCUSD", "5m", candles)
        assertTrue(report.contains("LOCAL QUANT RESEARCH"))
        assertTrue(report.contains("EMA20:"))
        assertTrue(report.contains("RSI14:"))
        assertTrue(report.contains("MACD:"))
        assertTrue(report.contains("ATR14:"))
        assertTrue(report.contains("Bollinger(20,2):"))
        assertTrue(report.contains("No entry/SL/target is issued"))
    }
    @Test
    fun aggregatesFiveMinuteCandlesIntoTenAndFiftyMinuteBars() {
        val candles = List(100) { index ->
            MarketCandle(
                open = 100.0 + index,
                high = 102.0 + index,
                low = 99.0 + index,
                close = 101.0 + index,
                volume = 2.0
            )
        }
        val tenMinute = LocalMarketResearch.aggregateCandles(candles, 2)
        val fiftyMinute = LocalMarketResearch.aggregateCandles(candles, 10)

        assertTrue(tenMinute.size == 50)
        assertTrue(fiftyMinute.size == 10)
        assertTrue(tenMinute.first().open == 100.0)
        assertTrue(tenMinute.first().close == 102.0)
        assertTrue(tenMinute.first().high == 103.0)
        assertTrue(tenMinute.first().low == 99.0)
        assertTrue(tenMinute.first().volume == 4.0)
    }

}
