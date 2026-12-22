package com.styloai.app.feature.outfits.data

import com.squareup.moshi.Json
import com.squareup.moshi.JsonClass

@JsonClass(generateAdapter = true)
data class OutfitRecommendRequestDto(
    @Json(name = "product_hash") val productHash: String,
    @Json(name = "dominant_color") val dominantColor: String? = null,
    @Json(name = "occasion") val occasion: String = "casual",
    @Json(name = "season") val season: String? = null,
)

@JsonClass(generateAdapter = true)
data class OutfitMarketplaceLinkDto(
    @Json(name = "store_id") val storeId: String,
    @Json(name = "store_name") val storeName: String,
    @Json(name = "app_deep_link") val appDeepLink: String,
    @Json(name = "web_fallback_url") val webFallbackUrl: String,
    @Json(name = "is_affiliate") val isAffiliate: Boolean,
    @Json(name = "affiliate_disclosure_tr") val affiliateDisclosureTr: String? = null,
    @Json(name = "price_display") val priceDisplay: String,
)

@JsonClass(generateAdapter = true)
data class OutfitSuggestionCardDto(
    @Json(name = "slot") val slot: String,
    @Json(name = "category_label_tr") val categoryLabelTr: String,
    @Json(name = "harmony_type") val harmonyType: String,
    @Json(name = "harmony_label_tr") val harmonyLabelTr: String,
    @Json(name = "target_colors") val targetColors: List<String>,
    @Json(name = "primary_hex") val primaryHex: String,
    @Json(name = "search_query_tr") val searchQueryTr: String,
    @Json(name = "rationale_tr") val rationaleTr: String,
    @Json(name = "price_display") val priceDisplay: String,
    @Json(name = "is_affiliate") val isAffiliate: Boolean,
    @Json(name = "affiliate_disclosure_tr") val affiliateDisclosureTr: String? = null,
    @Json(name = "marketplace_links") val marketplaceLinks: List<OutfitMarketplaceLinkDto>,
)

@JsonClass(generateAdapter = true)
data class OutfitRecommendResponseDto(
    @Json(name = "product_hash") val productHash: String,
    @Json(name = "anchor_category") val anchorCategory: String,
    @Json(name = "dominant_color") val dominantColor: String,
    @Json(name = "anchor_hex") val anchorHex: String,
    @Json(name = "occasion") val occasion: String,
    @Json(name = "season") val season: String,
    @Json(name = "query_source") val querySource: String,
    @Json(name = "cache_hit") val cacheHit: Boolean = false,
    @Json(name = "items") val items: List<OutfitSuggestionCardDto>,
)
