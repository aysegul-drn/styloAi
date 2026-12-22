package com.styloai.app.core.network

import com.squareup.moshi.Moshi
import java.io.IOException
import javax.inject.Inject
import javax.inject.Singleton
import kotlin.coroutines.cancellation.CancellationException
import retrofit2.HttpException

@Singleton
class RetrofitErrorMapper @Inject constructor(
    private val moshi: Moshi,
) {
    private val envelopeAdapter by lazy {
        moshi.adapter(ErrorEnvelopeDto::class.java)
    }

    fun map(throwable: Throwable): ApiError {
        if (throwable is CancellationException) throw throwable

        return when (throwable) {
            is HttpException -> mapHttpException(throwable)
            is IOException -> ApiError(
                code = "NETWORK_ERROR",
                message = "İnternet bağlantısı kurulamadı. Lütfen bağlantınızı kontrol edin.",
            )
            else -> ApiError(
                code = "UNKNOWN_ERROR",
                message = "Beklenmeyen bir hata oluştu.",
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
        400 -> "BAD_REQUEST" to "Geçersiz istek gönderildi."
        401 -> "UNAUTHORIZED" to "Oturum doğrulaması başarısız veya süresi dolmuş."
        403 -> "FORBIDDEN" to "Bu işlem için yetkiniz bulunmuyor."
        404 -> "NOT_FOUND" to "İstenen kaynak bulunamadı."
        422 -> "VALIDATION_ERROR" to "Geçersiz istek verisi gönderildi."
        429 -> "RATE_LIMITED" to "Çok fazla istek gönderildi, lütfen biraz sonra tekrar deneyin."
        in 500..599 -> "INTERNAL_ERROR" to "Sunucuda beklenmeyen bir hata oluştu."
        else -> "HTTP_ERROR" to "İstek işlenirken bir hata oluştu."
    }

    companion object {
        const val REQUEST_ID_HEADER = "X-Request-ID"
    }
}
