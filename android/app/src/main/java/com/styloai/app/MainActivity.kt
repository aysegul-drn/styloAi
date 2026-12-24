package com.styloai.app

import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.styloai.app.core.telemetry.ColdStartTracker
import com.styloai.app.feature.product.domain.ExtractSharedProductInputUseCase
import com.styloai.app.feature.product.domain.SharedProductInput
import com.styloai.app.feature.tryon.background.TryOnNotificationHelper
import com.styloai.app.ui.navigation.StyloNavHost
import com.styloai.app.ui.navigation.TryOnDeepLink
import com.styloai.app.ui.theme.StyloTheme
import com.styloai.app.ui.theme.ThemeMode
import com.styloai.app.ui.theme.ThemePreferenceStorage
import dagger.hilt.android.AndroidEntryPoint
import javax.inject.Inject

@AndroidEntryPoint
class MainActivity : ComponentActivity() {

    @Inject
    lateinit var themePreferenceStorage: ThemePreferenceStorage

    private var sharedProductInput by mutableStateOf<SharedProductInput?>(null)
    private var pendingTryOnDeepLink by mutableStateOf<TryOnDeepLink?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        installSplashScreen()
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        sharedProductInput = ExtractSharedProductInputUseCase.fromIntent(intent)
        pendingTryOnDeepLink = extractTryOnDeepLink(intent)

        setContent {
            val themeMode by themePreferenceStorage.themeMode.collectAsStateWithLifecycle()
            val isDark = when (themeMode) {
                ThemeMode.SYSTEM -> isSystemInDarkTheme()
                ThemeMode.LIGHT -> false
                ThemeMode.DARK -> true
            }

            LaunchedEffect(isDark) {
                val barStyle = if (isDark) {
                    SystemBarStyle.dark(android.graphics.Color.TRANSPARENT)
                } else {
                    SystemBarStyle.light(
                        android.graphics.Color.TRANSPARENT,
                        android.graphics.Color.TRANSPARENT,
                    )
                }
                enableEdgeToEdge(statusBarStyle = barStyle, navigationBarStyle = barStyle)
            }

            StyloTheme(themeMode = themeMode, darkTheme = isDark) {
                StyloNavHost(
                    pendingSharedInput = sharedProductInput,
                    onConsumeSharedInput = { sharedProductInput = null },
                    pendingTryOnDeepLink = pendingTryOnDeepLink,
                    onConsumeTryOnDeepLink = { pendingTryOnDeepLink = null },
                )
            }
        }

        window.decorView.post {
            ColdStartTracker.markFirstFrameDrawn()
            runCatching { reportFullyDrawn() }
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
