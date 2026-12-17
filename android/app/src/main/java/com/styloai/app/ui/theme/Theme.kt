package com.styloai.app.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val StyloLightColorScheme = lightColorScheme(
    primary = ForestGreen,
    onPrimary = Color.White,
    primaryContainer = ForestGreenContainer,
    onPrimaryContainer = OnForestGreenContainer,
    secondary = EarthBrown,
    onSecondary = Color.White,
    secondaryContainer = EarthBrownContainer,
    onSecondaryContainer = OnEarthBrownContainer,
    background = OffWhiteBackground,
    onBackground = CharcoalText,
    surface = PureWhiteSurface,
    onSurface = CharcoalText,
    surfaceVariant = SoftSurfaceVariant,
    onSurfaceVariant = MutedText,
    error = ErrorRed,
    onError = Color.White,
)

@Composable
fun StyloTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = StyloLightColorScheme,
        typography = StyloTypography,
        content = content,
    )
}
