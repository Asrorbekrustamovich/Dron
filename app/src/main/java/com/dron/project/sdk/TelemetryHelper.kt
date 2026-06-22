package com.dron.project.sdk

import android.util.Log
import dji.sdk.keyvalue.key.FlightControllerKey
import dji.sdk.keyvalue.key.KeyTools
import dji.sdk.keyvalue.value.common.LocationCoordinate3D
import dji.v5.common.callback.CommonCallbacks
import dji.v5.manager.KeyManager

class TelemetryHelper {

    private val TAG = "TelemetryHelper"
    private var isListening = false
    private val locationKey = KeyTools.createKey(FlightControllerKey.KeyAircraftLocation3D)

    // Current coordinates of the drone
    var currentLatitude: Double = 0.0
        private set
    var currentLongitude: Double = 0.0
        private set
    var currentAltitude: Double = 0.0
        private set

    // Callback interface for UI updates
    interface TelemetryListener {
        fun onLocationUpdate(latitude: Double, longitude: Double, altitude: Double)
    }

    private var uiListener: TelemetryListener? = null

    fun setListener(listener: TelemetryListener) {
        this.uiListener = listener
    }

    fun startTracking() {
        if (isListening) return
        
        Log.i(TAG, "Starting telemetry tracking...")
        try {
            KeyManager.getInstance().listen(locationKey, this, CommonCallbacks.KeyListener<LocationCoordinate3D> { oldValue, newValue ->
                if (newValue != null) {
                    currentLatitude = newValue.latitude
                    currentLongitude = newValue.longitude
                    currentAltitude = newValue.altitude
                    
                    uiListener?.onLocationUpdate(currentLatitude, currentLongitude, currentAltitude)
                    Log.v(TAG, "Location updated: Lat=$currentLatitude, Lon=$currentLongitude, Alt=$currentAltitude")
                }
            })
            isListening = true
        } catch (e: Exception) {
            Log.e(TAG, "Error starting telemetry: ${e.message}", e)
        } catch (e: Error) {
            Log.e(TAG, "Fatal error starting telemetry: ${e.message}", e)
        }
    }

    fun stopTracking() {
        if (!isListening) return
        Log.i(TAG, "Stopping telemetry tracking...")
        try {
            KeyManager.getInstance().cancelListen(this)
        } catch (e: Exception) {
            Log.e(TAG, "Error stopping telemetry: ${e.message}", e)
        } catch (e: Error) {
            Log.e(TAG, "Fatal error stopping telemetry: ${e.message}", e)
        }
        isListening = false
    }
}
