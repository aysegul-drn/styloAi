package com.styloai.app.feature.wardrobe.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import com.styloai.app.feature.wardrobe.data.RegionalCompareDiffDto
import com.styloai.app.feature.wardrobe.data.WardrobeCompareResponseDto
import com.styloai.app.feature.wardrobe.data.WardrobeCompareSideDto
import com.styloai.app.ui.theme.EarthBrown
import com.styloai.app.ui.theme.EarthBrownContainer
import com.styloai.app.ui.theme.ForestGreen
import com.styloai.app.ui.theme.ForestGreenContainer
import com.styloai.app.ui.theme.OnEarthBrownContainer
import com.styloai.app.ui.theme.OnForestGreenContainer
import com.styloai.app.ui.theme.PureWhiteSurface
import com.styloai.app.ui.theme.SoftSurfaceVariant
import java.util.Locale

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun CompareScreen(
    initialLeftId: String?,
    initialRightId: String?,
    state: CompareUiState,
    onInitializePair: (String?, String?) -> Unit,
    onToggleCandidate: (String) -> Unit,
    onSwapSides: () -> Unit,
    onRetry: () -> Unit,
    onNavigateBack: () -> Unit,
) {
    LaunchedEffect(initialLeftId, initialRightId) {
        onInitializePair(initialLeftId, initialRightId)
    }

    Scaffold(modifier = Modifier.fillMaxSize()) { innerPadding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding)
                .padding(horizontal = 16.dp, vertical = 12.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    text = "Yan Yana Kıyaslama",
                    style = MaterialTheme.typography.headlineSmall,
                    fontWeight = FontWeight.SemiBold,
                )
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (state.canCompare) {
                        OutlinedButton(onClick = onSwapSides) {
                            Text("Yer Değiştir")
                        }
                    }
                    OutlinedButton(onClick = onNavigateBack) {
                        Text("Geri")
                    }
                }
            }

            if (state.availableItems.size >= 2) {
                Text(
                    text = "Kıyaslanacak 2 gardırop ürününü seçin:",
                    style = MaterialTheme.typography.labelLarge,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    state.availableItems.forEach { item ->
                        val selectedIndex = state.selectedIds.indexOf(item.id)
                        val prefix = when (selectedIndex) {
                            0 -> "1 · "
                            1 -> "2 · "
                            else -> ""
                        }
                        FilterChip(
                            selected = selectedIndex >= 0,
                            onClick = { onToggleCandidate(item.id) },
                            label = {
                                Text(
                                    text = "$prefix${item.title.take(22)}",
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis,
                                )
                            },
                        )
                    }
                }
            }

            if (state.isLoading) {
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(vertical = 28.dp),
                    contentAlignment = Alignment.Center,
                ) {
                    CircularProgressIndicator(color = ForestGreen)
                }
            }

            state.errorMessage?.let { msg ->
                Card(
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.errorContainer,
                    ),
                ) {
                    Column(
                        modifier = Modifier.padding(14.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        Text(
                            text = msg,
                            color = MaterialTheme.colorScheme.onErrorContainer,
                        )
                        if (state.canCompare) {
                            OutlinedButton(onClick = onRetry) {
                                Text("Tekrar Dene")
                            }
                        }
                    }
                }
            }

            state.comparison?.let { cmp ->
                ComparisonContent(cmp = cmp)
            }
        }
    }
}

@Composable
private fun ComparisonContent(cmp: WardrobeCompareResponseDto) {
    Surface(
        shape = RoundedCornerShape(16.dp),
        color = ForestGreenContainer,
        modifier = Modifier.fillMaxWidth(),
    ) {
        Text(
            text = cmp.summaryTr,
            style = MaterialTheme.typography.bodyMedium,
            fontWeight = FontWeight.Medium,
            color = OnForestGreenContainer,
            modifier = Modifier.padding(14.dp),
        )
    }

    // Product Header Columns
    TwoColumnSectionCard(title = "Aday Ürünler") {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            ProductHeaderColumn(side = cmp.left, modifier = Modifier.weight(1f))
            ProductHeaderColumn(side = cmp.right, modifier = Modifier.weight(1f))
        }
    }

    // 1. Uyum Skoru
    TwoColumnSectionCard(title = "Uyum Skoru") {
        val leftWins = (cmp.scoreDelta ?: 0) > 0
        val rightWins = (cmp.scoreDelta ?: 0) < 0
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            ScoreCell(
                score = cmp.left.fitScore,
                isHighlighted = leftWins,
                modifier = Modifier.weight(1f),
            )
            ScoreCell(
                score = cmp.right.fitScore,
                isHighlighted = rightWins,
                modifier = Modifier.weight(1f),
            )
        }
    }

    // 2. Önerilen Beden & Bölgesel Ölçü Farkları
    TwoColumnSectionCard(title = "Önerilen Beden") {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            SizeCell(side = cmp.left, modifier = Modifier.weight(1f))
            SizeCell(side = cmp.right, modifier = Modifier.weight(1f))
        }

        if (cmp.regionalDeltas.isNotEmpty()) {
            HorizontalDivider(modifier = Modifier.padding(vertical = 8.dp))
            Text(
                text = "Bölgesel Bolluk / Oturuş Farkları",
                style = MaterialTheme.typography.labelLarge,
                fontWeight = FontWeight.SemiBold,
            )
            cmp.regionalDeltas.forEach { diff ->
                RegionalDiffRow(diff = diff)
            }
        }
    }

    // 3. Kumaş & Mevsim Uyarıları
    TwoColumnSectionCard(title = "Kumaş & Mevsim Uyarıları") {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            FabricAndWarningsCell(side = cmp.left, modifier = Modifier.weight(1f))
            FabricAndWarningsCell(side = cmp.right, modifier = Modifier.weight(1f))
        }
    }

    // 4. Sanal Kabin Görünümü
    TwoColumnSectionCard(title = "Sanal Kabin Görünümü") {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            TryOnPreviewCell(side = cmp.left, modifier = Modifier.weight(1f))
            TryOnPreviewCell(side = cmp.right, modifier = Modifier.weight(1f))
        }
        Text(
            text = "Not: Sanal kabin görselleri yapay zekâ tahmini duruştur; kesin ölçü kararı için Uyum Skoru ve Önerilen Beden satırlarını esas alın.",
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }

    Spacer(modifier = Modifier.height(12.dp))
}

@Composable
private fun TwoColumnSectionCard(
    title: String,
    content: @Composable () -> Unit,
) {
    Card(
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = PureWhiteSurface),
        border = BorderStroke(1.dp, SoftSurfaceVariant),
        modifier = Modifier.fillMaxWidth(),
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Text(
                text = title,
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.Bold,
                color = ForestGreen,
            )
            content()
        }
    }
}

@Composable
private fun ProductHeaderColumn(
    side: WardrobeCompareSideDto,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier,
        verticalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        Text(
            text = side.productSnapshot.title,
            style = MaterialTheme.typography.titleSmall,
            fontWeight = FontWeight.SemiBold,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
        )
        side.productSnapshot.brand?.takeIf { it.isNotBlank() }?.let { brand ->
            Text(
                text = brand,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
        Text(
            text = "${categoryGroupLabelTr(side.categoryGroup)} · ${seasonLabelTr(side.seasonTag)}",
            style = MaterialTheme.typography.labelSmall,
            color = EarthBrown,
        )
    }
}

@Composable
private fun ScoreCell(
    score: Int?,
    isHighlighted: Boolean,
    modifier: Modifier = Modifier,
) {
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(14.dp),
        color = if (isHighlighted) ForestGreenContainer else SoftSurfaceVariant.copy(alpha = 0.5f),
    ) {
        Column(
            modifier = Modifier.padding(12.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Text(
                text = score?.let { "$it / 100" } ?: "Rapor Yok",
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.Bold,
                color = if (isHighlighted) OnForestGreenContainer else MaterialTheme.colorScheme.onSurface,
            )
            if (isHighlighted) {
                Text(
                    text = "Daha Yüksek Uyum",
                    style = MaterialTheme.typography.labelSmall,
                    color = ForestGreen,
                )
            }
        }
    }
}

@Composable
private fun SizeCell(
    side: WardrobeCompareSideDto,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier,
        verticalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        Text(
            text = side.recommendedSize ?: "Hesaplanmadı",
            style = MaterialTheme.typography.titleMedium,
            fontWeight = FontWeight.Bold,
        )
        side.alternativeSize?.let { alt ->
            Text(
                text = "Alternatif: $alt",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
        if (side.isEstimatedChart) {
            Text(
                text = "Tahmini TR/EU tablosu",
                style = MaterialTheme.typography.labelSmall,
                color = EarthBrown,
            )
        }
    }
}

@Composable
private fun RegionalDiffRow(diff: RegionalCompareDiffDto) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 2.dp),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            text = formatDelta(diff.leftDeltaCm, diff.leftLabel),
            style = MaterialTheme.typography.bodySmall,
            modifier = Modifier.weight(1f),
        )
        Text(
            text = diff.regionLabelTr,
            style = MaterialTheme.typography.labelMedium,
            fontWeight = FontWeight.SemiBold,
            modifier = Modifier.padding(horizontal = 8.dp),
        )
        Text(
            text = formatDelta(diff.rightDeltaCm, diff.rightLabel),
            style = MaterialTheme.typography.bodySmall,
            modifier = Modifier.weight(1f),
        )
    }
}

private fun formatDelta(deltaCm: Double?, label: String?): String {
    if (deltaCm == null) return "-"
    val sign = if (deltaCm >= 0) "+" else ""
    val formatted = String.format(Locale.US, "%s%.1f cm", sign, deltaCm)
    val labelTr = when (label) {
        "tight" -> "Dar"
        "ideal" -> "İdeal"
        "relaxed" -> "Rahat"
        "loose" -> "Bol"
        else -> null
    }
    return if (labelTr != null) "$formatted ($labelTr)" else formatted
}

@Composable
private fun FabricAndWarningsCell(
    side: WardrobeCompareSideDto,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier,
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        Text(
            text = side.fabricSummaryTr,
            style = MaterialTheme.typography.bodySmall,
            fontWeight = FontWeight.Medium,
        )
        Surface(
            shape = RoundedCornerShape(8.dp),
            color = EarthBrownContainer,
        ) {
            Text(
                text = seasonLabelTr(side.seasonTag),
                style = MaterialTheme.typography.labelSmall,
                color = OnEarthBrownContainer,
                modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
            )
        }
        if (side.warnings.isEmpty()) {
            Text(
                text = "Ek kumaş riski yok",
                style = MaterialTheme.typography.labelSmall,
                color = ForestGreen,
            )
        } else {
            side.warnings.forEach { warning ->
                Text(
                    text = "• ${warning.messageTr}",
                    style = MaterialTheme.typography.labelSmall,
                    color = EarthBrown,
                )
            }
        }
    }
}

@Composable
private fun TryOnPreviewCell(
    side: WardrobeCompareSideDto,
    modifier: Modifier = Modifier,
) {
    val url = side.tryOnPresignedUrl
    if (!url.isNullOrBlank()) {
        AsyncImage(
            model = url,
            contentDescription = "${side.productSnapshot.title} sanal kabin görünümü",
            contentScale = ContentScale.Crop,
            modifier = modifier
                .height(220.dp)
                .clip(RoundedCornerShape(14.dp)),
        )
    } else {
        Surface(
            modifier = modifier.height(220.dp),
            shape = RoundedCornerShape(14.dp),
            color = SoftSurfaceVariant.copy(alpha = 0.55f),
        ) {
            Box(
                contentAlignment = Alignment.Center,
                modifier = Modifier.padding(12.dp),
            ) {
                Text(
                    text = "Sanal kabin çıktısı bulunmuyor",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
        }
    }
}
