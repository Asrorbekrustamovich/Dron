package com.dron.project

import android.Manifest
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.ServiceConnection
import android.content.pm.PackageManager
import android.graphics.SurfaceTexture
import android.os.Build
import android.os.Bundle
import android.os.IBinder
import android.util.Log
import android.view.Surface
import android.view.TextureView
import android.widget.SeekBar
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import com.dron.project.databinding.ActivityMainBinding
import com.dron.project.sdk.DronDetectionService
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

class MainActivity : AppCompatActivity() {

    private val TAG = "MainActivity"

    private lateinit var binding: ActivityMainBinding
    
    // Service Binding
    private var detectionService: DronDetectionService? = null
    private var isBound = false

    // UI state mirror
    private var isDroneConnected = false
    private var isStreamActive = false
    private var cooldownTimeMs = 2000L
    private var activeSurface: Surface? = null

    private val requiredPermissions = arrayOf(
        Manifest.permission.ACCESS_FINE_LOCATION,
        Manifest.permission.ACCESS_COARSE_LOCATION,
        Manifest.permission.INTERNET,
        Manifest.permission.ACCESS_NETWORK_STATE,
        Manifest.permission.CAMERA,
        Manifest.permission.READ_EXTERNAL_STORAGE,
        Manifest.permission.WRITE_EXTERNAL_STORAGE
    )

    private val permissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { permissions ->
        val allGranted = permissions.entries.all { it.value }
        if (allGranted) {
            logToConsole("[System] Barcha ruxsatnomalar olindi.")
            setupForegroundServiceConnection()
        } else {
            logToConsole("[Warning] Ba'zi ruxsatnomalar rad etildi. Tizim to'liq ishlamasligi mumkin.")
            setupForegroundServiceConnection()
        }
    }

    private val serviceConnection = object : ServiceConnection {
        override fun onServiceConnected(name: ComponentName?, service: IBinder?) {
            Log.d(TAG, "onServiceConnected")
            val binder = service as DronDetectionService.LocalBinder
            detectionService = binder.getService()
            isBound = true
            setupServiceListeners()
        }

        override fun onServiceDisconnected(name: ComponentName?) {
            Log.d(TAG, "onServiceDisconnected")
            detectionService = null
            isBound = false
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        logToConsole("[Tizim] Hello Stream Mode yuklandi. AI serverda ishlaydi.")

        // Listen for DJI SDK initialization logs from Application class
        MyApplication.setLogCallback { message ->
            runOnUiThread {
                logToConsole(message)
            }
        }

        setupUIControls()
        checkPermissions()
    }

    override fun onStart() {
        super.onStart()
        // Automatically bind to the service if it's running
        val intent = Intent(this, DronDetectionService::class.java)
        bindService(intent, serviceConnection, Context.BIND_AUTO_CREATE)
    }

    override fun onStop() {
        super.onStop()
        if (isBound) {
            detectionService?.setServiceListener(null)
            unbindService(serviceConnection)
            isBound = false
        }
    }

    private fun checkPermissions() {
        val missingPermissions = requiredPermissions.filter {
            ContextCompat.checkSelfPermission(this, it) != PackageManager.PERMISSION_GRANTED
        }

        if (missingPermissions.isNotEmpty()) {
            logToConsole("[System] Ruxsatnomalar so'ralmoqda...")
            permissionLauncher.launch(missingPermissions.toTypedArray())
        } else {
            logToConsole("[System] Barcha ruxsatnomalar oldindan berilgan.")
            setupForegroundServiceConnection()
        }
    }

    private fun setupForegroundServiceConnection() {
        // Service starts or binds here
        logToConsole("[System] Ulanish jarayoni boshlandi...")
    }

    private fun setupUIControls() {
        binding.etApiUrl.setText("https://skyscan.uz/upload") // Standart API Server

        // Stream toggle (was Detection toggle)
        binding.switchActive.setOnCheckedChangeListener { _, isChecked ->
            isStreamActive = isChecked
            val intent = Intent(this, DronDetectionService::class.java)
            
            if (isChecked) {
                logToConsole("[Stream] Yoqildi. Kadrlar serverga stream qilinadi.")
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    startForegroundService(intent)
                } else {
                    startService(intent)
                }
                
                // Bind to update config
                if (!isBound) {
                    bindService(intent, serviceConnection, Context.BIND_AUTO_CREATE)
                } else {
                    setupServiceListeners()
                }
            } else {
                logToConsole("[Stream] O'chirildi.")
                // Stop service
                stopService(intent)
                if (isBound) {
                    unbindService(serviceConnection)
                    isBound = false
                }
                detectionService = null
                binding.overlayView.clear()
            }
        }

        // Threshold Slider — now used as JPEG quality (repurposed)
        binding.sbThreshold.setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
            override fun onProgressChanged(seekBar: SeekBar?, progress: Int, fromUser: Boolean) {
                val value = progress.toFloat() / 100f
                binding.tvThresholdVal.text = String.format(Locale.US, "%.2f", value)
            }

            override fun onStartTrackingTouch(seekBar: SeekBar?) {}
            override fun onStopTrackingTouch(seekBar: SeekBar?) {}
        })

        // Cooldown Slider — interval between frame sends
        binding.sbCooldown.setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
            override fun onProgressChanged(seekBar: SeekBar?, progress: Int, fromUser: Boolean) {
                val sec = progress.coerceAtLeast(1)
                cooldownTimeMs = sec.toLong() * 1000L
                binding.tvCooldownVal.text = "${sec}s"
                if (isBound) {
                    detectionService?.cooldownTimeMs = cooldownTimeMs
                }
            }

            override fun onStartTrackingTouch(seekBar: SeekBar?) {}
            override fun onStopTrackingTouch(seekBar: SeekBar?) {
                logToConsole("[Stream] Yuborish oralig'i: ${cooldownTimeMs / 1000}s")
            }
        })

        // FPV Viewport stream setup
        binding.fpvTextureView.surfaceTextureListener = object : TextureView.SurfaceTextureListener {
            override fun onSurfaceTextureAvailable(surfaceTexture: SurfaceTexture, width: Int, height: Int) {
                activeSurface = Surface(surfaceTexture)
                logToConsole("[FPV] Ekran video yuzasi yaratildi.")
                triggerFPVStream()
            }

            override fun onSurfaceTextureSizeChanged(surface: SurfaceTexture, width: Int, height: Int) {
                triggerFPVStream()
            }

            override fun onSurfaceTextureDestroyed(surfaceTexture: SurfaceTexture): Boolean {
                activeSurface?.release()
                activeSurface = null
                logToConsole("[FPV] Ekran video yuzasi yo'q qilindi.")
                return true
            }

            override fun onSurfaceTextureUpdated(surface: SurfaceTexture) {}
        }
    }

    private fun setupServiceListeners() {
        val service = detectionService ?: return
        
        // Sync configuration variables
        if (MyApplication.isDJISDKAvailable) {
            binding.tvStatusSdk.text = "SDK: OK"
            binding.tvStatusSdk.setTextColor(ContextCompat.getColor(this, R.color.text_white))
            binding.tvStatusSdk.setBackgroundResource(R.drawable.badge_bg_connected)
        }
        
        service.apiUrl = binding.etApiUrl.text.toString().trim()
        service.cooldownTimeMs = cooldownTimeMs

        // Set the callback listener
        service.setServiceListener(object : DronDetectionService.ServiceListener {
            override fun onLogReceived(message: String) {
                runOnUiThread { logToConsole(message) }
            }

            override fun onTelemetryUpdated(latitude: Double, longitude: Double, altitude: Double) {
                runOnUiThread {
                    binding.tvTelemetryLat.text = String.format(Locale.US, "Latitude: %.8f", latitude)
                    binding.tvTelemetryLon.text = String.format(Locale.US, "Longitude: %.8f", longitude)
                    binding.tvTelemetryAlt.text = String.format(Locale.US, "Altitude: %.1f m", altitude)
                    
                    if (isDroneConnected && latitude != 0.0 && longitude != 0.0) {
                        binding.tvStatusGps.text = "GPS: Lock"
                        binding.tvStatusGps.setTextColor(ContextCompat.getColor(this@MainActivity, R.color.text_white))
                        binding.tvStatusGps.setBackgroundResource(R.drawable.badge_bg_connected)
                    } else {
                        binding.tvStatusGps.text = "GPS: Off"
                        binding.tvStatusGps.setTextColor(ContextCompat.getColor(this@MainActivity, R.color.rose_alert))
                        binding.tvStatusGps.setBackgroundResource(R.drawable.badge_bg_disconnected)
                    }
                }
            }

            override fun onConnectionStatusChanged(connected: Boolean) {
                runOnUiThread {
                    if (connected != isDroneConnected) {
                        isDroneConnected = connected
                        updateDroneConnectionUI(connected)
                        
                        // Automatically turn on the switch when connected
                        if (connected && !binding.switchActive.isChecked) {
                            binding.switchActive.isChecked = true
                        }
                    }
                }
            }

            override fun onFrameStreamed(uploadNumber: Int) {
                runOnUiThread {
                    binding.tvStreamBadge.text = "STREAM: #$uploadNumber"
                }
            }
        })

        // If the service was already active, update UI state
        if (!binding.switchActive.isChecked) {
            isStreamActive = true
            binding.switchActive.isChecked = true
        }
        
        // Trigger FPV preview immediately if surface exists
        triggerFPVStream()
    }

    private fun updateDroneConnectionUI(connected: Boolean) {
        if (connected) {
            logToConsole("[Drone] Mavic 3T ulandi!")
            binding.tvStatusDrone.text = "Drone: OK"
            binding.tvStatusDrone.setTextColor(ContextCompat.getColor(this, R.color.text_white))
            binding.tvStatusDrone.setBackgroundResource(R.drawable.badge_bg_connected)
            
            binding.tvStreamBadge.text = "STREAM: ACTIVE"
            binding.tvStreamBadge.setBackgroundResource(R.drawable.badge_bg_connected)
            
            triggerFPVStream()
        } else {
            logToConsole("[Drone] Mavic 3T uzildi.")
            binding.tvStatusDrone.text = "Drone: Off"
            binding.tvStatusDrone.setTextColor(ContextCompat.getColor(this, R.color.rose_alert))
            binding.tvStatusDrone.setBackgroundResource(R.drawable.badge_bg_disconnected)
            
            binding.tvStatusGps.text = "GPS: Off"
            binding.tvStatusGps.setTextColor(ContextCompat.getColor(this, R.color.rose_alert))
            binding.tvStatusGps.setBackgroundResource(R.drawable.badge_bg_disconnected)
            
            binding.overlayView.clear()
            
            binding.tvStreamBadge.text = "STREAM: OFF"
            binding.tvStreamBadge.setBackgroundResource(R.drawable.badge_bg_disconnected)
        }
    }

    private fun triggerFPVStream() {
        val surface = activeSurface ?: return
        val helper = detectionService?.cameraStreamHelper ?: return
        if (isDroneConnected) {
            try {
                helper.startFPVStream(
                    surface,
                    binding.fpvTextureView.width,
                    binding.fpvTextureView.height
                )
            } catch (e: Exception) {
                Log.e(TAG, "Error starting FPV stream: ${e.message}", e)
            }
        }
    }

    private fun logToConsole(message: String) {
        runOnUiThread {
            val sdf = SimpleDateFormat("HH:mm:ss", Locale.getDefault())
            val timestamp = sdf.format(Date())
            val logLine = "\n[$timestamp] $message"
            binding.tvConsoleLog.append(logLine)
            
            // Auto scroll to bottom
            binding.consoleScrollView.post {
                binding.consoleScrollView.fullScroll(android.view.View.FOCUS_DOWN)
            }
        }
    }
}
