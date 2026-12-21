package com.aashu.quantuminfinity

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class SmcChartDataTest {
    @Test
    fun buildsOverlaySeriesFromStandaloneDeltaCandles() {
        val candles = List(240) { index ->
            val close = 100.0 + index * 0.2 + kotlin.math.sin(index / 5.0)
            MarketCandle(close - 0.1, close + 0.8, close - 0.7, close, 10.0)
        }
        val chart = SmcChartData.fromCandles(candles)
        assertNotNull(chart)
        assertEquals(candles.size, chart!!.candles.size)
        assertEquals(candles.size, chart.structure.size)
        assertEquals(candles.size, chart.ema20.size)
        assertEquals(candles.size, chart.ema50.size)
        assertEquals(candles.size, chart.rsi14.size)
        assertEquals(candles.size, chart.atr14.size)
        assertTrue(chart.ema20.last() != null)
        assertTrue(chart.ema50.last() != null)
        assertTrue(chart.rsi14.last() != null)
        assertTrue(chart.atr14.last() != null)
    }

    @Test
    fun refusesInsufficientOrInvalidCandles() {
        assertNull(SmcChartData.fromCandles(List(19) { MarketCandle(100.0, 101.0, 99.0, 100.0) }))
        val invalid = List(30) { MarketCandle(100.0, 99.0, 98.0, 98.5) }
        assertNull(SmcChartData.fromCandles(invalid))
    }
}
