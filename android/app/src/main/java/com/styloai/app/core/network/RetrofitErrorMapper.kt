package com.styloai.app.core.network

import com.squareup.moshi.Moshi
import com.styloai.app.R
import com.styloai.app.core.localization.JvmStringsXmlResolver
import com.styloai.app.core.localization.StringResolver
import java.io.IOException
import javax.inject.Inject
import javax.inject.Singleton
import kotlin.coroutines.cancellation.CancellationException
import retrofit2.HttpException

@Singleton
class RetrofitErrorMapper @Inject constructor(
    private val moshi: Moshi,
    private val strings: StringResolver,
) {
    constructor(moshi: Moshi) : this(moshi, JvmStringsXmlResolver)

    private val envelopeAdapter by lazy {
        moshi.adapter(ErrorEnvelopeDto::class.java)
    }

    fun map(throwable: Throwable): ApiError {
        if (throwable is CancellationException) throw throwable

        return when (throwable) {
            is HttpException -> mapHttpException(throwable)
            is IOException -> ApiError(
                code = "NETWORK_ERROR",
                message = strings.get(R.string.err_network_offline),
            )
            else -> ApiError(
                code = "UNKNOWN_ERROR",
                message = strings.get(R.string.err_unknown),
            )
        }
    }

    private fun mapHttpException(exception: HttpException): ApiError {
        val statusCode = exception.code()
        val response = exception.response()
        val headerRequestId = response?.headers()?.get(REQUEST_ID_HEADER)
        val rawBody = runCatching { response?.errorBody()?.string() }.getOrNull()

        if (!rawBody.isNullOrBlank()) {
            val parsed = runCatching { envelopeAdapter.fromJson(rawBody) }.getOrNull()
            if (parsed != null) {
                return ApiError(
                    code = parsed.error.code,
                    message = parsed.error.message,
                    requestId = parsed.error.requestId?.takeIf { it.isNotBlank() } ?: headerRequestId,
                    httpStatus = statusCode,
                    missingFields = parsed.error.missingFields.orEmpty(),
                )
            }
        }

        val (fallbackCode, fallbackMessage) = defaultHttpFallback(statusCode)
        return ApiError(
            code = fallbackCode,
            message = fallbackMessage,
            requestId = headerRequestId,
            httpStatus = statusCode,
        )
    }

    private fun defaultHttpFallback(statusCode: Int): Pair<String, String> = when (statusCode) {
        400 -> "BAD_REQUEST" to strings.get(R.string.err_http_400)
        401 -> "UNAUTHORIZED" to strings.get(R.string.err_http_401)
        403 -> "FORBIDDEN" to strings.get(R.string.err_http_403)
        404 -> "NOT_FOUND" to strings.get(R.string.err_http_404)
        422 -> "VALIDATION_ERROR" to strings.get(R.string.err_http_422)
        429 -> "RATE_LIMITED" to strings.get(R.string.err_http_429)
        in 500..599 -> "INTERNAL_ERROR" to strings.get(R.string.err_http_5xx)
        else -> "HTTP_ERROR" to strings.get(R.string.err_http_generic)
    }

    companion object {
        const val REQUEST_ID_HEADER = "X-Request-ID"
    }
}
