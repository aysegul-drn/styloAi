package com.styloai.app.core.network

import com.squareup.moshi.Json
import com.squareup.moshi.JsonClass

@JsonClass(generateAdapter = true)
data class ErrorEnvelopeDto(
    @Json(name = "error")
    val error: ErrorDetailDto,
)

@JsonClass(generateAdapter = true)
data class ErrorDetailDto(
    @Json(name = "code")
    val code: String,
    @Json(name = "message")
    val message: String,
    @Json(name = "request_id")
    val requestId: String? = null,
    @Json(name = "missing_fields")
    val missingFields: List<String>? = null,
)
