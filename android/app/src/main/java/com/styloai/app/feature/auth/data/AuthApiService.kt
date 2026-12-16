package com.styloai.app.feature.auth.data

import retrofit2.Call
import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.DELETE
import retrofit2.http.GET
import retrofit2.http.PATCH
import retrofit2.http.POST

interface RefreshApiService {
    @POST("api/v1/auth/refresh")
    fun refreshBlocking(@Body request: AuthRefreshRequestDto): Call<AuthTokenResponseDto>
}

interface AuthApiService {
    @POST("api/v1/auth/register")
    suspend fun register(@Body request: AuthRegisterRequestDto): AuthTokenResponseDto

    @POST("api/v1/auth/login")
    suspend fun login(@Body request: AuthLoginRequestDto): AuthTokenResponseDto

    @POST("api/v1/auth/logout")
    suspend fun logout(@Body request: AuthRefreshRequestDto): Response<Unit>

    @POST("api/v1/auth/logout-all")
    suspend fun logoutAll(): Response<Unit>

    @POST("api/v1/auth/otp/send")
    suspend fun sendOtp(@Body request: OtpSendRequestDto): GenericMessageResponseDto

    @POST("api/v1/auth/otp/verify")
    suspend fun verifyOtp(@Body request: OtpVerifyRequestDto): GenericMessageResponseDto

    @POST("api/v1/auth/password/forgot")
    suspend fun forgotPassword(@Body request: PasswordForgotRequestDto): GenericMessageResponseDto

    @POST("api/v1/auth/password/reset")
    suspend fun resetPassword(@Body request: PasswordResetRequestDto): GenericMessageResponseDto

    @GET("api/v1/users/me")
    suspend fun getCurrentUser(): UserProfileDto

    @GET("api/v1/users/me/consents")
    suspend fun listConsents(): ConsentListResponseDto

    @PATCH("api/v1/users/me/consents")
    suspend fun updateConsent(@Body request: ConsentUpdateRequestDto): ConsentItemDto

    @DELETE("api/v1/users/me/data")
    suspend fun deletePersonalData(): Response<Unit>

    @DELETE("api/v1/users/me")
    suspend fun deleteAccount(): Response<Unit>
}
