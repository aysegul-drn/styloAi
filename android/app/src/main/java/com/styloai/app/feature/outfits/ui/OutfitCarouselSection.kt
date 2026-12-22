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
import androidx.compose.material3.CircularProgressIndicator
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.styloai.app.feature.outfits.data.OutfitMarketplaceLinkDto
import com.styloai.app.feature.outfits.data.OutfitSuggestionCardDto
import com.styloai.app.ui.theme.EarthBrown
import com.styloai.app.ui.theme.EarthBrownContainer
import com.styloai.app.ui.theme.ForestGreen
import com.styloai.app.ui.theme.OnEarthBrownContainer
import com.styloai.app.ui.theme.PureWhiteSurface
import com.styloai.app.ui.theme.SoftSurfaceVariant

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
            text = "Kombin Önerileri",
            style = MaterialTheme.typography.titleMedium,
            fontWeight = FontWeight.SemiBold,
        )

        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutfitOccasionOption.entries.forEach { option ->
                FilterChip(
                    selected = state.selectedOccasion == option,
                    onClick = { onSelectOccasion(option) },
                    label = { Text(option.labelTr) },
                )
            }
        }

        when {
            state.isLoading -> {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(vertical = 12.dp),
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    CircularProgressIndicator(modifier = Modifier.size(20.dp), strokeWidth = 2.dp)
                    Text(
                        text = "Renk uyumlu kombin parçaları hazırlanıyor...",
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
            }
            state.errorMessage != null -> {
                Surface(
                    shape = RoundedCornerShape(12.dp),
                    color = EarthBrownContainer,
                ) {
                    Text(
                        text = state.errorMessage,
                        style = MaterialTheme.typography.bodySmall,
                        color = OnEarthBrownContainer,
                        modifier = Modifier.padding(12.dp),
                    )
                }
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
    val primaryColor = parseHexColor(card.primaryHex)
    val primaryLink = card.marketplaceLinks.firstOrNull()

    Card(
        modifier = Modifier.width(272.dp),
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = PureWhiteSurface),
        border = BorderStroke(1.dp, SoftSurfaceVariant),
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
                )
                if (card.isAffiliate) {
                    Surface(
                        shape = RoundedCornerShape(8.dp),
                        color = EarthBrownContainer,
                    ) {
                        Text(
                            text = "İş birliği",
                            style = MaterialTheme.typography.labelSmall,
                            color = OnEarthBrownContainer,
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
                        .border(1.dp, Color.Black.copy(alpha = 0.15f), CircleShape),
                )
                Text(
                    text = card.harmonyLabelTr,
                    style = MaterialTheme.typography.labelMedium,
                    color = ForestGreen,
                    fontWeight = FontWeight.Medium,
                    maxLines = 1,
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
                color = EarthBrown,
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
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = ForestGreen),
                    border = BorderStroke(1.dp, ForestGreen),
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text("Mağazada İncele ↗ (${primaryLink.storeName})")
                }
            }
        }
    }
}

private fun parseHexColor(hex: String): Color = runCatching {
    Color(android.graphics.Color.parseColor(hex))
}.getOrDefault(Color(0xFF9A8978))
