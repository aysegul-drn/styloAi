package com.styloai.app.feature.product.data

import com.squareup.moshi.Json

data class FabricComponentDto(
    @Json(name = "name") val name: String,
    @Json(name = "pct") val pct: Double? = null,
)

data class SizeChartEntryDto(
    @Json(name = "chest") val chest: Double? = null,
    @Json(name = "waist") val waist: Double? = null,
    @Json(name = "hip") val hip: Double? = null,
    @Json(name = "length") val length: Double? = null,
)

data class ProductParseLinkRequestDto(
    @Json(name = "url") val url: String,
)

data class ProductUpdateRequestDto(
    @Json(name = "title") val title: String? = null,
    @Json(name = "brand") val brand: String? = null,
    @Json(name = "category") val category: String? = null,
    @Json(name = "fabric") val fabric: List<FabricComponentDto>? = null,
    @Json(name = "fit") val fit: String? = null,
    @Json(name = "neckline") val neckline: String? = null,
    @Json(name = "length") val length: String? = null,
    @Json(name = "rise") val rise: String? = null,
    @Json(name = "stretch") val stretch: String? = null,
    @Json(name = "season_tags") val seasonTags: List<String>? = null,
)

data class ProductSummaryDto(
    @Json(name = "id") val id: String,
    @Json(name = "product_hash") val productHash: String,
    @Json(name = "title") val title: String,
    @Json(name = "brand") val brand: String? = null,
    @Json(name = "category") val category: String,
    @Json(name = "image_url") val imageUrl: String? = null,
    @Json(name = "price") val price: Double? = null,
    @Json(name = "currency") val currency: String? = null,
    @Json(name = "fabric") val fabric: List<FabricComponentDto> = emptyList(),
    @Json(name = "fit") val fit: String? = null,
    @Json(name = "neckline") val neckline: String? = null,
    @Json(name = "length") val length: String? = null,
    @Json(name = "rise") val rise: String? = null,
    @Json(name = "stretch") val stretch: String? = null,
    @Json(name = "size_chart") val sizeChart: Map<String, SizeChartEntryDto> = emptyMap(),
    @Json(name = "season_tags") val seasonTags: List<String> = emptyList(),
    @Json(name = "source") val source: String,
    @Json(name = "confidence") val confidence: Double,
    @Json(name = "needs_user_confirmation") val needsUserConfirmation: Boolean,
    @Json(name = "missing_fields") val missingFields: List<String> = emptyList(),
    @Json(name = "cache_hit") val cacheHit: Boolean = false,
    @Json(name = "updated_at") val updatedAt: String,
)
