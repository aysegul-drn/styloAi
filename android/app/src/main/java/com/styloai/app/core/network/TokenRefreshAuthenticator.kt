package com.styloai.app.core.network

import com.styloai.app.core.security.TokenStorage
import javax.inject.Inject
import okhttp3.Authenticator
import okhttp3.Interceptor
import okhttp3.Request
import okhttp3.Response
import okhttp3.Route

class AuthHeaderInterceptor @Inject constructor(
    private val tokenStorage: TokenStorage,
) : Interceptor {

    override fun intercept(chain: Interceptor.Chain): Response {
        val original = chain.request()
        val path = original.url.encodedPath
        if (isPublicAuthEndpoint(path) || original.header(HEADER_AUTHORIZATION) != null) {
            return chain.proceed(original)
        }
        val accessToken = tokenStorage.getAccessToken()
        if (accessToken.isNullOrBlank()) {
            return chain.proceed(original)
        }
        val authenticated = original.newBuilder()
            .header(HEADER_AUTHORIZATION, "Bearer $accessToken")
            .build()
        return chain.proceed(authenticated)
    }

    private fun isPublicAuthEndpoint(path: String): Boolean =
        PUBLIC_AUTH_PREFIXES.any { path.startsWith(it) }

    private companion object {
        const val HEADER_AUTHORIZATION = "Authorization"
        val PUBLIC_AUTH_PREFIXES = listOf(
            "/api/v1/auth/register",
            "/api/v1/auth/login",
            "/api/v1/auth/refresh",
            "/api/v1/auth/logout",
            "/api/v1/auth/otp/",
            "/api/v1/auth/password/",
        )
    }
}

data class RefreshedTokenPair(
    val accessToken: String,
    val refreshToken: String,
)

fun interface TokenRefreshPerformer {
    fun refresh(refreshToken: String, deviceId: String): RefreshedTokenPair?
}

/**
 * Single-flight OkHttp [Authenticator]: concurrent 401 responses queue on [refreshLock]
 * so only one network refresh request is executed per expired access token.
 */
class TokenRefreshAuthenticator(
    private val tokenStorage: TokenStorage,
    private val refreshPerformer: TokenRefreshPerformer,
) : Authenticator {

    private val refreshLock = Any()

    override fun authenticate(route: Route?, response: Response): Request? {
        val path = response.request.url.encodedPath
        if (path.startsWith("/api/v1/auth/") || responseCount(response) >= 2) {
            return null
        }

        val failedBearer = response.request.header("Authorization")
            ?.removePrefix("Bearer ")
            ?.trim()

        synchronized(refreshLock) {
            val latestAccess = tokenStorage.getAccessToken()
            if (!latestAccess.isNullOrBlank() && latestAccess != failedBearer) {
                return response.request.newBuilder()
                    .header("Authorization", "Bearer $latestAccess")
                    .build()
            }

            val refreshToken = tokenStorage.getRefreshToken()
            if (refreshToken.isNullOrBlank()) {
                tokenStorage.clearTokens()
                return null
            }

            val refreshed = try {
                refreshPerformer.refresh(refreshToken, tokenStorage.getDeviceId())
            } catch (_: Throwable) {
                null
            }

            if (refreshed == null) {
                tokenStorage.clearTokens()
                return null
            }

            tokenStorage.saveTokens(refreshed.accessToken, refreshed.refreshToken)
            return response.request.newBuilder()
                .header("Authorization", "Bearer ${refreshed.accessToken}")
                .build()
        }
    }

    private fun responseCount(response: Response): Int {
        var count = 1
        var current = response.priorResponse
        while (current != null) {
            count++
            current = current.priorResponse
        }
        return count
    }
}
