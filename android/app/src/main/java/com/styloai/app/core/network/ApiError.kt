package com.styloai.app.core.network

data class ApiError(
    val code: String,
    val message: String,
    val requestId: String? = null,
    val httpStatus: Int? = null,
    val missingFields: List<String> = emptyList(),
)

sealed interface ApiResult<out T> {
    data class Success<T>(val data: T) : ApiResult<T>
    data class Failure(val error: ApiError) : ApiResult<Nothing>
}
