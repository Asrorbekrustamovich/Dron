package com.dron.project.sdk

import android.util.Log
import dji.v5.manager.intelligent.AutoSensingTarget
import dji.v5.manager.intelligent.IntelligentFlightManager
import dji.v5.manager.interfaces.IIntelligentFlightManager

class AutoSensingHelper {
    private val TAG = "AutoSensingHelper"
    private var intelligentFlightManager: IIntelligentFlightManager? = null

    interface TrackingCallback {
        fun onTargetsDetected(targets: List<AutoSensingTarget>)
    }

    private var trackingCallback: TrackingCallback? = null

    private val autoSensingListener = object : dji.v5.manager.intelligent.AutoSensingInfoListener {
        override fun onAutoSensingInfoUpdate(info: dji.v5.manager.intelligent.AutoSensingInfo) {
            val targets = info.targets ?: emptyList()
            trackingCallback?.onTargetsDetected(targets)
        }
    }

    init {
        try {
            intelligentFlightManager = IntelligentFlightManager.getInstance()
        } catch (e: Throwable) {
            Log.e(TAG, "Failed to get IntelligentFlightManager: ${e.message}")
        }
    }

    fun setTrackingCallback(callback: TrackingCallback) {
        this.trackingCallback = callback
    }

    fun startSensing() {
        Log.i(TAG, "Starting AutoSensing...")
        try {
            intelligentFlightManager?.addAutoSensingInfoListener(autoSensingListener)
            intelligentFlightManager?.startAutoSensing(null)
        } catch (e: Throwable) {
            Log.e(TAG, "Error starting AutoSensing: ${e.message}")
        }
    }

    fun stopSensing() {
        Log.i(TAG, "Stopping AutoSensing...")
        try {
            intelligentFlightManager?.removeAutoSensingInfoListener(autoSensingListener)
            intelligentFlightManager?.stopAutoSensing(null)
        } catch (e: Throwable) {
            Log.e(TAG, "Error stopping AutoSensing: ${e.message}")
        }
    }
}
