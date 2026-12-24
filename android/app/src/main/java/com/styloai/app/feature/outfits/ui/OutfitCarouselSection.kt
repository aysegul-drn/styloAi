package com.styloai.app.feature.outfits.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.styloai.app.R
import com.styloai.app.feature.outfits.data.OutfitMarketplaceLinkDto
import com.styloai.app.feature.outfits.data.OutfitSuggestionCardDto
import com.styloai.app.ui.components.StyloErrorCard
import com.styloai.app.ui.components.StyloLoadingSkeleton
import com.styloai.app.ui.components.minTouchTarget
import com.styloai.app.ui.theme.StyloThemeTokens

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun OutfitCarouselSection(
    productHash: String,
    state: OutfitRecommendUiState,
    onLoadForProduct: (String) -> Unit,
    onSelectOccasion: (OutfitOccasionOption) -> Unit,
    modifier: Modifier = Modifier,
) {
    val context = LocalContext.current

    LaunchedEffect(productHash) {
        if (productHash.isNotBlank()) {
            onLoadForProduct(productHash)
        }
    }

    Column(
        modifier = modifier.fillMaxWidth(),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        Text(
            text = stringResource(R.string.outfit_section_title),
            style = MaterialTheme.typography.titleMedium,
            fontWeight = FontWeight.SemiBold,
        )

        FlowRow(
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            OutfitOccasionOption.entries.forEach { option ->
                FilterChip(
                    selected = state.selectedOccasion == option,
                    onClick = { onSelectOccasion(option) },
                    label = { Text(stringResource(option.labelRes)) },
                    modifier = Modifier.minTouchTarget(),
                )
            }
        }

        when {
            state.isLoading -> {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(
                        text = stringResource(R.string.outfit_loading_message),
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    StyloLoadingSkeleton(rowCount = 2)
                }
            }
            state.errorMessage != null -> {
                StyloErrorCard(
                    message = state.errorMessage,
                    requestId = state.errorRequestId,
                    onRetry = { onLoadForProduct(productHash) },
                )
            }
            state.response != null -> {
                LazyRow(
                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                    contentPadding = PaddingValues(end = 4.dp),
                ) {
                    items(
                        items = state.response.items,
                        key = { "${state.response.occasion}_${it.slot}" },
                    ) { card ->
                        OutfitSuggestionItemCard(
                            card = card,
                            onOpenLink = { link -> MarketplaceLinkLauncher.open(context, link) },
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun OutfitSuggestionItemCard(
    card: OutfitSuggestionCardDto,
    onOpenLink: (OutfitMarketplaceLinkDto) -> Unit,
) {
    val extended = StyloThemeTokens.extendedColors
    val primaryColor = parseHexColor(card.primaryHex)
    val primaryLink = card.marketplaceLinks.firstOrNull()
    val swatchCd = stringResource(
        R.string.cd_outfit_color_swatch,
        card.categoryLabelTr,
        card.harmonyLabelTr,
    )
    val cardSummaryCd = stringResource(
        R.string.cd_outfit_card_summary,
        card.categoryLabelTr,
        card.harmonyLabelTr,
        card.searchQueryTr,
        card.priceDisplay,
    )

    Card(
        modifier = Modifier
            .width(276.dp)
            .semantics { contentDescription = cardSummaryCd },
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        border = BorderStroke(1.dp, extended.cardBorder),
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    text = card.categoryLabelTr,
                    style = MaterialTheme.typography.titleSmall,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.weight(1f),
                )
                if (card.isAffiliate) {
                    Surface(
                        shape = RoundedCornerShape(8.dp),
                        color = MaterialTheme.colorScheme.secondaryContainer,
                    ) {
                        Text(
                            text = stringResource(R.string.outfit_affiliate_badge),
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onSecondaryContainer,
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
                        )
                    }
                }
            }

            Row(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Box(
                    modifier = Modifier
                        .size(14.dp)
                        .clip(CircleShape)
                        .background(primaryColor)
                        .border(1.dp, MaterialTheme.colorScheme.outline, CircleShape)
                        .semantics { contentDescription = swatchCd },
                )
                Text(
                    text = card.harmonyLabelTr,
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.primary,
                    fontWeight = FontWeight.Medium,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
            }

            Text(
                text = card.searchQueryTr,
                style = MaterialTheme.typography.bodyMedium,
                fontWeight = FontWeight.Medium,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )

            Text(
                text = card.rationaleTr,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                maxLines = 3,
                overflow = TextOverflow.Ellipsis,
            )

            Text(
                text = card.priceDisplay,
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.secondary,
                fontWeight = FontWeight.Medium,
            )

            if (card.isAffiliate && !card.affiliateDisclosureTr.isNullOrBlank()) {
                Text(
                    text = card.affiliateDisclosureTr,
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
            }

            if (primaryLink != null) {
                OutlinedButton(
                    onClick = { onOpenLink(primaryLink) },
                    colors = ButtonDefaults.outlinedButtonColors(
                        contentColor = MaterialTheme.colorScheme.primary,
                    ),
                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary),
                    modifier = Modifier
                        .fillMaxWidth()
                        .minTouchTarget(),
                ) {
                    Text(stringResource(R.string.outfit_btn_view_in_store, primaryLink.storeName))
                }
            }
        }
    }
}

private fun parseHexColor(hex: String): Color = runCatching {
    Color(android.graphics.Color.parseColor(hex))
}.getOrDefault(Color(0xFF9A8978))
