package com.styloai.app.feature.fit.data

import com.styloai.app.core.network.ApiResult
import com.styloai.app.core.network.ExecuteApiCallUseCase
import javax.inject.Inject
import javax.inject.Singleton
import retrofit2.HttpException
import retrofit2.Response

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
        val response = api.createOrGetFitReport(
            FitReportRequestDto(
                productId = productId,
                preferredSizeScheme = preferredSizeScheme,
            ),
        )
        unwrapResponse(response)
    }

    override suspend fun getFitReport(reportId: String): ApiResult<FitReportResponseDto> =
        executeApiCall { unwrapResponse(api.getFitReport(reportId)) }

    override suspend fun submitFitFeedback(
        reportId: String,
        fitFeedback: String,
        regionNote: String?,
    ): ApiResult<FitFeedbackResponseDto> = executeApiCall {
        val response = api.submitFitFeedback(
            reportId = reportId,
            request = FitFeedbackRequestDto(
                fitFeedback = fitFeedback,
                regionNote = regionNote?.trim()?.takeIf { it.isNotEmpty() },
            ),
        )
        unwrapResponse(response)
    }

    private fun <T> unwrapResponse(response: Response<T>): T {
        if (!response.isSuccessful) {
            throw HttpException(response)
        }
        return response.body() ?: throw HttpException(response)
    }
}
