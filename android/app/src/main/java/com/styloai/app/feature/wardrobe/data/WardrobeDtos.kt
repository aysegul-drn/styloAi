package com.styloai.app.feature.wardrobe.data

import com.squareup.moshi.Json
import com.styloai.app.feature.fit.data.FitWarningItemDto
import com.styloai.app.feature.fit.data.RegionFitDetailDto
import com.styloai.app.feature.outfits.data.OutfitSuggestionCardDto
import com.styloai.app.feature.product.data.FabricComponentDto

data class WardrobeProductSnapshotDto(
    @Json(name = "product_id") val productId: String? = null,
    @Json(name = "title") val title: String,
    @Json(name = "brand") val brand: String? = null,
    @Json(name = "category") val category: String,
    @Json(name = "image_url") val imageUrl: String? = null,
    @Json(name = "price") val price: Double? = null,
    @Json(name = "currency") val currency: String? = null,
    @Json(name = "fabric") val fabric: List<FabricComponentDto> = emptyList(),
    @Json(name = "fit") val fit: String? = null,
    @Json(name = "stretch") val stretch: String? = null,
    @Json(name = "season_tags") val seasonTags: List<String> = emptyList(),
)

data class WardrobeFitSummaryDto(
    @Json(name = "report_id") val reportId: String,
    @Json(name = "recommended_size") val recommendedSize: String,
    @Json(name = "alternative_size") val alternativeSize: String? = null,
    @Json(name = "is_estimated_chart") val isEstimatedChart: Boolean = false,
    @Json(name = "score") val score: Int,
    @Json(name = "region_fit") val regionFit: Map<String, RegionFitDetailDto> = emptyMap(),
    @Json(name = "warnings") val warnings: List<FitWarningItemDto> = emptyList(),
    @Json(name = "size_advice") val sizeAdvice: String = "",
)

data class WardrobeUpsertRequestDto(
    @Json(name = "product_id") val productId: String? = null,
    @Json(name = "product_hash") val productHash: String? = null,
    @Json(name = "product_snapshot") val productSnapshot: WardrobeProductSnapshotDto? = null,
    @Json(name = "fit_report_id") val fitReportId: String? = null,
    @Json(name = "latest_tryon_job_id") val latestTryOnJobId: String? = null,
    @Json(name = "personal_note") val personalNote: String? = null,
    @Json(name = "season_tag") val seasonTag: String? = null,
    @Json(name = "is_favorite") val isFavorite: Boolean? = null,
)

data class WardrobeUpdateRequestDto(
    @Json(name = "is_favorite") val isFavorite: Boolean? = null,
    @Json(name = "personal_note") val personalNote: String? = null,
    @Json(name = "season_tag") val seasonTag: String? = null,
    @Json(name = "fit_report_id") val fitReportId: String? = null,
    @Json(name = "latest_tryon_job_id") val latestTryOnJobId: String? = null,
)

data class WardrobeItemResponseDto(
    @Json(name = "id") val id: String,
    @Json(name = "product_id") val productId: String? = null,
    @Json(name = "product_hash") val productHash: String,
    @Json(name = "category_group") val categoryGroup: String,
    @Json(name = "product_snapshot") val productSnapshot: WardrobeProductSnapshotDto,
    @Json(name = "fit_report_id") val fitReportId: String? = null,
    @Json(name = "fit_summary") val fitSummary: WardrobeFitSummaryDto? = null,
    @Json(name = "latest_tryon_job_id") val latestTryOnJobId: String? = null,
    @Json(name = "tryon_preview_url") val tryOnPreviewUrl: String? = null,
    @Json(name = "tryon_expires_in_seconds") val tryOnExpiresInSeconds: Int? = null,
    @Json(name = "personal_note") val personalNote: String = "",
    @Json(name = "season_tag") val seasonTag: String = "mevsimlik",
    @Json(name = "is_favorite") val isFavorite: Boolean = false,
    @Json(name = "upserted") val upserted: Boolean = false,
    @Json(name = "created_at") val createdAt: String,
    @Json(name = "updated_at") val updatedAt: String,
)

data class WardrobeListResponseDto(
    @Json(name = "items") val items: List<WardrobeItemResponseDto>,
    @Json(name = "next_cursor") val nextCursor: String? = null,
    @Json(name = "has_more") val hasMore: Boolean = false,
)

data class SavedOutfitCreateRequestDto(
    @Json(name = "title") val title: String,
    @Json(name = "anchor_wardrobe_item_id") val anchorWardrobeItemId: String,
    @Json(name = "suggestions") val suggestions: List<OutfitSuggestionCardDto>,
    @Json(name = "occasion") val occasion: String = "casual",
    @Json(name = "is_favorite") val isFavorite: Boolean = false,
)

data class SavedOutfitResponseDto(
    @Json(name = "id") val id: String,
    @Json(name = "title") val title: String,
    @Json(name = "anchor_wardrobe_item_id") val anchorWardrobeItemId: String,
    @Json(name = "anchor_title") val anchorTitle: String? = null,
    @Json(name = "anchor_category_group") val anchorCategoryGroup: String? = null,
    @Json(name = "suggestions") val suggestions: List<OutfitSuggestionCardDto>,
    @Json(name = "occasion") val occasion: String,
    @Json(name = "is_favorite") val isFavorite: Boolean,
    @Json(name = "created_at") val createdAt: String,
)

data class SavedOutfitListResponseDto(
    @Json(name = "items") val items: List<SavedOutfitResponseDto>,
)

data class WardrobeCompareSideDto(
    @Json(name = "wardrobe_item_id") val wardrobeItemId: String,
    @Json(name = "product_hash") val productHash: String,
    @Json(name = "category_group") val categoryGroup: String,
    @Json(name = "product_snapshot") val productSnapshot: WardrobeProductSnapshotDto,
    @Json(name = "personal_note") val personalNote: String = "",
    @Json(name = "season_tag") val seasonTag: String = "mevsimlik",
    @Json(name = "is_favorite") val isFavorite: Boolean = false,
    @Json(name = "fit_score") val fitScore: Int? = null,
    @Json(name = "recommended_size") val recommendedSize: String? = null,
    @Json(name = "alternative_size") val alternativeSize: String? = null,
    @Json(name = "is_estimated_chart") val isEstimatedChart: Boolean = false,
    @Json(name = "region_fit") val regionFit: Map<String, RegionFitDetailDto> = emptyMap(),
    @Json(name = "fabric_summary_tr") val fabricSummaryTr: String,
    @Json(name = "warnings") val warnings: List<FitWarningItemDto> = emptyList(),
    @Json(name = "tryon_job_id") val tryOnJobId: String? = null,
    @Json(name = "tryon_presigned_url") val tryOnPresignedUrl: String? = null,
    @Json(name = "tryon_expires_in_seconds") val tryOnExpiresInSeconds: Int? = null,
)

data class RegionalCompareDiffDto(
    @Json(name = "region") val region: String,
    @Json(name = "region_label_tr") val regionLabelTr: String,
    @Json(name = "left_delta_cm") val leftDeltaCm: Double? = null,
    @Json(name = "left_label") val leftLabel: String? = null,
    @Json(name = "right_delta_cm") val rightDeltaCm: Double? = null,
    @Json(name = "right_label") val rightLabel: String? = null,
    @Json(name = "difference_cm") val differenceCm: Double? = null,
)

data class WardrobeCompareResponseDto(
    @Json(name = "left") val left: WardrobeCompareSideDto,
    @Json(name = "right") val right: WardrobeCompareSideDto,
    @Json(name = "score_delta") val scoreDelta: Int? = null,
    @Json(name = "regional_deltas") val regionalDeltas: List<RegionalCompareDiffDto> = emptyList(),
    @Json(name = "summary_tr") val summaryTr: String,
)
