package com.styloai.app.feature.fit.data

import com.squareup.moshi.Json

data class FitReportRequestDto(
    @Json(name = "product_id") val productId: String,
    @Json(name = "preferred_size_scheme") val preferredSizeScheme: String = "auto",
)

data class RegionFitDetailDto(
    @Json(name = "delta_cm") val deltaCm: Double,
    @Json(name = "label") val label: String,
)

data class FitWarningItemDto(
    @Json(name = "code") val code: String,
    @Json(name = "severity") val severity: String,
    @Json(name = "message_tr") val messageTr: String,
)

data class FitExplanationDto(
    @Json(name = "why_it_fits") val whyItFits: List<String> = emptyList(),
    @Json(name = "watch_outs") val watchOuts: List<String> = emptyList(),
    @Json(name = "size_advice") val sizeAdvice: String = "",
)

data class FitReportResponseDto(
    @Json(name = "report_id") val reportId: String,
    @Json(name = "product_id") val productId: String,
    @Json(name = "product_hash") val productHash: String,
    @Json(name = "profile_version") val profileVersion: String,
    @Json(name = "recommended_size") val recommendedSize: String,
    @Json(name = "alternative_size") val alternativeSize: String? = null,
    @Json(name = "alternative_reason_code") val alternativeReasonCode: String? = null,
    @Json(name = "is_estimated_chart") val isEstimatedChart: Boolean = false,
    @Json(name = "size_scheme") val sizeScheme: String = "alpha",
    @Json(name = "score") val score: Int,
    @Json(name = "region_fit") val regionFit: Map<String, RegionFitDetailDto> = emptyMap(),
    @Json(name = "size_regions") val sizeRegions: Map<String, Map<String, RegionFitDetailDto>> = emptyMap(),
    @Json(name = "size_scores") val sizeScores: Map<String, Int> = emptyMap(),
    @Json(name = "warnings") val warnings: List<FitWarningItemDto> = emptyList(),
    @Json(name = "explanation") val explanation: FitExplanationDto,
    @Json(name = "explanation_source") val explanationSource: String,
    @Json(name = "prompt_version") val promptVersion: String,
    @Json(name = "cache_hit") val cacheHit: Boolean = false,
    @Json(name = "created_at") val createdAt: String,
)

data class FitFeedbackRequestDto(
    @Json(name = "fit_feedback") val fitFeedback: String,
    @Json(name = "region_note") val regionNote: String? = null,
)

data class FitFeedbackResponseDto(
    @Json(name = "id") val id: String,
    @Json(name = "report_id") val reportId: String,
    @Json(name = "fit_feedback") val fitFeedback: String,
    @Json(name = "region_note") val regionNote: String? = null,
    @Json(name = "created_at") val createdAt: String,
)
