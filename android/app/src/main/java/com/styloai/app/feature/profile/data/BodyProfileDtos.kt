package com.styloai.app.feature.profile.data

import com.squareup.moshi.Json

data class BodyProfileUpsertRequestDto(
    @Json(name = "height_cm") val heightCm: Double,
    @Json(name = "weight_kg") val weightKg: Double,
    @Json(name = "chest_cm") val chestCm: Double,
    @Json(name = "waist_cm") val waistCm: Double,
    @Json(name = "hip_cm") val hipCm: Double,
    @Json(name = "shoulder_cm") val shoulderCm: Double? = null,
    @Json(name = "inseam_cm") val inseamCm: Double? = null,
    @Json(name = "units") val units: String = "cm",
)

data class BodyProfileResponseDto(
    @Json(name = "user_id") val userId: String,
    @Json(name = "height_cm") val heightCm: Double,
    @Json(name = "weight_kg") val weightKg: Double,
    @Json(name = "chest_cm") val chestCm: Double,
    @Json(name = "waist_cm") val waistCm: Double,
    @Json(name = "hip_cm") val hipCm: Double,
    @Json(name = "shoulder_cm") val shoulderCm: Double? = null,
    @Json(name = "inseam_cm") val inseamCm: Double? = null,
    @Json(name = "body_shape_type") val bodyShapeType: String,
    @Json(name = "body_shape_label_tr") val bodyShapeLabelTr: String,
    @Json(name = "units") val units: String,
    @Json(name = "updated_at") val updatedAt: String,
)

data class BodyPhotoStatusResponseDto(
    @Json(name = "has_photo") val hasPhoto: Boolean,
    @Json(name = "status") val status: String,
    @Json(name = "object_key") val objectKey: String? = null,
    @Json(name = "presigned_url") val presignedUrl: String? = null,
    @Json(name = "expires_in_seconds") val expiresInSeconds: Int? = null,
    @Json(name = "width") val width: Int? = null,
    @Json(name = "height") val height: Int? = null,
    @Json(name = "updated_at") val updatedAt: String? = null,
)
