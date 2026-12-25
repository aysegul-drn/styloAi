package com.styloai.app.core.image

import android.content.Context
import coil.memory.MemoryCache
import coil.request.CachePolicy
import coil.request.ImageRequest
import java.net.URI

/**
 * Deterministic Coil cache key builders (F12-5) so rotating 15-minute presigned S3/R2 URLs
 * reuse in-memory and disk cache entries keyed by `product_hash`, `tryon_job_id`, or canonical object path.
 */
object StyloImageCacheKeys {

    fun productCacheKey(productHash: String?): String? =
        productHash?.trim()?.takeIf { it.isNotEmpty() }?.let { "product:$it" }

    fun tryOnResultCacheKey(jobId: String?): String? =
        jobId?.trim()?.takeIf { it.isNotEmpty() }?.let { "tryon_result:$it" }

    fun bodyPhotoCacheKey(objectKey: String?, presignedUrl: String? = null): String? {
        val cleanObjectKey = objectKey?.trim()?.takeIf { it.isNotEmpty() }
        if (cleanObjectKey != null) {
            return "body_photo:${cleanObjectKey.trimStart('/')}"
        }
        val canonicalPath = stripQueryAndFragment(presignedUrl) ?: return null
        return "body_photo:$canonicalPath"
    }

    /**
     * Strips presigned query parameters (`?X-Amz-Signature=...`, `?Expires=...`) and fragments
     * so URLs pointing to the same private storage object resolve to an identical canonical key.
     */
    fun stripQueryAndFragment(rawUrl: String?): String? {
        val trimmed = rawUrl?.trim()?.takeIf { it.isNotEmpty() } ?: return null
        return runCatching {
            val uri = URI(trimmed)
            val path = uri.path?.trim()?.trimStart('/').orEmpty()
            if (path.isNotEmpty()) {
                path
            } else {
                trimmed.substringBefore('?').substringBefore('#')
            }
        }.getOrElse {
            trimmed.substringBefore('?').substringBefore('#')
        }.takeIf { it.isNotEmpty() }
    }

    fun buildStableImageRequest(
        context: Context,
        imageUrl: String?,
        stableKey: String? = null,
    ): ImageRequest {
        val effectiveKey = stableKey?.trim()?.takeIf { it.isNotEmpty() }
            ?: stripQueryAndFragment(imageUrl)?.let { "url_path:$it" }

        return ImageRequest.Builder(context)
            .data(imageUrl)
            .crossfade(true)
            .memoryCachePolicy(CachePolicy.ENABLED)
            .diskCachePolicy(CachePolicy.ENABLED)
            .apply {
                if (effectiveKey != null) {
                    memoryCacheKey(MemoryCache.Key(effectiveKey))
                    diskCacheKey(effectiveKey)
                }
            }
            .build()
    }
}
