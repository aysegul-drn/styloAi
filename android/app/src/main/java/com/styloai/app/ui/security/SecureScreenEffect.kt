package com.styloai.app.ui.security

import android.app.Activity
import android.content.Context
import android.content.ContextWrapper
import android.view.WindowManager
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.ui.platform.LocalContext

/**
 * Applies [WindowManager.LayoutParams.FLAG_SECURE] while sensitive biometric screens
 * (full-body photo preview/management and Magic Mirror VTON) are visible, preventing
 * Recents app-switcher thumbnails and unauthorized screen capture (F12-8).
 */
@Composable
fun SecureScreenEffect(enabled: Boolean = true) {
    val context = LocalContext.current
    DisposableEffect(context, enabled) {
        val activity = context.findHostActivity()
        val window = activity?.window
        val hadFlagBefore = if (window != null) {
            (window.attributes.flags and WindowManager.LayoutParams.FLAG_SECURE) != 0
        } else {
            false
        }

        if (enabled && window != null && !hadFlagBefore) {
            window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        }

        onDispose {
            if (enabled && window != null && !hadFlagBefore) {
                window.clearFlags(WindowManager.LayoutParams.FLAG_SECURE)
            }
        }
    }
}

private tailrec fun Context.findHostActivity(): Activity? = when (this) {
    is Activity -> this
    is ContextWrapper -> baseContext.findHostActivity()
    else -> null
}
