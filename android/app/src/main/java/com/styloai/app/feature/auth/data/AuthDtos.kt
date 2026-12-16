package com.styloai.app.feature.auth.data

import com.squareup.moshi.Json

object ConsentTypes {
    const val KVKK_AYDINLATMA = "kvkk_aydinlatma"
    const val ACIK_RIZA_FOTO = "acik_riza_foto"
    const val YURTDISI_AKTARIM_AI = "yurtdisi_aktarim_ai"
    const val PAZARLAMA = "pazarlama"
    const val CURRENT_VERSION = "v1.0"
}

data class ConsentInputDto(
    @Json(name = "type") val type: String,
    @Json(name = "version") val version: String = ConsentTypes.CURRENT_VERSION,
    @Json(name = "granted") val granted: Boolean,
)

data class ConsentItemDto(
    @Json(name = "type") val type: String,
    @Json(name = "version") val version: String,
    @Json(name = "active") val active: Boolean,
    @Json(name = "granted_at") val grantedAt: String,
    @Json(name = "revoked_at") val revokedAt: String? = null,
)

data class ConsentListResponseDto(
    @Json(name = "consents") val consents: List<ConsentItemDto>,
)

data class ConsentUpdateRequestDto(
    @Json(name = "type") val type: String,
    @Json(name = "version") val version: String = ConsentTypes.CURRENT_VERSION,
    @Json(name = "granted") val granted: Boolean,
)

data class AuthRegisterRequestDto(
    @Json(name = "first_name") val firstName: String,
    @Json(name = "last_name") val lastName: String,
    @Json(name = "email") val email: String,
    @Json(name = "phone") val phone: String?,
    @Json(name = "password") val password: String,
    @Json(name = "birth_year") val birthYear: Int?,
    @Json(name = "is_adult_confirmed") val isAdultConfirmed: Boolean,
    @Json(name = "device_id") val deviceId: String,
    @Json(name = "consents") val consents: List<ConsentInputDto>,
)

data class AuthLoginRequestDto(
    @Json(name = "email") val email: String,
    @Json(name = "password") val password: String,
    @Json(name = "device_id") val deviceId: String,
)

data class AuthRefreshRequestDto(
    @Json(name = "refresh_token") val refreshToken: String,
    @Json(name = "device_id") val deviceId: String? = null,
)

data class AuthTokenResponseDto(
    @Json(name = "access_token") val accessToken: String,
    @Json(name = "refresh_token") val refreshToken: String,
    @Json(name = "token_type") val tokenType: String = "bearer",
    @Json(name = "expires_in") val expiresIn: Int = 1800,
)

data class OtpSendRequestDto(
    @Json(name = "target") val target: String,
    @Json(name = "purpose") val purpose: String = "phone_verify",
)

data class OtpVerifyRequestDto(
    @Json(name = "target") val target: String,
    @Json(name = "code") val code: String,
    @Json(name = "purpose") val purpose: String = "phone_verify",
)

data class PasswordForgotRequestDto(
    @Json(name = "email") val email: String,
)

data class PasswordResetRequestDto(
    @Json(name = "email") val email: String,
    @Json(name = "code") val code: String,
    @Json(name = "new_password") val newPassword: String,
)

data class GenericMessageResponseDto(
    @Json(name = "message") val message: String,
)

data class UserProfileDto(
    @Json(name = "id") val id: String,
    @Json(name = "first_name") val firstName: String,
    @Json(name = "last_name") val lastName: String,
    @Json(name = "email") val email: String,
    @Json(name = "birth_year") val birthYear: Int?,
    @Json(name = "is_adult_confirmed") val isAdultConfirmed: Boolean,
    @Json(name = "phone_verified") val phoneVerified: Boolean,
)
