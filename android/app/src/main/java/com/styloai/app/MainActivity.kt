package com.styloai.app

import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import com.styloai.app.feature.product.domain.ExtractSharedProductInputUseCase
import com.styloai.app.feature.product.domain.SharedProductInput
import com.styloai.app.feature.tryon.background.TryOnNotificationHelper
import com.styloai.app.ui.navigation.StyloNavHost
import com.styloai.app.ui.navigation.TryOnDeepLink
import com.styloai.app.ui.theme.StyloTheme
import dagger.hilt.android.AndroidEntryPoint

@AndroidEntryPoint
class MainActivity : ComponentActivity() {
    private var sharedProductInput by mutableStateOf<SharedProductInput?>(null)
    private var pendingTryOnDeepLink by mutableStateOf<TryOnDeepLink?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        sharedProductInput = ExtractSharedProductInputUseCase.fromIntent(intent)
        pendingTryOnDeepLink = extractTryOnDeepLink(intent)
        setContent {
            StyloTheme {
                StyloNavHost(
                    pendingSharedInput = sharedProductInput,
                    onConsumeSharedInput = { sharedProductInput = null },
                    pendingTryOnDeepLink = pendingTryOnDeepLink,
                    onConsumeTryOnDeepLink = { pendingTryOnDeepLink = null },
                )
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        ExtractSharedProductInputUseCase.fromIntent(intent)?.let {
            sharedProductInput = it
        }
        extractTryOnDeepLink(intent)?.let {
            pendingTryOnDeepLink = it
        }
    }

    private fun extractTryOnDeepLink(intent: Intent?): TryOnDeepLink? {
        val jobId = intent?.getStringExtra(TryOnNotificationHelper.EXTRA_TRYON_JOB_ID)
            ?.takeIf { it.isNotBlank() } ?: return null
        val productId = intent.getStringExtra(TryOnNotificationHelper.EXTRA_TRYON_PRODUCT_ID).orEmpty()
        return TryOnDeepLink(productId = productId, jobId = jobId)
    }
}
