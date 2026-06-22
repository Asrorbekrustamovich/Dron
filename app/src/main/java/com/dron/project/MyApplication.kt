package com.dron.project

import android.app.Application
import android.content.Context
import android.util.Log
import dji.v5.common.error.IDJIError
import dji.v5.common.register.DJISDKInitEvent
import dji.v5.manager.interfaces.SDKManagerCallback
import dji.v5.manager.SDKManager

class MyApplication : Application() {

    companion object {
        var isDJISDKAvailable = false
            private set
            
        private val logCache = StringBuilder()
        private var logCallback: ((String) -> Unit)? = null
        
        fun setLogCallback(callback: ((String) -> Unit)?) {
            this.logCallback = callback
            if (callback != null && logCache.isNotEmpty()) {
                callback(logCache.toString())
            }
        }
        
        fun logSdkMsg(msg: String) {
            Log.d("MyApplication", msg)
            if (logCache.isNotEmpty()) {
                logCache.append("\n")
            }
            logCache.append(msg)
            logCallback?.invoke(msg)
        }
    }

    private val TAG = "MyApplication"

    override fun attachBaseContext(base: Context) {
        super.attachBaseContext(base)
        try {
            // Install DJI SDK helper (Required for SDK v5.10.0+ to load native .so libs)
            com.cySdkyc.clx.Helper.install(this)
            logSdkMsg("[SDK] DJI Helper.install muvaffaqiyatli yakunlandi.")
        } catch (e: Throwable) {
            logSdkMsg("[SDK] DJI Helper.install xatosi: ${e.message}")
        }
    }

    override fun onCreate() {
        super.onCreate()
        try {
            initDJISDK()
        } catch (e: Throwable) {
            logSdkMsg("[SDK] DJI SDK init xatosi: ${e.message}")
            isDJISDKAvailable = false
        }
    }

    private fun initDJISDK() {
        logSdkMsg("[SDK] DJI Mobile SDK V5 faollashtirilmoqda...")
        
        try {
            SDKManager.getInstance().init(this, object : SDKManagerCallback {
                override fun onInitProcess(event: DJISDKInitEvent?, totalProgress: Int) {
                    logSdkMsg("[SDK] SDK jarayoni: event = $event, progress = $totalProgress%")
                    
                    if (event == DJISDKInitEvent.INITIALIZE_COMPLETE) {
                        logSdkMsg("[SDK] SDK yuklandi, App Key ro'yxatdan o'tkazilmoqda...")
                        try {
                            SDKManager.getInstance().registerApp()
                        } catch (e: Exception) {
                            logSdkMsg("[SDK] SDK ro'yxatdan o'tish xatosi: ${e.message}")
                        }
                    }
                }

                override fun onRegisterSuccess() {
                    logSdkMsg("[SDK] DJI SDK ro'yxatdan o'tish muvaffaqiyatli yakunlandi!")
                    isDJISDKAvailable = true
                }

                override fun onRegisterFailure(error: IDJIError?) {
                    val errMsg = error?.description() ?: "Noma'lum ro'yxatdan o'tish xatosi"
                    logSdkMsg("[SDK Xatolik] DJI SDK ro'yxatdan o'ta olmadi: $errMsg (kod: ${error?.errorCode()})")
                }

                override fun onProductConnect(productId: Int) {
                    logSdkMsg("[SDK] Dron ulandi. Mahsulot ID: $productId")
                }

                override fun onProductDisconnect(productId: Int) {
                    logSdkMsg("[SDK] Dron uzildi. Mahsulot ID: $productId")
                }

                override fun onProductChanged(productId: Int) {
                    logSdkMsg("[SDK] Dron turi o'zgardi. Mahsulot ID: $productId")
                }

                override fun onDatabaseDownloadProgress(current: Long, total: Long) {
                    // Database download progress logs omitted to avoid spamming the console
                }
            })
        } catch (e: Throwable) {
            logSdkMsg("[SDK Xatolik] SDKManager init xatosi: ${e.message}")
            isDJISDKAvailable = false
        }
    }
}
