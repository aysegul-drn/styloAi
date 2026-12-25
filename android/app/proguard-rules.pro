# ---------------------------------------------------------------------------
# StyloAI R8 / ProGuard Hardening Rules (F12-7)
# Covers: Retrofit 2, Moshi (codegen + KotlinJsonAdapterFactory), Hilt/Dagger,
# Room, OkHttp 4 & SSL CertificatePinner, Tink/EncryptedSharedPreferences, Coil,
# and symbolicated PII-free stack trace line numbers.
# ---------------------------------------------------------------------------

# Symbolicated stack traces without leaking local build machine paths
-keepattributes SourceFile,LineNumberTable
-renamesourcefileattribute SourceFile

# Generic type signatures & runtime annotations required by Retrofit / Moshi / Kotlin
-keepattributes Signature, InnerClasses, EnclosingMethod
-keepattributes RuntimeVisibleAnnotations, RuntimeVisibleParameterAnnotations
-keepattributes AnnotationDefault

# Kotlin Metadata (needed by Moshi KotlinJsonAdapterFactory & Kotlin suspend reflection)
-keep class kotlin.Metadata { *; }

# --- Retrofit 2 ---
-keepclassmembers,allowshrinking,allowobfuscation interface * {
    @retrofit2.http.* <methods>;
}
-keep,allowobfuscation,allowshrinking interface retrofit2.Call
-keep,allowobfuscation,allowshrinking class retrofit2.Response
-keep,allowobfuscation,allowshrinking class kotlin.coroutines.Continuation

# --- Moshi (Codegen adapters + Kotlin reflection DTOs) ---
-keep class com.squareup.moshi.** { *; }
-keep @com.squareup.moshi.JsonQualifier interface *
-keepclassmembers class * {
    @com.squareup.moshi.FromJson <methods>;
    @com.squareup.moshi.ToJson <methods>;
}
# Generated JsonAdapter classes
-keep class **JsonAdapter {
    public <init>(com.squareup.moshi.Moshi);
}
# Preserve wire DTO constructors & properties serialized via KotlinJsonAdapterFactory
-keep class com.styloai.app.core.network.*Dto { *; }
-keep class com.styloai.app.feature.**.data.*Dto { *; }

# --- Hilt & Dagger ---
-keep class dagger.hilt.** { *; }
-keep class javax.inject.** { *; }
-keep @dagger.hilt.android.lifecycle.HiltViewModel class * extends androidx.lifecycle.ViewModel {
    <init>(...);
}
-keep @dagger.hilt.EntryPoint interface * { *; }

# --- Room Database & Entities ---
-keep class * extends androidx.room.RoomDatabase {
    <init>();
}
-keep @androidx.room.Entity class * { *; }
-keep @androidx.room.Dao interface * { *; }
-keep class com.styloai.app.feature.wardrobe.data.local.**_Impl { *; }

# --- OkHttp 4 & SSL Certificate Pinning ---
-keep class okhttp3.CertificatePinner { *; }
-keep class okhttp3.CertificatePinner$Pin { *; }
-keep class com.styloai.app.core.security.SslPinningConfig { *; }
-dontwarn okhttp3.internal.platform.**
-dontwarn org.conscrypt.**
-dontwarn org.bouncycastle.**
-dontwarn org.openjsse.**

# --- AndroidX Security Crypto / Google Tink (EncryptedSharedPreferences) ---
-keep class com.google.crypto.tink.** { *; }
-dontwarn com.google.errorprone.annotations.**
-dontwarn com.google.j2objc.annotations.**

# --- Coil ---
-dontwarn coil.**

# --- Misc animal-sniffer / javax ---
-dontwarn org.codehaus.mojo.animal_sniffer.IgnoreJRERequirement
-dontwarn javax.annotation.**
