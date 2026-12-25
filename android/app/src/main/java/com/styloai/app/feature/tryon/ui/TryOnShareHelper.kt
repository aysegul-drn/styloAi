package com.styloai.app.feature.tryon.ui

import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import androidx.core.content.FileProvider
import com.styloai.app.R
import java.io.File
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request

object TryOnShareHelper {
    private const val SHARE_CACHE_DIR = "tryon_shares"
    private const val DEFAULT_MIME_TYPE = "image/webp"

    /**
     * Downloads the watermarked VTON output into private app cache and returns a FileProvider URI.
     * The presigned S3 URL is never shared as text or exposed outside this process.
     */
    suspend fun downloadToShareCache(
        context: Context,
        httpClient: OkHttpClient,
        imageUrl: String,
        jobId: String,
    ): Result<Uri> = withContext(Dispatchers.IO) {
        runCatching {
            val dir = File(context.cacheDir, SHARE_CACHE_DIR).apply { mkdirs() }
            val targetFile = File(dir, "styloai_kabin_${jobId.take(12)}.webp")
            val request = Request.Builder().url(imageUrl).build()
            httpClient.newCall(request).execute().use { response ->
                check(response.isSuccessful) {
                    context.getString(R.string.tryon_share_err_download_http, response.code)
                }
                val bytes = response.body?.bytes()
                    ?: error(context.getString(R.string.tryon_share_err_empty_body))
                targetFile.writeBytes(bytes)
            }
            FileProvider.getUriForFile(
                context,
                "${context.packageName}.fileprovider",
                targetFile,
            )
        }
    }

    fun launchImageShareSheet(context: Context, contentUri: Uri) {
        val shareIntent = Intent(Intent.ACTION_SEND).apply {
            type = DEFAULT_MIME_TYPE
            putExtra(Intent.EXTRA_STREAM, contentUri)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        val chooser = Intent.createChooser(
            shareIntent,
            context.getString(R.string.tryon_share_chooser_title),
        )
        chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        context.startActivity(chooser)
    }

    suspend fun saveToGallery(
        context: Context,
        httpClient: OkHttpClient,
        imageUrl: String,
        jobId: String,
    ): Result<Uri> = withContext(Dispatchers.IO) {
        runCatching {
            val request = Request.Builder().url(imageUrl).build()
            val bytes = httpClient.newCall(request).execute().use { response ->
                check(response.isSuccessful) {
                    context.getString(R.string.tryon_share_err_download_http, response.code)
                }
                response.body?.bytes()
                    ?: error(context.getString(R.string.tryon_share_err_empty_body))
            }

            val fileName = "StyloAI_Kabin_${jobId.take(8)}_${System.currentTimeMillis()}.webp"
            val values = ContentValues().apply {
                put(MediaStore.Images.Media.DISPLAY_NAME, fileName)
                put(MediaStore.Images.Media.MIME_TYPE, DEFAULT_MIME_TYPE)
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    put(MediaStore.Images.Media.RELATIVE_PATH, "${Environment.DIRECTORY_PICTURES}/StyloAI")
                    put(MediaStore.Images.Media.IS_PENDING, 1)
                }
            }
            val resolver = context.contentResolver
            val uri = resolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
                ?: error(context.getString(R.string.tryon_share_err_gallery_open))
            resolver.openOutputStream(uri)?.use { it.write(bytes) }
                ?: error(context.getString(R.string.tryon_share_err_gallery_write))
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                values.clear()
                values.put(MediaStore.Images.Media.IS_PENDING, 0)
                resolver.update(uri, values, null, null)
            }
            uri
        }
    }
}
