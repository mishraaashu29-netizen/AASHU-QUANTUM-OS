package com.aashu.quantuminfinity

import android.accessibilityservice.AccessibilityService
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.os.Build
import android.view.accessibility.AccessibilityEvent

/**
 * Opt-in foreground-app detector. It checks only the foreground package name;
 * it does not read screen text, capture screenshots, click, or place orders.
 */
class TradingAppWatchService : AccessibilityService() {
    private var lastNotifiedPackage: String? = null
    private var lastNotificationAt: Long = 0L

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        if (event?.eventType != AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED) return
        val foregroundPackage = event.packageName?.toString() ?: return
        if (foregroundPackage == packageName) {
            lastNotifiedPackage = null
            return
        }

        val prefs = getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val targetPackage = prefs.getString(KEY_TARGET_PACKAGE, "").orEmpty().trim()
        if (targetPackage.isBlank() || foregroundPackage != targetPackage) return

        val now = System.currentTimeMillis()
        if (lastNotifiedPackage == foregroundPackage && now - lastNotificationAt < 60_000L) return
        lastNotifiedPackage = foregroundPackage
        lastNotificationAt = now
        showResearchNotification()
    }

    private fun showResearchNotification() {
        val manager = getSystemService(NotificationManager::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            manager.createNotificationChannel(
                NotificationChannel(CHANNEL_ID, "Trading app assistant", NotificationManager.IMPORTANCE_DEFAULT)
            )
        }
        val openApp = Intent(this, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP
            putExtra(EXTRA_OPEN_RESEARCH, true)
        }
        val pendingIntent = PendingIntent.getActivity(
            this, 8102, openApp,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            android.app.Notification.Builder(this, CHANNEL_ID)
        } else {
            @Suppress("DEPRECATION") android.app.Notification.Builder(this)
        }
        val notification = builder
            .setSmallIcon(android.R.drawable.ic_menu_view)
            .setContentTitle("AASHU AI Research तैयार है")
            .setContentText("चार्ट का screenshot खुद साझा करके सुरक्षित analysis शुरू करें।")
            .setContentIntent(pendingIntent)
            .setAutoCancel(true)
            .build()
        manager.notify(NOTIFICATION_ID, notification)
    }

    override fun onInterrupt() = Unit

    companion object {
        const val PREFS = "aashu_quantum_preferences"
        const val KEY_TARGET_PACKAGE = "trading_target_package"
        const val EXTRA_OPEN_RESEARCH = "open_research"
        private const val CHANNEL_ID = "trading_app_assistant"
        private const val NOTIFICATION_ID = 8102
    }
}
