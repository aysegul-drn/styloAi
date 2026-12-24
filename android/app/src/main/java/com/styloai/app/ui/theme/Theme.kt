package com.styloai.app.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.ColorScheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color

internal val StyloLightColorScheme: ColorScheme = lightColorScheme(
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
    outline = LightOutline,
    outlineVariant = LightOutlineVariant,
    error = ErrorRed,
    onError = Color.White,
    errorContainer = LightErrorContainer,
    onErrorContainer = LightOnErrorContainer,
)

internal val StyloDarkColorScheme: ColorScheme = darkColorScheme(
    primary = DarkSagePrimary,
    onPrimary = DarkOnSagePrimary,
    primaryContainer = DarkForestPrimaryContainer,
    onPrimaryContainer = DarkOnForestPrimaryContainer,
    secondary = DarkEarthSecondary,
    onSecondary = DarkOnEarthSecondary,
    secondaryContainer = DarkEarthSecondaryContainer,
    onSecondaryContainer = DarkOnEarthSecondaryContainer,
    background = DarkForestBackground,
    onBackground = DarkWarmOnBackground,
    surface = DarkForestSurface,
    onSurface = DarkWarmOnBackground,
    surfaceVariant = DarkForestSurfaceVariant,
    onSurfaceVariant = DarkMutedOnSurfaceVariant,
    outline = DarkOutline,
    outlineVariant = DarkOutlineVariant,
    error = DarkErrorRed,
    onError = DarkOnErrorRed,
    errorContainer = DarkErrorContainer,
    onErrorContainer = DarkOnErrorContainer,
)

@Immutable
data class StyloExtendedColors(
    val glassSurface: Color,
    val glassBorder: Color,
    val cardBorder: Color,
    val positiveAccent: Color,
    val warningAccent: Color,
)

internal val LightExtendedColors = StyloExtendedColors(
    glassSurface = LightGlassSurface,
    glassBorder = LightGlassBorder,
    cardBorder = SoftSurfaceVariant,
    positiveAccent = ForestGreen,
    warningAccent = EarthBrown,
)

internal val DarkExtendedColors = StyloExtendedColors(
    glassSurface = DarkGlassSurface,
    glassBorder = DarkGlassBorder,
    cardBorder = DarkOutlineVariant,
    positiveAccent = DarkSagePrimary,
    warningAccent = DarkEarthSecondary,
)

val LocalStyloExtendedColors = staticCompositionLocalOf { LightExtendedColors }

object StyloThemeTokens {
    val extendedColors: StyloExtendedColors
        @Composable
        get() = LocalStyloExtendedColors.current
}

@Composable
fun StyloTheme(
    themeMode: ThemeMode = ThemeMode.SYSTEM,
    darkTheme: Boolean = when (themeMode) {
        ThemeMode.SYSTEM -> isSystemInDarkTheme()
        ThemeMode.LIGHT -> false
        ThemeMode.DARK -> true
    },
    content: @Composable () -> Unit,
) {
    val colorScheme = if (darkTheme) StyloDarkColorScheme else StyloLightColorScheme
    val extendedColors = if (darkTheme) DarkExtendedColors else LightExtendedColors

    CompositionLocalProvider(LocalStyloExtendedColors provides extendedColors) {
        MaterialTheme(
            colorScheme = colorScheme,
            typography = StyloTypography,
            content = content,
        )
    }
}
