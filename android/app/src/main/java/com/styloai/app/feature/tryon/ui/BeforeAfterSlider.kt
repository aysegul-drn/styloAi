package com.styloai.app.feature.tryon.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.sizeIn
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.clipRect
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.ProgressBarRangeInfo
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.progressBarRangeInfo
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.setProgress
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import com.styloai.app.R
import com.styloai.app.core.image.StyloImageCacheKeys
import com.styloai.app.core.localization.StyloFormatters
import kotlin.math.roundToInt

/**
 * High-precision 60fps Before/After comparison slider with synchronized zoom/pan,
 * stable Coil presigned-URL cache keys (F12-5), 48dp touch handle, and TalkBack semantics (F12-2).
 */
@Composable
fun BeforeAfterSlider(
    beforeImageUrl: String?,
    afterImageUrl: String?,
    modifier: Modifier = Modifier,
    beforeStableCacheKey: String? = null,
    tryOnJobId: String? = null,
    initialFraction: Float = 0.5f,
) {
    val context = LocalContext.current
    var dividerFraction by remember(initialFraction) {
        mutableFloatStateOf(initialFraction.coerceIn(0f, 1f))
    }
    var zoomScale by remember { mutableStateOf(1f) }
    var panOffset by remember { mutableStateOf(Offset.Zero) }

    val afterPercent = (dividerFraction * 100f).roundToInt()
    val beforePercent = 100 - afterPercent

    val sliderCd = stringResource(R.string.slider_cd_comparison)
    val sliderStateDesc = stringResource(R.string.slider_state_percent, beforePercent, afterPercent)
    val sliderActionLabel = stringResource(R.string.slider_action_set_position)

    val afterCacheKey = StyloImageCacheKeys.tryOnResultCacheKey(tryOnJobId)
    val effectiveBeforeKey = beforeStableCacheKey
        ?: StyloImageCacheKeys.bodyPhotoCacheKey(objectKey = null, presignedUrl = beforeImageUrl)

    BoxWithConstraints(
        modifier = modifier
            .clip(RoundedCornerShape(20.dp))
            .clipToBounds()
            .background(Color(0xFF141418))
            .semantics(mergeDescendants = false) {
                contentDescription = sliderCd
                stateDescription = sliderStateDesc
                progressBarRangeInfo = ProgressBarRangeInfo(
                    current = dividerFraction,
                    range = 0f..1f,
                    steps = 19,
                )
                setProgress(label = sliderActionLabel) { target ->
                    dividerFraction = target.coerceIn(0f, 1f)
                    true
                }
            }
            .pointerInput(Unit) {
                detectTapGestures(
                    onDoubleTap = {
                        if (zoomScale > 1.05f) {
                            zoomScale = 1f
                            panOffset = Offset.Zero
                        } else {
                            zoomScale = 2.4f
                        }
                    },
                )
            }
            .pointerInput(Unit) {
                detectTransformGestures { _, pan, zoom, _ ->
                    val newScale = (zoomScale * zoom).coerceIn(1f, 3.5f)
                    zoomScale = newScale
                    if (newScale > 1.01f) {
                        val maxX = (size.width * (newScale - 1f)) / 2f
                        val maxY = (size.height * (newScale - 1f)) / 2f
                        panOffset = Offset(
                            x = (panOffset.x + pan.x).coerceIn(-maxX, maxX),
                            y = (panOffset.y + pan.y).coerceIn(-maxY, maxY),
                        )
                    } else {
                        panOffset = Offset.Zero
                    }
                }
            },
    ) {
        val density = LocalDensity.current
        val widthPx = with(density) { maxWidth.toPx().coerceAtLeast(1f) }
        val halfHandlePx = with(density) { 24.dp.roundToPx() }
        val handleX = (dividerFraction * widthPx).roundToInt()

        val sharedTransform = Modifier
            .fillMaxSize()
            .graphicsLayer {
                scaleX = zoomScale
                scaleY = zoomScale
                translationX = panOffset.x
                translationY = panOffset.y
            }

        AsyncImage(
            model = StyloImageCacheKeys.buildStableImageRequest(
                context = context,
                imageUrl = afterImageUrl,
                stableKey = afterCacheKey,
            ),
            contentDescription = stringResource(R.string.slider_cd_after_image),
            contentScale = ContentScale.Crop,
            modifier = sharedTransform,
        )

        Box(
            modifier = Modifier
                .fillMaxSize()
                .drawWithContent {
                    clipRect(
                        left = 0f,
                        top = 0f,
                        right = size.width * dividerFraction,
                        bottom = size.height,
                    ) {
                        this@drawWithContent.drawContent()
                    }
                },
        ) {
            if (!beforeImageUrl.isNullOrBlank()) {
                AsyncImage(
                    model = StyloImageCacheKeys.buildStableImageRequest(
                        context = context,
                        imageUrl = beforeImageUrl,
                        stableKey = effectiveBeforeKey,
                    ),
                    contentDescription = stringResource(R.string.slider_cd_before_image),
                    contentScale = ContentScale.Crop,
                    modifier = sharedTransform,
                )
            } else {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(Color(0xFF23232C)),
                    contentAlignment = Alignment.Center,
                ) {
                    Text(
                        text = stringResource(R.string.slider_no_before_photo),
                        color = Color.White.copy(alpha = 0.85f),
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
            }
        }

        SliderLabelPill(
            text = stringResource(R.string.slider_pill_before),
            modifier = Modifier
                .align(Alignment.TopStart)
                .padding(12.dp),
        )
        SliderLabelPill(
            text = stringResource(R.string.slider_pill_after_ai),
            modifier = Modifier
                .align(Alignment.TopEnd)
                .padding(12.dp),
        )

        // 48dp minimum interactive width for drag handle
        Box(
            modifier = Modifier
                .offset { IntOffset(handleX - halfHandlePx, 0) }
                .width(48.dp)
                .sizeIn(minWidth = 48.dp, minHeight = 48.dp)
                .fillMaxHeight()
                .pointerInput(widthPx) {
                    detectHorizontalDragGestures { change, dragAmount ->
                        change.consume()
                        dividerFraction = (dividerFraction + dragAmount / widthPx)
                            .coerceIn(0f, 1f)
                    }
                },
            contentAlignment = Alignment.Center,
        ) {
            Box(
                modifier = Modifier
                    .width(2.5.dp)
                    .fillMaxHeight()
                    .background(Color.White.copy(alpha = 0.92f)),
            )
            Surface(
                modifier = Modifier.size(40.dp),
                shape = CircleShape,
                color = Color.White,
                shadowElevation = 6.dp,
            ) {
                Box(contentAlignment = Alignment.Center) {
                    Text(
                        text = "↔",
                        color = Color(0xFF1A1A22),
                        style = MaterialTheme.typography.titleMedium,
                    )
                }
            }
        }

        if (zoomScale > 1.05f) {
            val formattedZoom = String.format(StyloFormatters.TR_LOCALE, "%.1f", zoomScale)
            SliderLabelPill(
                text = stringResource(R.string.slider_zoom_indicator, formattedZoom),
                modifier = Modifier
                    .align(Alignment.BottomCenter)
                    .padding(bottom = 12.dp),
            )
        }
    }
}

@Composable
private fun SliderLabelPill(
    text: String,
    modifier: Modifier = Modifier,
) {
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(50),
        color = Color.Black.copy(alpha = 0.68f),
    ) {
        Text(
            text = text,
            color = Color.White,
            style = MaterialTheme.typography.labelSmall,
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
        )
    }
}
