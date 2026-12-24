package com.styloai.app.ui.theme

import androidx.compose.ui.graphics.Color
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow

/**
 * WCAG 2.1 contrast ratio utilities for verifying AA (>= 4.5:1 normal text, >= 3.0:1 large text).
 */
object WcagContrast {
    const val AA_NORMAL_TEXT_RATIO = 4.5
    const val AA_LARGE_TEXT_RATIO = 3.0

    fun relativeLuminance(color: Color): Double {
        fun channelLinear(c: Float): Double {
            val v = c.toDouble().coerceIn(0.0, 1.0)
            return if (v <= 0.03928) v / 12.92 else ((v + 0.055) / 1.055).pow(2.4)
        }
        val r = channelLinear(color.red)
        val g = channelLinear(color.green)
        val b = channelLinear(color.blue)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    }

    fun contrastRatio(foreground: Color, background: Color): Double {
        val l1 = relativeLuminance(foreground)
        val l2 = relativeLuminance(background)
        val lighter = max(l1, l2)
        val darker = min(l1, l2)
        return (lighter + 0.05) / (darker + 0.05)
    }

    fun meetsWcagAA(
        foreground: Color,
        background: Color,
        minRatio: Double = AA_NORMAL_TEXT_RATIO,
    ): Boolean = contrastRatio(foreground, background) >= minRatio
}
