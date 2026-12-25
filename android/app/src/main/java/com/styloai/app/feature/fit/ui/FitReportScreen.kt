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
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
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
import androidx.compose.ui.res.pluralStringResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.styloai.app.R
import com.styloai.app.core.localization.StyloFormatters
import com.styloai.app.feature.fit.data.FitReportResponseDto
import com.styloai.app.feature.fit.data.RegionFitDetailDto
import com.styloai.app.feature.outfits.data.OutfitSuggestionCardDto
import com.styloai.app.feature.outfits.ui.OutfitCarouselSection
import com.styloai.app.feature.outfits.ui.OutfitOccasionOption
import com.styloai.app.feature.outfits.ui.OutfitRecommendUiState
import com.styloai.app.ui.components.StyloErrorCard
import com.styloai.app.ui.components.StyloLoadingSkeleton
import com.styloai.app.ui.components.minTouchTarget
import com.styloai.app.ui.theme.StyloThemeTokens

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
                    color = MaterialTheme.colorScheme.surface,
                ) {
                    FlowRow(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp, vertical = 12.dp),
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        if (onAddToWardrobe != null) {
                            OutlinedButton(
                                onClick = { onAddToWardrobe(report) },
                                border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary),
                                modifier = Modifier.minTouchTarget(),
                            ) {
                                Text(
                                    text = stringResource(R.string.fit_btn_add_to_wardrobe),
                                    color = MaterialTheme.colorScheme.primary,
                                )
                            }
                        }
                        Button(
                            onClick = { onNavigateToVirtualTryOn(report.productId) },
                            modifier = Modifier
                                .weight(1f)
                                .minTouchTarget(),
                        ) {
                            Text(stringResource(R.string.fit_btn_virtual_try_on))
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
                    text = stringResource(R.string.fit_title),
                    style = MaterialTheme.typography.headlineSmall,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.weight(1f),
                )
                OutlinedButton(
                    onClick = onNavigateBack,
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(stringResource(R.string.action_back))
                }
            }

            if (state.isLoading) {
                StyloLoadingSkeleton(
                    rowCount = 5,
                    blockHeight = 24.dp,
                    modifier = Modifier.padding(vertical = 12.dp),
                )
            }

            state.errorMessage?.takeIf { !state.needsBodyMeasurements }?.let { msg ->
                StyloErrorCard(
                    message = msg,
                    requestId = state.errorRequestId,
                    onRetry = { onLoadReport(productId) },
                )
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
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary),
                        modifier = Modifier
                            .fillMaxWidth()
                            .minTouchTarget(),
                    ) {
                        Text(
                            text = stringResource(R.string.fit_btn_save_outfit_to_wardrobe),
                            color = MaterialTheme.colorScheme.primary,
                        )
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
    val extended = StyloThemeTokens.extendedColors
    val ringColor = if (displayedScore >= 75) extended.positiveAccent else extended.warningAccent
    val trackColor = MaterialTheme.colorScheme.outlineVariant
    val ringCd = stringResource(R.string.cd_fit_score_ring, displayedScore, selectedSize)

    Card(
        shape = RoundedCornerShape(20.dp),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.primaryContainer,
        ),
        border = BorderStroke(1.dp, extended.glassBorder),
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            horizontalArrangement = Arrangement.spacedBy(16.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Box(
                modifier = Modifier
                    .size(92.dp)
                    .semantics(mergeDescendants = true) {
                        contentDescription = ringCd
                    },
                contentAlignment = Alignment.Center,
            ) {
                Canvas(modifier = Modifier.fillMaxSize()) {
                    val strokeWidth = 10.dp.toPx()
                    drawArc(
                        color = trackColor,
                        startAngle = 0f,
                        sweepAngle = 360f,
                        useCenter = false,
                        style = Stroke(width = strokeWidth, cap = StrokeCap.Round),
                    )
                    drawArc(
                        color = ringColor,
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
                        color = MaterialTheme.colorScheme.onPrimaryContainer,
                    )
                    Text(
                        text = stringResource(R.string.fit_score_out_of_100),
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.onPrimaryContainer.copy(alpha = 0.85f),
                    )
                }
            }

            Column(
                modifier = Modifier.weight(1f),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                Text(
                    text = stringResource(R.string.fit_selected_size, selectedSize),
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                    color = MaterialTheme.colorScheme.onPrimaryContainer,
                )
                Text(
                    text = if (selectedSize == report.recommendedSize) {
                        stringResource(R.string.fit_recommended_balanced_desc)
                    } else {
                        stringResource(R.string.fit_alternative_preview_desc, report.recommendedSize)
                    },
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onPrimaryContainer.copy(alpha = 0.9f),
                )
                if (report.isEstimatedChart) {
                    AssistChip(
                        onClick = {},
                        label = { Text(stringResource(R.string.fit_estimated_chart_chip)) },
                        modifier = Modifier.minTouchTarget(),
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
    val recTag = stringResource(R.string.fit_size_tag_recommended)
    val altTag = stringResource(R.string.fit_size_tag_alternative)

    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(
            text = stringResource(R.string.fit_size_options_title),
            style = MaterialTheme.typography.titleSmall,
            fontWeight = FontWeight.SemiBold,
        )
        FlowRow(
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            availableSizes.forEach { size ->
                val tag = when (size) {
                    report.recommendedSize -> recTag
                    report.alternativeSize -> altTag
                    else -> ""
                }
                FilterChip(
                    selected = selectedSize == size,
                    onClick = { onSelectSize(size) },
                    label = { Text("$size$tag") },
                    modifier = Modifier.minTouchTarget(),
                )
            }
        }
    }
}

@Composable
private fun RegionalFitBarsCard(regionFit: Map<String, RegionFitDetailDto>) {
    val extended = StyloThemeTokens.extendedColors
    Card(
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border = BorderStroke(1.dp, extended.cardBorder),
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Text(
                text = stringResource(R.string.fit_regional_analysis_title),
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.SemiBold,
            )
            regionFit.forEach { (regionKey, detail) ->
                val regionLabel = regionNameLocalized(regionKey)
                val (fitLabel, barColor, progress) = regionVisualsLocalized(detail.label)
                val deltaText = StyloFormatters.formatSignedDeltaCm(detail.deltaCm)
                val barCd = stringResource(
                    R.string.cd_fit_regional_bar,
                    regionLabel,
                    fitLabel,
                    deltaText,
                )
                Column(
                    modifier = Modifier.semantics(mergeDescendants = true) {
                        contentDescription = barCd
                    },
                    verticalArrangement = Arrangement.spacedBy(4.dp),
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                    ) {
                        Text(
                            text = regionLabel,
                            style = MaterialTheme.typography.bodyMedium,
                            fontWeight = FontWeight.Medium,
                        )
                        Text(
                            text = "$fitLabel ($deltaText)",
                            style = MaterialTheme.typography.bodySmall,
                            color = barColor,
                            fontWeight = FontWeight.SemiBold,
                        )
                    }
                    LinearProgressIndicator(
                        progress = { progress },
                        color = barColor,
                        trackColor = MaterialTheme.colorScheme.surfaceVariant,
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
    val extended = StyloThemeTokens.extendedColors
    Card(
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = extended.glassSurface),
        border = BorderStroke(1.dp, extended.glassBorder),
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            Text(
                text = stringResource(R.string.fit_why_it_fits_title),
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.SemiBold,
                color = MaterialTheme.colorScheme.primary,
            )
            report.explanation.whyItFits.forEach { bullet ->
                Text(
                    text = "• $bullet",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurface,
                )
            }
            if (report.explanation.sizeAdvice.isNotBlank()) {
                Spacer(modifier = Modifier.height(4.dp))
                Text(
                    text = stringResource(
                        R.string.fit_size_advice_prefix,
                        report.explanation.sizeAdvice,
                    ),
                    style = MaterialTheme.typography.bodyMedium,
                    fontWeight = FontWeight.Medium,
                    color = MaterialTheme.colorScheme.onSurface,
                )
            }
        }
    }

    val allWatchOuts = (report.explanation.watchOuts + report.warnings.map { it.messageTr }).distinct()
    if (allWatchOuts.isNotEmpty()) {
        Card(
            shape = RoundedCornerShape(16.dp),
            colors = CardDefaults.cardColors(
                containerColor = MaterialTheme.colorScheme.secondaryContainer,
            ),
            border = BorderStroke(1.dp, MaterialTheme.colorScheme.secondary.copy(alpha = 0.35f)),
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(
                        text = stringResource(R.string.fit_watch_outs_title),
                        style = MaterialTheme.typography.titleSmall,
                        fontWeight = FontWeight.SemiBold,
                        color = MaterialTheme.colorScheme.onSecondaryContainer,
                        modifier = Modifier.weight(1f),
                    )
                    Text(
                        text = pluralStringResource(
                            R.plurals.fit_warnings_count,
                            allWatchOuts.size,
                            allWatchOuts.size,
                        ),
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.onSecondaryContainer,
                    )
                }
                allWatchOuts.forEach { item ->
                    Text(
                        text = "• $item",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSecondaryContainer,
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
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.7f),
        ),
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text(
                text = stringResource(R.string.fit_feedback_title),
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.SemiBold,
            )
            OutlinedTextField(
                value = state.feedbackNote,
                onValueChange = onFeedbackNoteChange,
                label = { Text(stringResource(R.string.fit_feedback_note_label)) },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                val feedbackOptions = listOf(
                    "too_small" to stringResource(R.string.fit_feedback_too_small),
                    "ideal" to stringResource(R.string.fit_feedback_ideal),
                    "too_large" to stringResource(R.string.fit_feedback_too_large),
                )
                feedbackOptions.forEach { (code, label) ->
                    FilterChip(
                        selected = state.submittedFeedback == code,
                        enabled = !state.isSubmittingFeedback,
                        onClick = { onSubmitFeedback(code) },
                        label = { Text(label) },
                        modifier = Modifier.minTouchTarget(),
                    )
                }
            }
            state.feedbackMessage?.let { msg ->
                Text(
                    text = msg,
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.primary,
                    fontWeight = FontWeight.Medium,
                )
            }
        }
    }
}

@Composable
private fun regionNameLocalized(key: String): String = when (key) {
    "chest" -> stringResource(R.string.fit_region_chest)
    "waist" -> stringResource(R.string.fit_region_waist)
    "hip" -> stringResource(R.string.fit_region_hip)
    "shoulder" -> stringResource(R.string.fit_region_shoulder)
    "inseam" -> stringResource(R.string.fit_region_inseam)
    "length" -> stringResource(R.string.fit_region_length)
    else -> key.replaceFirstChar { it.uppercase() }
}

@Composable
private fun regionVisualsLocalized(label: String): Triple<String, Color, Float> {
    val extended = StyloThemeTokens.extendedColors
    return when (label) {
        "ideal" -> Triple(stringResource(R.string.fit_label_ideal), extended.positiveAccent, 0.72f)
        "relaxed" -> Triple(stringResource(R.string.fit_label_relaxed), extended.positiveAccent, 0.85f)
        "loose" -> Triple(stringResource(R.string.fit_label_loose), extended.warningAccent, 0.95f)
        "tight" -> Triple(stringResource(R.string.fit_label_tight), extended.warningAccent, 0.35f)
        else -> Triple(label, extended.warningAccent, 0.5f)
    }
}
