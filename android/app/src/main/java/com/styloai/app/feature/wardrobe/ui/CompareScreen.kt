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
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import com.styloai.app.R
import com.styloai.app.core.image.StyloImageCacheKeys
import com.styloai.app.core.localization.StyloFormatters
import com.styloai.app.feature.wardrobe.data.RegionalCompareDiffDto
import com.styloai.app.feature.wardrobe.data.WardrobeCompareResponseDto
import com.styloai.app.feature.wardrobe.data.WardrobeCompareSideDto
import com.styloai.app.ui.components.StyloEmptyState
import com.styloai.app.ui.components.StyloErrorCard
import com.styloai.app.ui.components.StyloLoadingSkeleton
import com.styloai.app.ui.components.minTouchTarget
import com.styloai.app.ui.security.SecureScreenEffect
import com.styloai.app.ui.theme.StyloThemeTokens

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
    // Enable FLAG_SECURE whenever VTON biometric images are rendered on comparison cards
    val hasBiometricPreview = state.comparison?.let { cmp ->
        !cmp.left.tryOnPresignedUrl.isNullOrBlank() || !cmp.right.tryOnPresignedUrl.isNullOrBlank()
    } == true
    SecureScreenEffect(enabled = hasBiometricPreview)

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
            FlowRow(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Text(
                    text = stringResource(R.string.compare_title),
                    style = MaterialTheme.typography.headlineSmall,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.weight(1f),
                )
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (state.canCompare) {
                        OutlinedButton(
                            onClick = onSwapSides,
                            modifier = Modifier.minTouchTarget(),
                        ) {
                            Text(stringResource(R.string.compare_btn_swap))
                        }
                    }
                    OutlinedButton(
                        onClick = onNavigateBack,
                        modifier = Modifier.minTouchTarget(),
                    ) {
                        Text(stringResource(R.string.action_back))
                    }
                }
            }

            if (state.availableItems.size >= 2) {
                Text(
                    text = stringResource(R.string.compare_pick_two_prompt),
                    style = MaterialTheme.typography.labelLarge,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp),
                ) {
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
                            modifier = Modifier.minTouchTarget(),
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
            } else if (!state.isLoading && state.comparison == null) {
                StyloEmptyState(
                    title = stringResource(R.string.compare_empty_title),
                    description = stringResource(R.string.compare_empty_body),
                    primaryActionLabel = stringResource(R.string.action_back),
                    onPrimaryAction = onNavigateBack,
                )
            }

            if (state.isLoading) {
                StyloLoadingSkeleton(
                    rowCount = 4,
                    blockHeight = 28.dp,
                    modifier = Modifier.padding(vertical = 8.dp),
                )
            }

            state.errorMessage?.let { msg ->
                StyloErrorCard(
                    message = msg,
                    requestId = state.errorRequestId,
                    onRetry = if (state.canCompare) onRetry else null,
                )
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
        color = MaterialTheme.colorScheme.primaryContainer,
        modifier = Modifier.fillMaxWidth(),
    ) {
        Text(
            text = cmp.summaryTr,
            style = MaterialTheme.typography.bodyMedium,
            fontWeight = FontWeight.Medium,
            color = MaterialTheme.colorScheme.onPrimaryContainer,
            modifier = Modifier.padding(14.dp),
        )
    }

    TwoColumnSectionCard(title = stringResource(R.string.compare_section_candidates)) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            ProductHeaderColumn(side = cmp.left, modifier = Modifier.weight(1f))
            ProductHeaderColumn(side = cmp.right, modifier = Modifier.weight(1f))
        }
    }

    TwoColumnSectionCard(title = stringResource(R.string.compare_section_fit_score)) {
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

    TwoColumnSectionCard(title = stringResource(R.string.compare_section_recommended_size)) {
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
                text = stringResource(R.string.compare_regional_diffs_subtitle),
                style = MaterialTheme.typography.labelLarge,
                fontWeight = FontWeight.SemiBold,
            )
            cmp.regionalDeltas.forEach { diff ->
                RegionalDiffRow(diff = diff)
            }
        }
    }

    TwoColumnSectionCard(title = stringResource(R.string.compare_section_fabric_warnings)) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            FabricAndWarningsCell(side = cmp.left, modifier = Modifier.weight(1f))
            FabricAndWarningsCell(side = cmp.right, modifier = Modifier.weight(1f))
        }
    }

    TwoColumnSectionCard(title = stringResource(R.string.compare_section_tryon_preview)) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            TryOnPreviewCell(side = cmp.left, modifier = Modifier.weight(1f))
            TryOnPreviewCell(side = cmp.right, modifier = Modifier.weight(1f))
        }
        Text(
            text = stringResource(R.string.compare_tryon_disclaimer),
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
    val extended = StyloThemeTokens.extendedColors
    Card(
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border = BorderStroke(1.dp, extended.cardBorder),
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
                color = MaterialTheme.colorScheme.primary,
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
            text = "${categoryGroupLabelLocalized(side.categoryGroup)} · ${seasonLabelLocalized(side.seasonTag)}",
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.secondary,
        )
    }
}

@Composable
private fun ScoreCell(
    score: Int?,
    isHighlighted: Boolean,
    modifier: Modifier = Modifier,
) {
    val container = if (isHighlighted) {
        MaterialTheme.colorScheme.primaryContainer
    } else {
        MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.65f)
    }
    val contentCol = if (isHighlighted) {
        MaterialTheme.colorScheme.onPrimaryContainer
    } else {
        MaterialTheme.colorScheme.onSurface
    }
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(14.dp),
        color = container,
    ) {
        Column(
            modifier = Modifier.padding(12.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Text(
                text = score?.let { stringResource(R.string.compare_score_value, it) }
                    ?: stringResource(R.string.compare_score_no_report),
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.Bold,
                color = contentCol,
            )
            if (isHighlighted) {
                Text(
                    text = stringResource(R.string.compare_higher_fit_badge),
                    style = MaterialTheme.typography.labelSmall,
                    color = contentCol,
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
            text = side.recommendedSize ?: stringResource(R.string.compare_size_not_calculated),
            style = MaterialTheme.typography.titleMedium,
            fontWeight = FontWeight.Bold,
        )
        side.alternativeSize?.let { alt ->
            Text(
                text = stringResource(R.string.compare_size_alt_prefix, alt),
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
        if (side.isEstimatedChart) {
            Text(
                text = stringResource(R.string.compare_estimated_tr_eu_chart),
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.secondary,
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
            text = formatDeltaLocalized(diff.leftDeltaCm, diff.leftLabel),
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
            text = formatDeltaLocalized(diff.rightDeltaCm, diff.rightLabel),
            style = MaterialTheme.typography.bodySmall,
            modifier = Modifier.weight(1f),
        )
    }
}

@Composable
private fun formatDeltaLocalized(deltaCm: Double?, label: String?): String {
    if (deltaCm == null) return "-"
    val formatted = StyloFormatters.formatSignedDeltaCm(deltaCm)
    val labelTr = when (label) {
        "tight" -> stringResource(R.string.fit_label_tight)
        "ideal" -> stringResource(R.string.fit_label_ideal)
        "relaxed" -> stringResource(R.string.fit_label_relaxed)
        "loose" -> stringResource(R.string.fit_label_loose)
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
            color = MaterialTheme.colorScheme.secondaryContainer,
        ) {
            Text(
                text = seasonLabelLocalized(side.seasonTag),
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSecondaryContainer,
                modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
            )
        }
        if (side.warnings.isEmpty()) {
            Text(
                text = stringResource(R.string.compare_no_extra_fabric_risk),
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.primary,
            )
        } else {
            side.warnings.forEach { warning ->
                Text(
                    text = "• ${warning.messageTr}",
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.secondary,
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
    val context = LocalContext.current
    val url = side.tryOnPresignedUrl
    if (!url.isNullOrBlank()) {
        val stableKey = StyloImageCacheKeys.tryOnResultCacheKey(side.tryOnJobId)
            ?: StyloImageCacheKeys.productCacheKey(side.productHash)
        AsyncImage(
            model = StyloImageCacheKeys.buildStableImageRequest(
                context = context,
                imageUrl = url,
                stableKey = stableKey,
            ),
            contentDescription = stringResource(
                R.string.compare_cd_tryon_preview,
                side.productSnapshot.title,
            ),
            contentScale = ContentScale.Crop,
            modifier = modifier
                .height(220.dp)
                .clip(RoundedCornerShape(14.dp)),
        )
    } else {
        Surface(
            modifier = modifier.height(220.dp),
            shape = RoundedCornerShape(14.dp),
            color = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.65f),
        ) {
            Box(
                contentAlignment = Alignment.Center,
                modifier = Modifier.padding(12.dp),
            ) {
                Text(
                    text = stringResource(R.string.compare_no_tryon_output),
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
        }
    }
}
