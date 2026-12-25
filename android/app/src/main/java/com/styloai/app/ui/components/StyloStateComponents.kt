package com.styloai.app.ui.components

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.sizeIn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.styloai.app.R

/**
 * Minimum 48dp × 48dp accessible touch target modifier (F12-2).
 */
fun Modifier.minTouchTarget(): Modifier = this.sizeIn(minWidth = 48.dp, minHeight = 48.dp)

/**
 * Global / inline offline connectivity banner (F12-3).
 */
@Composable
fun StyloOfflineBanner(
    isOffline: Boolean,
    modifier: Modifier = Modifier,
    message: String = stringResource(R.string.banner_offline_global),
) {
    val bannerDesc = stringResource(R.string.cd_offline_banner)
    AnimatedVisibility(visible = isOffline, modifier = modifier) {
        Surface(
            color = MaterialTheme.colorScheme.secondaryContainer,
            shape = RoundedCornerShape(12.dp),
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 6.dp)
                .semantics {
                    contentDescription = bannerDesc
                    liveRegion = LiveRegionMode.Polite
                },
        ) {
            Row(
                modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Box(
                    modifier = Modifier
                        .size(10.dp)
                        .clip(CircleShape)
                        .background(MaterialTheme.colorScheme.onSecondaryContainer),
                )
                Text(
                    text = message,
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSecondaryContainer,
                    fontWeight = FontWeight.Medium,
                )
            }
        }
    }
}

/**
 * Consistent guiding empty-state card with hanger illustration and primary action (F12-3).
 */
@Composable
fun StyloEmptyState(
    title: String,
    description: String,
    modifier: Modifier = Modifier,
    primaryActionLabel: String? = null,
    onPrimaryAction: (() -> Unit)? = null,
) {
    val illustrationCd = stringResource(R.string.cd_empty_state_illustration)
    val accent = MaterialTheme.colorScheme.primary
    val container = MaterialTheme.colorScheme.primaryContainer

    Card(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(20.dp),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.55f),
        ),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(24.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Surface(
                modifier = Modifier.size(64.dp),
                shape = CircleShape,
                color = container,
            ) {
                Canvas(
                    modifier = Modifier
                        .padding(14.dp)
                        .semantics { contentDescription = illustrationCd },
                ) {
                    val w = size.width
                    val h = size.height
                    // Minimalist wardrobe hanger icon
                    drawArc(
                        color = accent,
                        startAngle = 180f,
                        sweepAngle = 220f,
                        useCenter = false,
                        topLeft = Offset(w * 0.36f, h * 0.10f),
                        size = androidx.compose.ui.geometry.Size(w * 0.28f, h * 0.24f),
                        style = Stroke(width = 3.dp.toPx(), cap = StrokeCap.Round),
                    )
                    val hangerPath = Path().apply {
                        moveTo(w * 0.50f, h * 0.36f)
                        lineTo(w * 0.12f, h * 0.78f)
                        lineTo(w * 0.88f, h * 0.78f)
                        close()
                    }
                    drawPath(
                        path = hangerPath,
                        color = accent,
                        style = Stroke(width = 3.dp.toPx(), cap = StrokeCap.Round),
                    )
                }
            }

            Text(
                text = title,
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
                textAlign = TextAlign.Center,
                color = MaterialTheme.colorScheme.onSurface,
            )

            Text(
                text = description,
                style = MaterialTheme.typography.bodyMedium,
                textAlign = TextAlign.Center,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )

            if (!primaryActionLabel.isNullOrBlank() && onPrimaryAction != null) {
                Spacer(modifier = Modifier.height(4.dp))
                Button(
                    onClick = onPrimaryAction,
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(text = primaryActionLabel)
                }
            }
        }
    }
}

/**
 * Reusable theme-aware shimmer skeleton block for loading states (F12-3).
 */
@Composable
fun StyloLoadingSkeleton(
    modifier: Modifier = Modifier,
    rowCount: Int = 3,
    blockHeight: Dp = 20.dp,
) {
    val loadingDesc = stringResource(R.string.cd_loading_skeleton)
    val transition = rememberInfiniteTransition(label = "stylo_shimmer")
    val shift by transition.animateFloat(
        initialValue = -350f,
        targetValue = 950f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 1_350, easing = LinearEasing),
            repeatMode = RepeatMode.Restart,
        ),
        label = "stylo_shimmer_shift",
    )

    val base = MaterialTheme.colorScheme.surfaceVariant
    val highlight = MaterialTheme.colorScheme.surface
    val brush = Brush.linearGradient(
        colors = listOf(
            base.copy(alpha = 0.65f),
            highlight.copy(alpha = 0.95f),
            base.copy(alpha = 0.65f),
        ),
        start = Offset(shift, 0f),
        end = Offset(shift + 280f, 260f),
    )

    Column(
        modifier = modifier
            .fillMaxWidth()
            .semantics { contentDescription = loadingDesc },
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        repeat(rowCount) { idx ->
            val widthFraction = when (idx % 3) {
                0 -> 1f
                1 -> 0.84f
                else -> 0.64f
            }
            Box(
                modifier = Modifier
                    .fillMaxWidth(widthFraction)
                    .height(blockHeight)
                    .clip(RoundedCornerShape(10.dp))
                    .background(brush),
            )
        }
    }
}

/**
 * Turkish error card with one-tap `request_id` clipboard copy for support and retry CTA (F12-3).
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun StyloErrorCard(
    message: String,
    modifier: Modifier = Modifier,
    requestId: String? = null,
    onRetry: (() -> Unit)? = null,
) {
    val clipboard = LocalClipboardManager.current
    var copied by remember(requestId) { mutableStateOf(false) }

    Card(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.errorContainer,
        ),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.error.copy(alpha = 0.35f)),
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text(
                text = message,
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onErrorContainer,
            )

            if (!requestId.isNullOrBlank()) {
                Text(
                    text = stringResource(R.string.label_support_request_id, requestId),
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.onErrorContainer.copy(alpha = 0.88f),
                )
            }

            if (!requestId.isNullOrBlank() || onRetry != null) {
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp),
                ) {
                    if (onRetry != null) {
                        OutlinedButton(
                            onClick = onRetry,
                            modifier = Modifier.minTouchTarget(),
                        ) {
                            Text(text = stringResource(R.string.action_retry))
                        }
                    }
                    if (!requestId.isNullOrBlank()) {
                        TextButton(
                            onClick = {
                                clipboard.setText(AnnotatedString(requestId))
                                copied = true
                            },
                            modifier = Modifier.minTouchTarget(),
                        ) {
                            Text(
                                text = if (copied) {
                                    stringResource(R.string.status_support_code_copied)
                                } else {
                                    stringResource(R.string.action_copy_support_code)
                                },
                                color = MaterialTheme.colorScheme.onErrorContainer,
                            )
                        }
                    }
                }
            }
        }
    }
}
