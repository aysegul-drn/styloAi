package com.styloai.app.feature.auth.data

import com.styloai.app.core.network.ApiResult
import com.styloai.app.core.network.ExecuteApiCallUseCase
import com.styloai.app.core.security.TokenStorage
import com.styloai.app.feature.wardrobe.data.WardrobeLocalCleaner
import javax.inject.Inject
import javax.inject.Singleton
import retrofit2.HttpException
import retrofit2.Response

interface AuthGateway {
    fun hasActiveSession(): Boolean
    suspend fun register(
        firstName: String,
        lastName: String,
        email: String,
        phone: String?,
        password: String,
        birthYear: Int?,
        isAdultConfirmed: Boolean,
        consents: List<ConsentInputDto>,
    ): ApiResult<AuthTokenResponseDto>

    suspend fun login(email: String, password: String): ApiResult<AuthTokenResponseDto>
    suspend fun sendOtp(target: String, purpose: String = "phone_verify"): ApiResult<String>
    suspend fun verifyOtp(
        target: String,
        code: String,
        purpose: String = "phone_verify",
    ): ApiResult<String>

    suspend fun forgotPassword(email: String): ApiResult<String>
    suspend fun resetPassword(email: String, code: String, newPassword: String): ApiResult<String>
    suspend fun getCurrentUser(): ApiResult<UserProfileDto>
    suspend fun listConsents(): ApiResult<List<ConsentItemDto>>
    suspend fun updateConsent(type: String, granted: Boolean): ApiResult<ConsentItemDto>
    suspend fun logout(): ApiResult<Unit>
    suspend fun logoutAll(): ApiResult<Unit>
    suspend fun deletePersonalData(): ApiResult<Unit>
    suspend fun deleteAccount(): ApiResult<Unit>
}

@Singleton
class AuthRepository @Inject constructor(
    private val api: AuthApiService,
    private val tokenStorage: TokenStorage,
    private val executeApiCall: ExecuteApiCallUseCase,
    private val wardrobeLocalCleaner: WardrobeLocalCleaner,
) : AuthGateway {

    override fun hasActiveSession(): Boolean = tokenStorage.hasActiveSession()

    override suspend fun register(
        firstName: String,
        lastName: String,
        email: String,
        phone: String?,
        password: String,
        birthYear: Int?,
        isAdultConfirmed: Boolean,
        consents: List<ConsentInputDto>,
    ): ApiResult<AuthTokenResponseDto> = executeApiCall {
        val response = api.register(
            AuthRegisterRequestDto(
                firstName = firstName,
                lastName = lastName,
                email = email,
                phone = phone?.takeIf { it.isNotBlank() },
                password = password,
                birthYear = birthYear,
                isAdultConfirmed = isAdultConfirmed,
                deviceId = tokenStorage.getDeviceId(),
                consents = consents,
            ),
        )
        tokenStorage.saveTokens(response.accessToken, response.refreshToken)
        response
    }

    override suspend fun login(email: String, password: String): ApiResult<AuthTokenResponseDto> =
        executeApiCall {
            val response = api.login(
                AuthLoginRequestDto(
                    email = email,
                    password = password,
                    deviceId = tokenStorage.getDeviceId(),
                ),
            )
            tokenStorage.saveTokens(response.accessToken, response.refreshToken)
            response
        }

    override suspend fun sendOtp(target: String, purpose: String): ApiResult<String> =
        executeApiCall {
            api.sendOtp(OtpSendRequestDto(target = target, purpose = purpose)).message
        }

    override suspend fun verifyOtp(
        target: String,
        code: String,
        purpose: String,
    ): ApiResult<String> = executeApiCall {
        api.verifyOtp(OtpVerifyRequestDto(target = target, code = code, purpose = purpose)).message
    }

    override suspend fun forgotPassword(email: String): ApiResult<String> = executeApiCall {
        api.forgotPassword(PasswordForgotRequestDto(email = email)).message
    }

    override suspend fun resetPassword(
        email: String,
        code: String,
        newPassword: String,
    ): ApiResult<String> = executeApiCall {
        api.resetPassword(
            PasswordResetRequestDto(
                email = email,
                code = code,
                newPassword = newPassword,
            ),
        ).message
    }

    override suspend fun getCurrentUser(): ApiResult<UserProfileDto> = executeApiCall {
        api.getCurrentUser()
    }

    override suspend fun listConsents(): ApiResult<List<ConsentItemDto>> = executeApiCall {
        api.listConsents().consents
    }

    override suspend fun updateConsent(type: String, granted: Boolean): ApiResult<ConsentItemDto> =
        executeApiCall {
            api.updateConsent(
                ConsentUpdateRequestDto(
                    type = type,
                    version = ConsentTypes.CURRENT_VERSION,
                    granted = granted,
                ),
            )
        }

    override suspend fun logout(): ApiResult<Unit> {
        val refreshToken = tokenStorage.getRefreshToken()
        return try {
            if (!refreshToken.isNullOrBlank()) {
                val res = api.logout(
                    AuthRefreshRequestDto(
                        refreshToken = refreshToken,
                        deviceId = tokenStorage.getDeviceId(),
                    ),
                )
                ensureSuccess(res)
            }
            ApiResult.Success(Unit)
        } catch (_: Throwable) {
            ApiResult.Success(Unit)
        } finally {
            tokenStorage.clearTokens()
            wardrobeLocalCleaner.clearLocalWardrobe()
        }
    }

    override suspend fun logoutAll(): ApiResult<Unit> = executeApiCall {
        val res = api.logoutAll()
        ensureSuccess(res)
        tokenStorage.clearTokens()
        wardrobeLocalCleaner.clearLocalWardrobe()
    }

    override suspend fun deletePersonalData(): ApiResult<Unit> = executeApiCall {
        val res = api.deletePersonalData()
        ensureSuccess(res)
        wardrobeLocalCleaner.clearLocalWardrobe()
    }

    override suspend fun deleteAccount(): ApiResult<Unit> = executeApiCall {
        val res = api.deleteAccount()
        ensureSuccess(res)
        tokenStorage.clearTokens()
        wardrobeLocalCleaner.clearLocalWardrobe()
    }

    private fun ensureSuccess(response: Response<Unit>) {
        if (!response.isSuccessful) {
            throw HttpException(response)
        }
    }
}
