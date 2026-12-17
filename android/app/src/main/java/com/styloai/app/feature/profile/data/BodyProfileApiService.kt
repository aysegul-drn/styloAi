package com.styloai.app.feature.profile.data

import okhttp3.MultipartBody
import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.DELETE
import retrofit2.http.GET
import retrofit2.http.Multipart
import retrofit2.http.POST
import retrofit2.http.PUT
import retrofit2.http.Part

interface BodyProfileApiService {
    @GET("api/v1/users/body-profile")
    suspend fun getBodyProfile(): BodyProfileResponseDto

    @PUT("api/v1/users/body-profile")
    suspend fun upsertBodyProfile(
        @Body request: BodyProfileUpsertRequestDto,
    ): BodyProfileResponseDto

    @GET("api/v1/users/body-photo")
    suspend fun getBodyPhotoStatus(): BodyPhotoStatusResponseDto

    @Multipart
    @POST("api/v1/users/body-photo")
    suspend fun uploadBodyPhoto(
        @Part file: MultipartBody.Part,
    ): BodyPhotoStatusResponseDto

    @DELETE("api/v1/users/body-photo")
    suspend fun deleteBodyPhoto(): Response<Unit>
}
