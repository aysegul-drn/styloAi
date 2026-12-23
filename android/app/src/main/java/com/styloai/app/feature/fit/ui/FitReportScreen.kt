package com.styloai.app.feature.fit.ui

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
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
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilterChip
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.styloai.app.feature.fit.data.FitReportResponseDto
import com.styloai.app.feature.fit.data.RegionFitDetailDto
import com.styloai.app.feature.outfits.data.OutfitSuggestionCardDto
import com.styloai.app.feature.outfits.ui.OutfitCarouselSection
import com.styloai.app.feature.outfits.ui.OutfitOccasionOption
import com.styloai.app.feature.outfits.ui.OutfitRecommendUiState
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
fun FitReportScreen(
    productId: String,
    state: FitReportUiState,
    onLoadReport: (String) -> Unit,
    onSelectSize: (String) -> Unit,
    onFeedbackNoteChange: (String) -> Unit,
    onSubmitFeedback: (String) -> Unit,
    onNavigateToMissingMeasurements: () -> Unit,
    onNavigateToVirtualTryOn: (String) -> Unit,
    onNavigateBack: () -> Unit,
    outfitState: OutfitRecommendUiState = OutfitRecommendUiState(),
    onLoadOutfits: (String) -> Unit = {},
    onSelectOutfitOccasion: (OutfitOccasionOption) -> Unit = {},
    onAddToWardrobe: ((FitReportResponseDto) -> Unit)? = null,
    onSaveOutfit: ((FitReportResponseDto, String, List<OutfitSuggestionCardDto>) -> Unit)? = null,
) {
    LaunchedEffect(productId) {
        onLoadReport(productId)
    }

    LaunchedEffect(state.needsBodyMeasurements) {
        if (state.needsBodyMeasurements) {
            onNavigateToMissingMeasurements()
        }
    }

    Scaffold(
        modifier = Modifier.fillMaxSize(),
        bottomBar = {
            state.report?.let { report ->
                Surface(
                    tonalElevation = 4.dp,
                    shadowElevation = 6.dp,
                    color = PureWhiteSurface,
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp, vertical = 12.dp),
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        if (onAddToWardrobe != null) {
                            OutlinedButton(
                                onClick = { onAddToWardrobe(report) },
                                border = BorderStroke(1.dp, ForestGreen),
                            ) {
                                Text("Gardıroba Ekle", color = ForestGreen)
                            }
                        }
                        Button(
                            onClick = { onNavigateToVirtualTryOn(report.productId) },
                            colors = ButtonDefaults.buttonColors(containerColor = ForestGreen),
                            modifier = Modifier.weight(1f),
                        ) {
                            Text("Üzerimde Gör (Sanal Kabin)")
                        }
                    }
                }
            }
        },
    ) { innerPadding ->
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
                    text = "Beden Uyum Raporu",
                    style = MaterialTheme.typography.headlineSmall,
                    fontWeight = FontWeight.SemiBold,
                )
                OutlinedButton(onClick = onNavigateBack) {
                    Text("Geri")
                }
            }

            if (state.isLoading) {
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(vertical = 32.dp),
                    contentAlignment = Alignment.Center,
                ) {
                    CircularProgressIndicator(color = ForestGreen)
                }
            }

            state.errorMessage?.takeIf { !state.needsBodyMeasurements }?.let { msg ->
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
                        OutlinedButton(onClick = { onLoadReport(productId) }) {
                            Text("Tekrar Dene")
                        }
                    }
                }
            }

            state.report?.let { report ->
                ScoreAndBadgeCard(
                    report = report,
                    displayedScore = state.displayedScore,
                    selectedSize = state.selectedSize ?: report.recommendedSize,
                )

                SizeSelectorSection(
                    report = report,
                    selectedSize = state.selectedSize ?: report.recommendedSize,
                    onSelectSize = onSelectSize,
                )

                RegionalFitBarsCard(regionFit = state.displayedRegionFit)

                ExplanationCardsSection(report = report)

                QuickFeedbackCard(
                    state = state,
                    onFeedbackNoteChange = onFeedbackNoteChange,
                    onSubmitFeedback = onSubmitFeedback,
                )

                OutfitCarouselSection(
                    productHash = report.productHash,
                    state = outfitState,
                    onLoadForProduct = onLoadOutfits,
                    onSelectOccasion = onSelectOutfitOccasion,
                )

                val outfitItems = outfitState.response?.items.orEmpty()
                if (onSaveOutfit != null && outfitItems.isNotEmpty()) {
                    OutlinedButton(
                        onClick = {
                            onSaveOutfit(
                                report,
                                outfitState.selectedOccasion.apiValue,
                                outfitItems,
                            )
                        },
                        border = BorderStroke(1.dp, ForestGreen),
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Text("Bu Kombini Gardıroba Kaydet", color = ForestGreen)
                    }
                }

                Spacer(modifier = Modifier.height(8.dp))
            }
        }
    }
}

@Composable
private fun ScoreAndBadgeCard(
    report: FitReportResponseDto,
    displayedScore: Int,
    selectedSize: String,
) {
    val animatedSweep by animateFloatAsState(
        targetValue = (displayedScore.coerceIn(0, 100) / 100f) * 360f,
        animationSpec = tween(durationMillis = 700),
        label = "fit_score_ring",
    )

    Card(
        shape = RoundedCornerShape(20.dp),
        colors = CardDefaults.cardColors(containerColor = ForestGreenContainer.copy(alpha = 0.55f)),
        border = BorderStroke(1.dp, ForestGreen.copy(alpha = 0.2f)),
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            horizontalArrangement = Arrangement.spacedBy(16.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Box(
                modifier = Modifier.size(92.dp),
                contentAlignment = Alignment.Center,
            ) {
                Canvas(modifier = Modifier.fillMaxSize()) {
                    val strokeWidth = 10.dp.toPx()
                    drawArc(
                        color = SoftSurfaceVariant,
                        startAngle = 0f,
                        sweepAngle = 360f,
                        useCenter = false,
                        style = Stroke(width = strokeWidth, cap = StrokeCap.Round),
                    )
                    drawArc(
                        color = if (displayedScore >= 75) ForestGreen else EarthBrown,
                        startAngle = -90f,
                        sweepAngle = animatedSweep,
                        useCenter = false,
                        style = Stroke(width = strokeWidth, cap = StrokeCap.Round),
                    )
                }
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(
                        text = "$displayedScore",
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.Bold,
                        color = OnForestGreenContainer,
                    )
                    Text(
                        text = "/100",
                        style = MaterialTheme.typography.labelSmall,
                        color = OnForestGreenContainer.copy(alpha = 0.7f),
                    )
                }
            }

            Column(
                modifier = Modifier.weight(1f),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                Text(
                    text = "Seçili Beden: $selectedSize",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                    color = OnForestGreenContainer,
                )
                Text(
                    text = if (selectedSize == report.recommendedSize) {
                        "Sizin için önerilen en dengeli beden."
                    } else {
                        "Alternatif beden önizlemesi (Önerilen: ${report.recommendedSize})."
                    },
                    style = MaterialTheme.typography.bodySmall,
                    color = OnForestGreenContainer.copy(alpha = 0.85f),
                )
                if (report.isEstimatedChart) {
                    AssistChip(
                        onClick = {},
                        label = { Text("Tahmini Kategori Tablosu") },
                    )
                }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun SizeSelectorSection(
    report: FitReportResponseDto,
    selectedSize: String,
    onSelectSize: (String) -> Unit,
) {
    val availableSizes = if (report.sizeRegions.isNotEmpty()) {
        report.sizeRegions.keys.toList()
    } else {
        listOfNotNull(report.recommendedSize, report.alternativeSize).distinct()
    }

    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(
            text = "Beden Seçenekleri",
            style = MaterialTheme.typography.titleSmall,
            fontWeight = FontWeight.SemiBold,
        )
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            availableSizes.forEach { size ->
                val tag = when (size) {
                    report.recommendedSize -> " • Önerilen"
                    report.alternativeSize -> " • Alternatif"
                    else -> ""
                }
                FilterChip(
                    selected = selectedSize == size,
                    onClick = { onSelectSize(size) },
                    label = { Text("$size$tag") },
                )
            }
        }
    }
}

@Composable
private fun RegionalFitBarsCard(regionFit: Map<String, RegionFitDetailDto>) {
    Card(
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = PureWhiteSurface),
        border = BorderStroke(1.dp, SoftSurfaceVariant),
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Text(
                text = "Bölgesel Uyum Analizi",
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.SemiBold,
            )
            regionFit.forEach { (regionKey, detail) ->
                val (labelTr, barColor, progress) = regionVisuals(detail.label)
                val deltaText = String.format(Locale.US, "%+.1f cm", detail.deltaCm)
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                    ) {
                        Text(
                            text = regionNameTr(regionKey),
                            style = MaterialTheme.typography.bodyMedium,
                            fontWeight = FontWeight.Medium,
                        )
                        Text(
                            text = "$labelTr ($deltaText)",
                            style = MaterialTheme.typography.bodySmall,
                            color = barColor,
                            fontWeight = FontWeight.SemiBold,
                        )
                    }
                    LinearProgressIndicator(
                        progress = { progress },
                        color = barColor,
                        trackColor = SoftSurfaceVariant,
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(8.dp),
                    )
                }
            }
        }
    }
}

@Composable
private fun ExplanationCardsSection(report: FitReportResponseDto) {
    Card(
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = PureWhiteSurface.copy(alpha = 0.92f)),
        border = BorderStroke(1.dp, ForestGreen.copy(alpha = 0.25f)),
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            Text(
                text = "Neden Yakışır",
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.SemiBold,
                color = ForestGreen,
            )
            report.explanation.whyItFits.forEach { bullet ->
                Text(
                    text = "• $bullet",
                    style = MaterialTheme.typography.bodyMedium,
                )
            }
            if (report.explanation.sizeAdvice.isNotBlank()) {
                Spacer(modifier = Modifier.height(4.dp))
                Text(
                    text = "Beden Tavsiyesi: ${report.explanation.sizeAdvice}",
                    style = MaterialTheme.typography.bodyMedium,
                    fontWeight = FontWeight.Medium,
                    color = OnForestGreenContainer,
                )
            }
        }
    }

    val allWatchOuts = (report.explanation.watchOuts + report.warnings.map { it.messageTr }).distinct()
    if (allWatchOuts.isNotEmpty()) {
        Card(
            shape = RoundedCornerShape(16.dp),
            colors = CardDefaults.cardColors(containerColor = EarthBrownContainer.copy(alpha = 0.65f)),
            border = BorderStroke(1.dp, EarthBrown.copy(alpha = 0.25f)),
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                Text(
                    text = "Dikkat Edilmesi Gerekenler",
                    style = MaterialTheme.typography.titleSmall,
                    fontWeight = FontWeight.SemiBold,
                    color = OnEarthBrownContainer,
                )
                allWatchOuts.forEach { item ->
                    Text(
                        text = "• $item",
                        style = MaterialTheme.typography.bodyMedium,
                        color = OnEarthBrownContainer,
                    )
                }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun QuickFeedbackCard(
    state: FitReportUiState,
    onFeedbackNoteChange: (String) -> Unit,
    onSubmitFeedback: (String) -> Unit,
) {
    Card(
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = SoftSurfaceVariant.copy(alpha = 0.6f)),
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text(
                text = "Kalıp Nasıldı?",
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.SemiBold,
            )
            OutlinedTextField(
                value = state.feedbackNote,
                onValueChange = onFeedbackNoteChange,
                label = { Text("İsteğe bağlı bölge notu (ör. Göğüs kısmı dar)") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf(
                    "too_small" to "Çok Dar",
                    "ideal" to "İdeal",
                    "too_large" to "Bol",
                ).forEach { (code, label) ->
                    FilterChip(
                        selected = state.submittedFeedback == code,
                        enabled = !state.isSubmittingFeedback,
                        onClick = { onSubmitFeedback(code) },
                        label = { Text(label) },
                    )
                }
            }
            state.feedbackMessage?.let { msg ->
                Text(
                    text = msg,
                    style = MaterialTheme.typography.bodySmall,
                    color = ForestGreen,
                    fontWeight = FontWeight.Medium,
                )
            }
        }
    }
}

private fun regionNameTr(key: String): String = when (key) {
    "chest" -> "Göğüs"
    "waist" -> "Bel"
    "hip" -> "Basen"
    "shoulder" -> "Omuz"
    "inseam" -> "Boy / Paça"
    else -> key.replaceFirstChar { it.uppercase() }
}

private fun regionVisuals(label: String): Triple<String, Color, Float> = when (label) {
    "ideal" -> Triple("İdeal", ForestGreen, 0.72f)
    "relaxed" -> Triple("Rahat", ForestGreen.copy(alpha = 0.75f), 0.85f)
    "loose" -> Triple("Bol", EarthBrown, 0.95f)
    "tight" -> Triple("Dar", EarthBrown, 0.35f)
    else -> Triple(label, EarthBrown, 0.5f)
}
