package com.aashu.quantuminfinity

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class RuntimePolicyTest {
    @Test
    fun liveOrdersRemainDisabled() {
        assertEquals("PAPER_ONLY", RuntimePolicy.MODE)
        assertFalse(RuntimePolicy.LIVE_ORDERS_ENABLED)
    }
}
