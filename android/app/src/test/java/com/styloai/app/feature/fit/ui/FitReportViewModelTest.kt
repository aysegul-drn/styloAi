package com.styloai.app.feature.fit.ui

import com.styloai.app.core.network.ApiError
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.fit.data.FitExplanationDto
import com.styloai.app.feature.fit.data.FitFeedbackResponseDto
import com.styloai.app.feature.fit.data.FitGateway
import com.styloai.app.feature.fit.data.FitReportResponseDto
import com.styloai.app.feature.fit.data.FitWarningItemDto
import com.styloai.app.feature.fit.data.RegionFitDetailDto
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

private class FakeFitGateway : FitGateway {
    var nextError: ApiError? = null
    var lastFeedbackValue: String? = null
    var lastFeedbackNote: String? = null

    val sampleReport = FitReportResponseDto(
        reportId = "rep-1",
        productId = "prod-1",
        productHash = "hash-1",
        profileVersion = "prof-v1",
        recommendedSize = "M",
        alternativeSize = "L",
        alternativeReasonCode = "BETWEEN_SIZES_ROOMIER_FIT",
        isEstimatedChart = true,
        sizeScheme = "alpha",
        score = 88,
        regionFit = mapOf(
            "chest" to RegionFitDetailDto(deltaCm = 4.0, label = "ideal"),
            "waist" to RegionFitDetailDto(deltaCm = 2.0, label = "tight"),
        ),
        sizeRegions = mapOf(
            "M" to mapOf(
                "chest" to RegionFitDetailDto(deltaCm = 4.0, label = "ideal"),
                "waist" to RegionFitDetailDto(deltaCm = 2.0, label = "tight"),
            ),
            "L" to mapOf(
                "chest" to RegionFitDetailDto(deltaCm = 8.0, label = "relaxed"),
                "waist" to RegionFitDetailDto(deltaCm = 6.0, label = "ideal"),
            ),
        ),
        sizeScores = mapOf("M" to 88, "L" to 84),
        warnings = listOf(
            FitWarningItemDto(
                code = "NATURAL_FIBER_SHRINKAGE",
                severity = "warning",
                messageTr = "Esnemeyen doğal lif yıkamada çekebilir; bir beden büyük düşünün.",
            ),
        ),
        explanation = FitExplanationDto(
            whyItFits = listOf("Göğüs hattında dengeli bir kalıp sunuyor."),
            watchOuts = listOf("Bel bölgesinde daha yakın bir oturuş sunar."),
            sizeAdvice = "M bedenini öneriyoruz, daha rahat duruş için L değerlendirilebilir.",
        ),
        explanationSource = "fallback",
        promptVersion = "fit_explanation_v1",
        cacheHit = false,
        createdAt = "2026-12-20T14:00:00Z",
    )

    override suspend fun createOrGetFitReport(
        productId: String,
        preferredSizeScheme: String,
    ): ApiResult<FitReportResponseDto> {
        nextError?.let { return ApiResult.Failure(it) }
        return ApiResult.Success(sampleReport)
    }

    override suspend fun getFitReport(reportId: String): ApiResult<FitReportResponseDto> {
        nextError?.let { return ApiResult.Failure(it) }
        return ApiResult.Success(sampleReport)
    }

    override suspend fun submitFitFeedback(
        reportId: String,
        fitFeedback: String,
        regionNote: String?,
    ): ApiResult<FitFeedbackResponseDto> {
        nextError?.let { return ApiResult.Failure(it) }
        lastFeedbackValue = fitFeedback
        lastFeedbackNote = regionNote
        return ApiResult.Success(
            FitFeedbackResponseDto(
                id = "fb-1",
                reportId = reportId,
                fitFeedback = fitFeedback,
                regionNote = regionNote,
                createdAt = "2026-12-20T14:05:00Z",
            ),
        )
    }
}

@OptIn(ExperimentalCoroutinesApi::class)
class FitReportViewModelTest {

    private val testDispatcher = UnconfinedTestDispatcher()
    private lateinit var gateway: FakeFitGateway
    private lateinit var viewModel: FitReportViewModel

    @Before
    fun setup() {
        Dispatchers.setMain(testDispatcher)
        gateway = FakeFitGateway()
        viewModel = FitReportViewModel(gateway)
    }

    @After
    fun tearDown() {
        Dispatchers.resetMain()
    }

    @Test
    fun `loadReportForProduct loads report and updates regional bars on size switch`() = runTest {
        viewModel.loadReportForProduct("prod-1")

        val initialState = viewModel.uiState.value
        assertNotNull(initialState.report)
        assertEquals("M", initialState.selectedSize)
        assertEquals(88, initialState.displayedScore)
        assertEquals("tight", initialState.displayedRegionFit["waist"]?.label)

        viewModel.selectSize("L")
        val switchedState = viewModel.uiState.value
        assertEquals("L", switchedState.selectedSize)
        assertEquals(84, switchedState.displayedScore)
        assertEquals("ideal", switchedState.displayedRegionFit["waist"]?.label)
    }

    @Test
    fun `missing body measurements error triggers navigation flag`() = runTest {
        gateway.nextError = ApiError(
            code = "MISSING_BODY_MEASUREMENTS",
            message = "Lütfen önce vücut ölçülerinizi tamamlayın.",
            requestId = "req-422",
            httpStatus = 422,
        )

        viewModel.loadReportForProduct("prod-1")

        val state = viewModel.uiState.value
        assertTrue(state.needsBodyMeasurements)
        assertFalse(state.isLoading)

        viewModel.consumeMissingMeasurementsNavigation()
        assertFalse(viewModel.uiState.value.needsBodyMeasurements)
    }

    @Test
    fun `submitFeedback sends trimmed note and records submitted state`() = runTest {
        viewModel.loadReportForProduct("prod-1")
        viewModel.updateFeedbackNote("  Göğüs kısmı biraz dar  ")
        viewModel.submitFeedback("too_small")

        val state = viewModel.uiState.value
        assertEquals("too_small", state.submittedFeedback)
        assertEquals("too_small", gateway.lastFeedbackValue)
        assertEquals("Göğüs kısmı biraz dar", gateway.lastFeedbackNote)
        assertNotNull(state.feedbackMessage)
    }
}
