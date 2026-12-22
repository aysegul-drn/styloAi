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
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.ProgressBarRangeInfo
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.progressBarRangeInfo
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.setProgress
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import kotlin.math.roundToInt

/**
 * High-precision 60fps Before/After comparison slider with synchronized zoom/pan
 * and TalkBack accessibility support.
 */
@Composable
fun BeforeAfterSlider(
    beforeImageUrl: String?,
    afterImageUrl: String?,
    modifier: Modifier = Modifier,
    initialFraction: Float = 0.5f,
) {
    var dividerFraction by remember(initialFraction) {
        mutableFloatStateOf(initialFraction.coerceIn(0f, 1f))
    }
    var zoomScale by remember { mutableStateOf(1f) }
    var panOffset by remember { mutableStateOf(Offset.Zero) }

    val afterPercent = (dividerFraction * 100f).roundToInt()
    val beforePercent = 100 - afterPercent

    BoxWithConstraints(
        modifier = modifier
            .clip(RoundedCornerShape(20.dp))
            .clipToBounds()
            .background(Color(0xFF141418))
            .semantics(mergeDescendants = false) {
                contentDescription = "Önce ve Sonra karşılaştırma kaydırıcısı"
                stateDescription = "%$beforePercent Önce, %$afterPercent Sonra"
                progressBarRangeInfo = ProgressBarRangeInfo(
                    current = dividerFraction,
                    range = 0f..1f,
                    steps = 19,
                )
                setProgress(label = "Kaydırıcı konumu") { target ->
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
        val widthPx = with(LocalDensity.current) { maxWidth.toPx().coerceAtLeast(1f) }
        val handleX = (dividerFraction * widthPx).roundToInt()

        val sharedTransform = Modifier
            .fillMaxSize()
            .graphicsLayer {
                scaleX = zoomScale
                scaleY = zoomScale
                translationX = panOffset.x
                translationY = panOffset.y
            }

        // Base layer: VTON "Sonra" image
        AsyncImage(
            model = afterImageUrl,
            contentDescription = "Sanal kabin sonucu (Sonra)",
            contentScale = ContentScale.Crop,
            modifier = sharedTransform,
        )

        // Clipped overlay layer: Original "Önce" image aligned pixel-for-pixel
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
                    model = beforeImageUrl,
                    contentDescription = "Orijinal tam boy fotoğraf (Önce)",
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
                        text = "Önce fotoğrafı yok",
                        color = Color.White.copy(alpha = 0.7f),
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
            }
        }

        // Corner labels
        SliderLabelPill(
            text = "Önce",
            modifier = Modifier
                .align(Alignment.TopStart)
                .padding(12.dp),
        )
        SliderLabelPill(
            text = "Sonra • AI",
            modifier = Modifier
                .align(Alignment.TopEnd)
                .padding(12.dp),
        )

        // Vertical divider line + draggable thumb
        Box(
            modifier = Modifier
                .offset { IntOffset(handleX - 24, 0) }
                .width(48.dp)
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
                modifier = Modifier.size(38.dp),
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

        // Zoom reset indicator when zoomed
        if (zoomScale > 1.05f) {
            SliderLabelPill(
                text = "Yakınlaştırma: ${"%.1f".format(zoomScale)}x (Çift dokun: sıfırla)",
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
        color = Color.Black.copy(alpha = 0.56f),
    ) {
        Text(
            text = text,
            color = Color.White,
            style = MaterialTheme.typography.labelSmall,
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
        )
    }
}
