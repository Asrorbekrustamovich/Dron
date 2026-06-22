package com.dron.project.net

import android.os.Handler
import android.os.Looper
import android.util.Log
import okhttp3.*
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.IOException
import java.util.concurrent.TimeUnit

class NetworkHelper {

    private val TAG = "NetworkHelper"

    // OkHttpClient with optimized timeout configurations
    private val client = OkHttpClient.Builder()
        .connectTimeout(5, TimeUnit.SECONDS)
        .writeTimeout(10, TimeUnit.SECONDS)
        .readTimeout(10, TimeUnit.SECONDS)
        .build()

    // Interface for API callbacks
    interface UploadCallback {
        fun onSuccess(responseMessage: String)
        fun onFailure(errorMessage: String)
    }

    /**
     * Uploads the JPEG image byte array and location metadata to the configured API.
     */
    fun uploadDetection(
        apiUrl: String,
        jpegBytes: ByteArray,
        latitude: Double,
        longitude: Double,
        altitude: Double,
        timestamp: Long,
        callback: UploadCallback
    ) {
        val mainHandler = Handler(Looper.getMainLooper())
        
        try {
            // Validate URL
            val httpUrl = apiUrl.toHttpUrlOrNull()
            if (httpUrl == null) {
                callback.onFailure("Invalid API URL: $apiUrl")
                return
            }

            Log.i(TAG, "Uploading detection to $apiUrl. Lat=$latitude, Lon=$longitude, Alt=$altitude")

            // Prepare multipart request body
            val imageBody = jpegBytes.toRequestBody("image/jpeg".toMediaTypeOrNull(), 0, jpegBytes.size)
            
            val requestBody = MultipartBody.Builder()
                .setType(MultipartBody.FORM)
                .addFormDataPart("latitude", latitude.toString())
                .addFormDataPart("longitude", longitude.toString())
                .addFormDataPart("altitude", altitude.toString())
                .addFormDataPart("timestamp", timestamp.toString())
                .addFormDataPart("image", "detection_${timestamp}.jpg", imageBody)
                .build()

            val request = Request.Builder()
                .url(apiUrl)
                .post(requestBody)
                .header("User-Agent", "DJI Mavic 3T Android Client")
                .build()

            // Asynchronous request execution
            client.newCall(request).enqueue(object : Callback {
                override fun onFailure(call: Call, e: IOException) {
                    val errorMsg = e.message ?: "Unknown Network Error"
                    Log.e(TAG, "Upload failed: $errorMsg", e)
                    mainHandler.post {
                        callback.onFailure(errorMsg)
                    }
                }

                override fun onResponse(call: Call, response: Response) {
                    response.use {
                        val bodyString = it.body?.string() ?: ""
                        if (it.isSuccessful) {
                            Log.i(TAG, "Upload success. Response: $bodyString")
                            mainHandler.post {
                                callback.onSuccess("Sent successfully. Code ${it.code}: $bodyString")
                            }
                        } else {
                            val errorMsg = "HTTP Error ${it.code}: ${it.message}"
                            Log.e(TAG, "Upload failed. $errorMsg. Body: $bodyString")
                            mainHandler.post {
                                callback.onFailure(errorMsg)
                            }
                        }
                    }
                }
            })
        } catch (e: Exception) {
            val errorMsg = e.message ?: "Upload Preparation Exception"
            Log.e(TAG, "Upload execution failure: $errorMsg", e)
            callback.onFailure(errorMsg)
        }
    }
}
