package com.dron.project.sdk

import android.util.Log
import android.view.Surface
import dji.sdk.keyvalue.value.common.ComponentIndexType
import dji.v5.manager.datacenter.MediaDataCenter
import dji.v5.manager.interfaces.ICameraStreamManager
import dji.v5.manager.interfaces.ICameraStreamManager.CameraFrameListener
import dji.v5.manager.interfaces.ICameraStreamManager.FrameFormat

class CameraStreamHelper {

    private val TAG = "CameraStreamHelper"
    private var isFrameListening = false
    private val cameraIndex = ComponentIndexType.LEFT_OR_MAIN

    // Callback for video frames
    interface FrameCallback {
        fun onFrameReceived(frameData: ByteArray, width: Int, height: Int)
    }

    private var frameCallback: FrameCallback? = null
    
    private val djiFrameListener = object : CameraFrameListener {
        override fun onFrame(
            frameData: ByteArray,
            offset: Int,
            length: Int,
            width: Int,
            height: Int,
            format: FrameFormat
        ) {
            val actualData = if (offset == 0 && length == frameData.size) {
                frameData
            } else {
                val data = ByteArray(length)
                System.arraycopy(frameData, offset, data, 0, length)
                data
            }
            frameCallback?.onFrameReceived(actualData, width, height)
        }
    }

    fun setFrameCallback(callback: FrameCallback) {
        this.frameCallback = callback
    }

    /**
     * Links a Surface (from a TextureView or SurfaceView) to show the live FPV stream.
     */
    fun startFPVStream(surface: Surface, width: Int, height: Int) {
        try {
            Log.i(TAG, "Starting FPV stream on Surface: ${width}x${height}")
            // Display stream on surface
            MediaDataCenter.getInstance().cameraStreamManager.putCameraStreamSurface(
                cameraIndex,
                surface,
                width,
                height,
                ICameraStreamManager.ScaleType.values()[0]
            )
        } catch (e: Throwable) {
            Log.e(TAG, "Fatal error starting FPV stream: ${e.message}", e)
        }
    }

    /**
     * Starts receiving raw video frames.
     */
    fun startFrameInterception() {
        if (isFrameListening) return
        
        Log.i(TAG, "Starting raw frame interception (NV21 format)...")
        try {
            MediaDataCenter.getInstance().cameraStreamManager.addFrameListener(
                cameraIndex,
                FrameFormat.NV21,
                djiFrameListener
            )
            isFrameListening = true
        } catch (e: Throwable) {
            Log.e(TAG, "Fatal error starting frame listener: ${e.message}", e)
            isFrameListening = false
        }
    }

    /**
     * Stops receiving video frames.
     */
    fun stopFrameInterception() {
        if (!isFrameListening) return
        Log.i(TAG, "Stopping raw frame interception...")
        try {
            MediaDataCenter.getInstance().cameraStreamManager.removeFrameListener(
                djiFrameListener
            )
            isFrameListening = false
        } catch (e: Throwable) {
            Log.e(TAG, "Fatal error stopping frame listener: ${e.message}", e)
        }
    }
}
