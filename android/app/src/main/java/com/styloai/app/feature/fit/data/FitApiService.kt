package com.styloai.app.feature.fit.data

import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Path

interface FitApiService {
    @POST("/api/v1/fit/report")
    suspend fun createOrGetFitReport(
        @Body request: FitReportRequestDto,
    ): Response<FitReportResponseDto>

    @GET("/api/v1/fit/reports/{reportId}")
    suspend fun getFitReport(
        @Path("reportId") reportId: String,
    ): Response<FitReportResponseDto>

    @POST("/api/v1/fit/reports/{reportId}/feedback")
    suspend fun submitFitFeedback(
        @Path("reportId") reportId: String,
        @Body request: FitFeedbackRequestDto,
    ): Response<FitFeedbackResponseDto>
}
