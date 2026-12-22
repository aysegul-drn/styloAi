package com.styloai.app.feature.tryon.data

import com.squareup.moshi.Json

data class TryOnCreateRequestDto(
    @Json(name = "product_id") val productId: String,
    @Json(name = "body_photo_id") val bodyPhotoId: String? = null,
    @Json(name = "garment_object_key") val garmentObjectKey: String? = null,
)

data class TryOnJobResponseDto(
    @Json(name = "job_id") val jobId: String,
    @Json(name = "product_id") val productId: String? = null,
    @Json(name = "body_photo_id") val bodyPhotoId: String,
    @Json(name = "product_hash") val productHash: String,
    @Json(name = "garment_category") val garmentCategory: String,
    @Json(name = "status") val status: String,
    @Json(name = "stage") val stage: String,
    @Json(name = "provider_name") val providerName: String,
    @Json(name = "cached") val cached: Boolean = false,
    @Json(name = "disclaimer_tr") val disclaimerTr: String = "",
    @Json(name = "result_object_key") val resultObjectKey: String? = null,
    @Json(name = "result_presigned_url") val resultPresignedUrl: String? = null,
    @Json(name = "expires_in_seconds") val expiresInSeconds: Int? = null,
    @Json(name = "error_code") val errorCode: String? = null,
    @Json(name = "cost_units") val costUnits: Int = 0,
    @Json(name = "duration_ms") val durationMs: Int? = null,
    @Json(name = "created_at") val createdAt: String,
    @Json(name = "updated_at") val updatedAt: String,
    @Json(name = "completed_at") val completedAt: String? = null,
)

data class TryOnReportRequestDto(
    @Json(name = "reason") val reason: String,
    @Json(name = "description") val description: String? = null,
)

data class TryOnReportResponseDto(
    @Json(name = "report_id") val reportId: String,
    @Json(name = "job_id") val jobId: String,
    @Json(name = "reason") val reason: String,
    @Json(name = "product_flagged_for_review") val productFlaggedForReview: Boolean,
    @Json(name = "created_at") val createdAt: String,
)

data class TryOnProgressEventDto(
    @Json(name = "event_type") val eventType: String,
    @Json(name = "job_id") val jobId: String,
    @Json(name = "status") val status: String,
    @Json(name = "stage") val stage: String,
    @Json(name = "result_presigned_url") val resultPresignedUrl: String? = null,
    @Json(name = "expires_in_seconds") val expiresInSeconds: Int? = null,
    @Json(name = "error_code") val errorCode: String? = null,
    @Json(name = "timestamp") val timestamp: String = "",
)

object TryOnStates {
    const val QUEUED = "queued"
    const val PREPROCESSING = "preprocessing"
    const val PARSING_GARMENT = "parsing_garment"
    const val FITTING = "fitting"
    const val POSTPROCESSING = "postprocessing"
    const val DONE = "done"
    const val FAILED = "failed"
    const val CANCELLED = "cancelled"

    val TERMINAL: Set<String> = setOf(DONE, FAILED, CANCELLED)
    val ACTIVE_STEPS: List<String> = listOf(
        QUEUED,
        PREPROCESSING,
        PARSING_GARMENT,
        FITTING,
        POSTPROCESSING,
        DONE,
    )

    fun isTerminal(state: String): Boolean = state in TERMINAL

    fun labelTr(state: String): String = when (state) {
        QUEUED -> "Sıraya alındı"
        PREPROCESSING -> "Fotoğraf hazırlanıyor"
        PARSING_GARMENT -> "Kıyafet analiz ediliyor"
        FITTING -> "Kıyafet üzerinize giydiriliyor"
        POSTPROCESSING -> "Son rötuşlar ve filigran ekleniyor"
        DONE -> "Hazır"
        FAILED -> "İşlem tamamlanamadı"
        CANCELLED -> "İptal edildi"
        else -> "İşleniyor"
    }

    fun stepIndex(state: String): Int = ACTIVE_STEPS.indexOf(state).coerceAtLeast(0)
}

enum class TryOnReportReason(val apiValue: String, val labelTr: String) {
    INAPPROPRIATE("inappropriate", "Uygunsuz içerik"),
    DISTORTED("distorted", "Bozuk veya gerçek dışı görüntü"),
    WRONG_GARMENT("wrong_garment", "Yanlış kıyafet uygulandı"),
    OTHER("other", "Diğer sorun"),
}
