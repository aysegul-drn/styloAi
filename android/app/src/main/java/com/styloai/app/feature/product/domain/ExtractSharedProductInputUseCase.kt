package com.styloai.app.feature.product.domain

import android.content.Intent
import android.net.Uri
import android.os.Build

sealed interface SharedProductInput {
    data class Link(val url: String) : SharedProductInput
    data class Screenshot(val uri: Uri) : SharedProductInput
}

object ExtractSharedProductInputUseCase {
    private val urlRegex = Regex("""https://[^\s<>"']+""", RegexOption.IGNORE_CASE)

    fun extractFirstHttpsUrl(rawText: String?): String? {
        if (rawText.isNullOrBlank()) return null
        return urlRegex.find(rawText)?.value?.trimEnd('.', ',', ')', ';')
    }

    fun fromIntent(intent: Intent?): SharedProductInput? {
        if (intent == null || intent.action != Intent.ACTION_SEND) return null
        val type = intent.type.orEmpty()

        if (type.startsWith("image/")) {
            val uri = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                intent.getParcelableExtra(Intent.EXTRA_STREAM, Uri::class.java)
            } else {
                @Suppress("DEPRECATION")
                intent.getParcelableExtra(Intent.EXTRA_STREAM)
            }
            if (uri != null) return SharedProductInput.Screenshot(uri)
        }

        if (type == "text/plain" || type.startsWith("text/")) {
            val sharedText = intent.getStringExtra(Intent.EXTRA_TEXT)
            val url = extractFirstHttpsUrl(sharedText)
            if (url != null) return SharedProductInput.Link(url)
        }

        return null
    }
}
