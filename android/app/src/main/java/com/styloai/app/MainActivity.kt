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
import com.styloai.app.ui.navigation.StyloNavHost
import com.styloai.app.ui.theme.StyloTheme
import dagger.hilt.android.AndroidEntryPoint

@AndroidEntryPoint
class MainActivity : ComponentActivity() {
    private var sharedProductInput by mutableStateOf<SharedProductInput?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        sharedProductInput = ExtractSharedProductInputUseCase.fromIntent(intent)
        setContent {
            StyloTheme {
                StyloNavHost(
                    pendingSharedInput = sharedProductInput,
                    onConsumeSharedInput = { sharedProductInput = null },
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
    }
}
