package com.styloai.app.core.network

import com.squareup.moshi.Moshi
import com.squareup.moshi.kotlin.reflect.KotlinJsonAdapterFactory
import java.io.IOException
import kotlinx.coroutines.test.runTest
import okhttp3.Headers
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import retrofit2.HttpException
import retrofit2.Response

class ExecuteApiCallUseCaseTest {

    private val moshi = Moshi.Builder()
        .addLast(KotlinJsonAdapterFactory())
        .build()
    private val mapper = RetrofitErrorMapper(moshi)
    private val executeApiCall = ExecuteApiCallUseCase(mapper)

    @Test
    fun `maps standard backend error envelope with code message and request_id`() = runTest {
        val json = """
            {
              "error": {
                "code": "VALIDATION_ERROR",
                "message": "Geçersiz ölçü değeri girildi.",
                "request_id": "req_01J8Z9X4K2M3N4P5Q6"
              }
            }
        """.trimIndent()
        val errorResponse = Response.error<String>(
            422,
            json.toResponseBody("application/json".toMediaType()),
        )

        val result = executeApiCall<String> {
            throw HttpException(errorResponse)
        }

        assertTrue(result is ApiResult.Failure)
        val error = (result as ApiResult.Failure).error
        assertEquals("VALIDATION_ERROR", error.code)
        assertEquals("Geçersiz ölçü değeri girildi.", error.message)
        assertEquals("req_01J8Z9X4K2M3N4P5Q6", error.requestId)
        assertEquals(422, error.httpStatus)
    }

    @Test
    fun `falls back to status mapping and X-Request-ID header when body is non-json`() = runTest {
        val rawError = "<html>502 Bad Gateway</html>"
            .toResponseBody("text/html".toMediaType())
        val rawOkHttpResponse = okhttp3.Response.Builder()
            .code(502)
            .message("Bad Gateway")
            .protocol(okhttp3.Protocol.HTTP_1_1)
            .headers(Headers.headersOf("X-Request-ID", "req_proxy_502"))
            .request(okhttp3.Request.Builder().url("http://localhost:8000/health").build())
            .build()
        val retrofitResponse = Response.error<String>(rawError, rawOkHttpResponse)

        val result = executeApiCall<String> {
            throw HttpException(retrofitResponse)
        }

        assertTrue(result is ApiResult.Failure)
        val error = (result as ApiResult.Failure).error
        assertEquals("INTERNAL_ERROR", error.code)
        assertEquals("req_proxy_502", error.requestId)
        assertEquals(502, error.httpStatus)
    }

    @Test
    fun `maps IOException to localized Turkish network error`() = runTest {
        val result = executeApiCall<String> {
            throw IOException("Connection refused")
        }

        assertTrue(result is ApiResult.Failure)
        val error = (result as ApiResult.Failure).error
        assertEquals("NETWORK_ERROR", error.code)
        assertEquals(
            "İnternet bağlantısı kurulamadı. Lütfen bağlantınızı kontrol edin.",
            error.message,
        )
    }
}
