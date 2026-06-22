# Proguard rules for Mavic 3T Person Detector

# Keep DJI Mobile SDK V5 classes
-keep class dji.v5.** { *; }
-keep interface dji.v5.** { *; }
-keep class dji.sdk.keyvalue.** { *; }
-keep class com.cySdkyc.clx.Helper { *; }
-keep class com.secneo.sdk.** { *; }

# Keep TensorFlow Lite Task Library classes
-keep class org.tensorflow.lite.** { *; }
-keep class org.tensorflow.lite.task.vision.** { *; }

# Keep OkHttp & Okio classes
-keep class okhttp3.** { *; }
-keep class okio.** { *; }
-dontwarn okhttp3.**
-dontwarn okio.**

# General Android Proguard Rules
-keepattributes Signature, InnerClasses, *Annotation*, EnclosingMethod
-keepclassmembers class * {
    @android.webkit.JavascriptInterface <methods>;
}
-keep class * extends android.app.Activity { *; }
-keep class * extends android.app.Application { *; }
-keep class * extends android.app.Service { *; }
-keep class * extends android.content.BroadcastReceiver { *; }
-keep class * extends android.content.ContentProvider { *; }
