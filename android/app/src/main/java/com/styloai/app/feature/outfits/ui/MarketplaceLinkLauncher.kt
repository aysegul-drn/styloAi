package com.styloai.app.feature.outfits.ui

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.net.Uri
import com.styloai.app.feature.outfits.data.OutfitMarketplaceLinkDto

/**
 * Opens the marketplace app directly via [OutfitMarketplaceLinkDto.appDeepLink] when installed,
 * otherwise falls back to [OutfitMarketplaceLinkDto.webFallbackUrl] in the browser/Custom Tabs.
 */
object MarketplaceLinkLauncher {
    fun open(context: Context, link: OutfitMarketplaceLinkDto): Boolean {
        if (tryLaunchUri(context, link.appDeepLink)) {
            return true
        }
        return tryLaunchUri(context, link.webFallbackUrl)
    }

    private fun tryLaunchUri(context: Context, rawUrl: String): Boolean {
        if (rawUrl.isBlank()) return false
        val uri = runCatching { Uri.parse(rawUrl) }.getOrNull() ?: return false
        val intent = Intent(Intent.ACTION_VIEW, uri).apply {
            addCategory(Intent.CATEGORY_BROWSABLE)
            if (context !is android.app.Activity) {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
        }
        return try {
            context.startActivity(intent)
            true
        } catch (_: ActivityNotFoundException) {
            false
        } catch (_: SecurityException) {
            false
        }
    }
}
