package com.styloai.app.feature.tryon.data

import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.Header
import retrofit2.http.POST
import retrofit2.http.Path

interface TryOnApiService {
    @POST("api/v1/try-on")
    suspend fun createTryOnJob(
        @Header("Idempotency-Key") idempotencyKey: String,
        @Body request: TryOnCreateRequestDto,
    ): Response<TryOnJobResponseDto>

    @GET("api/v1/try-on/{jobId}")
    suspend fun getTryOnJob(
        @Path("jobId") jobId: String,
    ): Response<TryOnJobResponseDto>

    @POST("api/v1/try-on/{jobId}/cancel")
    suspend fun cancelTryOnJob(
        @Path("jobId") jobId: String,
    ): Response<TryOnJobResponseDto>

    @POST("api/v1/try-on/{jobId}/report")
    suspend fun reportTryOnJob(
        @Path("jobId") jobId: String,
        @Body request: TryOnReportRequestDto,
    ): Response<TryOnReportResponseDto>
}
