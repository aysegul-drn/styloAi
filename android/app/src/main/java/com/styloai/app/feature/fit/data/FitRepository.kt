package com.styloai.app.feature.fit.data

import com.styloai.app.core.network.ApiResult
import com.styloai.app.core.network.ExecuteApiCallUseCase
import javax.inject.Inject
import javax.inject.Singleton

interface FitGateway {
    suspend fun createOrGetFitReport(
        productId: String,
        preferredSizeScheme: String = "auto",
    ): ApiResult<FitReportResponseDto>

    suspend fun getFitReport(reportId: String): ApiResult<FitReportResponseDto>

    suspend fun submitFitFeedback(
        reportId: String,
        fitFeedback: String,
        regionNote: String? = null,
    ): ApiResult<FitFeedbackResponseDto>
}

@Singleton
class FitRepository @Inject constructor(
    private val api: FitApiService,
    private val executeApiCall: ExecuteApiCallUseCase,
) : FitGateway {

    override suspend fun createOrGetFitReport(
        productId: String,
        preferredSizeScheme: String,
    ): ApiResult<FitReportResponseDto> = executeApiCall {
        api.createOrGetFitReport(
            FitReportRequestDto(
                productId = productId,
                preferredSizeScheme = preferredSizeScheme,
            ),
        )
    }

    override suspend fun getFitReport(reportId: String): ApiResult<FitReportResponseDto> =
        executeApiCall { api.getFitReport(reportId) }

    override suspend fun submitFitFeedback(
        reportId: String,
        fitFeedback: String,
        regionNote: String?,
    ): ApiResult<FitFeedbackResponseDto> = executeApiCall {
        api.submitFitFeedback(
            reportId = reportId,
            request = FitFeedbackRequestDto(
                fitFeedback = fitFeedback,
                regionNote = regionNote?.trim()?.takeIf { it.isNotEmpty() },
            ),
        )
    }
}
