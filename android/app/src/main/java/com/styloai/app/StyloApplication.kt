package com.styloai.app

import android.app.Application
import android.graphics.Bitmap
import coil.ImageLoader
import coil.ImageLoaderFactory
import coil.disk.DiskCache
import coil.memory.MemoryCache
import com.styloai.app.core.telemetry.ColdStartTracker
import com.styloai.app.core.telemetry.PiiScrubbingCrashReporter
import dagger.Lazy
import dagger.hilt.android.HiltAndroidApp
import javax.inject.Inject
import okhttp3.OkHttpClient

@HiltAndroidApp
class StyloApplication : Application(), ImageLoaderFactory {

    @Inject
    lateinit var okHttpClient: Lazy<OkHttpClient>

    val crashReporter: PiiScrubbingCrashReporter = PiiScrubbingCrashReporter()

    override fun onCreate() {
        ColdStartTracker.markProcessStart()
        crashReporter.installUncaughtExceptionHandler()
        super.onCreate()
    }

    /**
     * Custom Coil [ImageLoader] (F12-5):
     * - 20% of available app RAM for MemoryCache
     * - Bounded 96 MB private DiskCache
     * - RGB_565 + hardware bitmap acceleration
     * - `respectCacheHeaders(false)` so rotating 15-min presigned URLs hit stable `product_hash`
     *   and `tryon_job_id` cache keys without re-downloading.
     */
    override fun newImageLoader(): ImageLoader = ImageLoader.Builder(this)
        .okHttpClient {
            if (::okHttpClient.isInitialized) okHttpClient.get() else OkHttpClient()
        }
        .memoryCache {
            MemoryCache.Builder(this)
                .maxSizePercent(COIL_MEMORY_CACHE_PERCENT)
                .build()
        }
        .diskCache {
            DiskCache.Builder()
                .directory(cacheDir.resolve(COIL_DISK_CACHE_DIR))
                .maxSizeBytes(COIL_DISK_CACHE_MAX_BYTES)
                .build()
        }
        .allowRgb565(true)
        .allowHardware(true)
        .bitmapConfig(Bitmap.Config.RGB_565)
        .respectCacheHeaders(false)
        .crossfade(true)
        .build()

    companion object {
        const val COIL_MEMORY_CACHE_PERCENT = 0.20
        const val COIL_DISK_CACHE_DIR = "stylo_image_cache"
        const val COIL_DISK_CACHE_MAX_BYTES = 96L * 1024L * 1024L
    }
}
