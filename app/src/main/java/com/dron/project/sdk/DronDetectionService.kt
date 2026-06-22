package com.dron.project.sdk

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.ImageFormat
import android.graphics.Rect
import android.graphics.YuvImage
import android.os.Binder
import android.os.Build
import android.os.IBinder
import android.util.Log
import androidx.core.app.NotificationCompat
import com.dron.project.MyApplication
import com.dron.project.net.NetworkHelper
import dji.sdk.keyvalue.key.KeyTools
import dji.sdk.keyvalue.key.ProductKey
import dji.v5.common.callback.CommonCallbacks
import dji.v5.manager.KeyManager
import java.io.ByteArrayOutputStream
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicBoolean

/**
 * Foreground Service that streams drone camera frames + telemetry to the web server.
 * NO local AI detection — all detection is done server-side.
 * This keeps the controller cool and lightweight.
 */
class DronDetectionService : Service() {

    private val TAG = "DronDetectionService"
    private val CHANNEL_ID = "dron_service_channel"
    private val NOTIFICATION_ID = 1001

    private val binder = LocalBinder()
    private var listener: ServiceListener? = null
    private lateinit var executorService: ExecutorService

    // SDK Helpers (no PersonDetector — AI is on the server now)
    val telemetryHelper = TelemetryHelper()
    val cameraStreamHelper = CameraStreamHelper()
    private val networkHelper = NetworkHelper()

    // Configuration / State
    var apiUrl: String = "https://skyscan.uz/upload"
    var cooldownTimeMs = 2000L  // Send a frame every 2 seconds
    private var lastUploadTimeMs = 0L
    private var isDroneConnected = false
    private val isProcessingFrame = AtomicBoolean(false)
    private var djiConnectionListener: CommonCallbacks.KeyListener<Boolean>? = null
    private var isDJILinked = false
    private var frameCount = 0
    private var uploadCount = 0

    interface ServiceListener {
        fun onLogReceived(message: String)
        fun onTelemetryUpdated(latitude: Double, longitude: Double, altitude: Double)
        fun onConnectionStatusChanged(connected: Boolean)
        fun onFrameStreamed(uploadNumber: Int)
    }

    inner class LocalBinder : Binder() {
        fun getService(): DronDetectionService = this@DronDetectionService
    }

    override fun onCreate() {
        super.onCreate()
        Log.i(TAG, "onCreate: Starting Foreground Service (Stream Mode)")
        executorService = Executors.newSingleThreadExecutor()

        createNotificationChannel()
        startForeground(NOTIFICATION_ID, buildNotification("Dron bilan ulanish kutilmoqda..."))

        setupDJILinking()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        Log.i(TAG, "onStartCommand: Service started")
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder {
        Log.i(TAG, "onBind: MainActivity bound to service")
        return binder
    }

    fun setServiceListener(listener: ServiceListener?) {
        this.listener = listener
        if (!isDJILinked) {
            setupDJILinking()
        }
        // Sync current state to new listener
        listener?.onConnectionStatusChanged(isDroneConnected)
        if (isDroneConnected) {
            listener?.onTelemetryUpdated(
                telemetryHelper.currentLatitude,
                telemetryHelper.currentLongitude,
                telemetryHelper.currentAltitude
            )
        }
    }

    private fun setupDJILinking() {
        if (isDJILinked) return
        if (!MyApplication.isDJISDKAvailable) {
            logToConsole("[SDK] DJI SDK ro'yxatdan o'tishi kutilmoqda...")
            return
        }

        try {
            // Listen for Product Connection status
            val connectionKey = KeyTools.createKey(ProductKey.KeyConnection)
            djiConnectionListener = CommonCallbacks.KeyListener<Boolean> { _, newValue ->
                val connected = newValue ?: false
                if (connected != isDroneConnected) {
                    isDroneConnected = connected
                    handleDroneConnectionChange(connected)
                }
            }
            KeyManager.getInstance().listen(connectionKey, this, djiConnectionListener!!)

            // Setup telemetry updates
            telemetryHelper.setListener(object : TelemetryHelper.TelemetryListener {
                override fun onLocationUpdate(latitude: Double, longitude: Double, altitude: Double) {
                    listener?.onTelemetryUpdated(latitude, longitude, altitude)
                }
            })

            // Setup camera frame interception
            cameraStreamHelper.setFrameCallback(object : CameraStreamHelper.FrameCallback {
                override fun onFrameReceived(frameData: ByteArray, width: Int, height: Int) {
                    processVideoFrame(frameData, width, height)
                }
            })
            
            isDJILinked = true
            logToConsole("[SDK] DJI SDK ulanishlari sozlandi (Stream rejimi).")
        } catch (e: Throwable) {
            Log.e(TAG, "setupDJILinking failed: ${e.message}", e)
            logToConsole("[SDK] DJI SDK ulanishda xato: ${e.message}")
        }
    }

    private fun handleDroneConnectionChange(connected: Boolean) {
        isDroneConnected = connected
        listener?.onConnectionStatusChanged(connected)

        if (connected) {
            logToConsole("[Drone] Mavic 3T ulandi! Stream boshlandi.")
            updateNotification("Dron ulandi. Kadrlar serverga stream qilinmoqda...")
            
            telemetryHelper.startTracking()
            try {
                cameraStreamHelper.startFrameInterception()
            } catch (e: Throwable) {
                Log.e(TAG, "Fatal starting frame interception: ${e.message}")
            }
        } else {
            logToConsole("[Drone] Mavic 3T uzildi.")
            updateNotification("Dron uzildi. Qayta ulanish kutilmoqda...")
            
            telemetryHelper.stopTracking()
            try {
                cameraStreamHelper.stopFrameInterception()
            } catch (e: Throwable) {
                Log.e(TAG, "Fatal stopping frame interception: ${e.message}")
            }
            listener?.onTelemetryUpdated(0.0, 0.0, 0.0)
        }
    }

    /**
     * Process video frame: NO AI detection here!
     * Just capture a frame every N seconds and send it to the server.
     * Server handles all AI processing.
     */
    private fun processVideoFrame(frameData: ByteArray, width: Int, height: Int) {
        // Time-based throttle: only send a frame every cooldownTimeMs
        val currentTime = System.currentTimeMillis()
        if (currentTime - lastUploadTimeMs < cooldownTimeMs) {
            return  // Skip this frame — too soon
        }
        
        if (isProcessingFrame.compareAndSet(false, true)) {
            executorService.execute {
                try {
                    frameCount++
                    
                    val bitmap = nv21ToBitmap(frameData, width, height)
                    if (bitmap != null) {
                        lastUploadTimeMs = currentTime
                        streamFrameToServer(bitmap)
                    }
                } catch (e: Exception) {
                    Log.e(TAG, "Error processing frame: ${e.message}", e)
                } finally {
                    isProcessingFrame.set(false)
                }
            }
        }
    }

    /**
     * Compress frame to JPEG and upload to server with telemetry data.
     */
    private fun streamFrameToServer(bitmap: Bitmap) {
        val out = ByteArrayOutputStream()
        bitmap.compress(Bitmap.CompressFormat.JPEG, 75, out)
        val jpegBytes = out.toByteArray()

        val lat = telemetryHelper.currentLatitude
        val lon = telemetryHelper.currentLongitude
        val alt = telemetryHelper.currentAltitude
        val currentTime = System.currentTimeMillis()

        uploadCount++
        
        networkHelper.uploadDetection(
            apiUrl,
            jpegBytes,
            lat,
            lon,
            alt,
            currentTime,
            object : NetworkHelper.UploadCallback {
                override fun onSuccess(responseMessage: String) {
                    if (uploadCount % 10 == 0) {
                        logToConsole("[Stream] Kadr #$uploadCount serverga yuborildi. ($lat, $lon)")
                    }
                    listener?.onFrameStreamed(uploadCount)
                }

                override fun onFailure(errorMessage: String) {
                    logToConsole("[Stream Xatolik] $errorMessage")
                }
            }
        )
    }

    private fun nv21ToBitmap(nv21: ByteArray, width: Int, height: Int): Bitmap? {
        return try {
            val yuvImage = YuvImage(nv21, ImageFormat.NV21, width, height, null)
            val out = ByteArrayOutputStream()
            yuvImage.compressToJpeg(Rect(0, 0, width, height), 80, out)
            val imageBytes = out.toByteArray()
            BitmapFactory.decodeByteArray(imageBytes, 0, imageBytes.size)
        } catch (e: Exception) {
            Log.e(TAG, "Failed to convert NV21 to Bitmap: ${e.message}")
            null
        }
    }

    private fun logToConsole(message: String) {
        Log.i(TAG, message)
        listener?.onLogReceived(message)
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val serviceChannel = NotificationChannel(
                CHANNEL_ID,
                "SkyScan AI Monitoring Channel",
                NotificationManager.IMPORTANCE_LOW
            )
            val manager = getSystemService(NotificationManager::class.java)
            manager?.createNotificationChannel(serviceChannel)
        }
    }

    private fun buildNotification(contentText: String): Notification {
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setContentTitle("Hello Stream Faol")
            .setContentText(contentText)
            .setSmallIcon(android.R.drawable.ic_menu_compass)
            .setOngoing(true)
            .build()
    }

    private fun updateNotification(contentText: String) {
        val manager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        manager.notify(NOTIFICATION_ID, buildNotification(contentText))
    }

    override fun onDestroy() {
        super.onDestroy()
        Log.i(TAG, "onDestroy: Stopping service")
        
        djiConnectionListener?.let {
            try {
                val connectionKey = KeyTools.createKey(ProductKey.KeyConnection)
                KeyManager.getInstance().cancelListen(connectionKey, it)
            } catch (e: Throwable) {
                Log.e(TAG, "Failed to remove connection key listener: ${e.message}")
            }
        }

        telemetryHelper.stopTracking()
        try {
            cameraStreamHelper.stopFrameInterception()
        } catch (e: Throwable) {
            Log.e(TAG, "Error stopping frame: ${e.message}")
        }
        
        executorService.shutdown()
        stopForeground(true)
    }
}
