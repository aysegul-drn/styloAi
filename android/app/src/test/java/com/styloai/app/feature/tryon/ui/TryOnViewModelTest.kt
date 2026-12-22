package com.styloai.app.feature.tryon.ui

import com.styloai.app.core.network.ApiError
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.auth.data.AuthGateway
import com.styloai.app.feature.auth.data.AuthTokenResponseDto
import com.styloai.app.feature.auth.data.ConsentInputDto
import com.styloai.app.feature.auth.data.ConsentItemDto
import com.styloai.app.feature.auth.data.ConsentTypes
import com.styloai.app.feature.auth.data.UserProfileDto
import com.styloai.app.feature.fit.data.FitExplanationDto
import com.styloai.app.feature.fit.data.FitFeedbackResponseDto
import com.styloai.app.feature.fit.data.FitGateway
import com.styloai.app.feature.fit.data.FitReportResponseDto
import com.styloai.app.feature.profile.data.BodyPhotoStatusResponseDto
import com.styloai.app.feature.profile.data.BodyProfileGateway
import com.styloai.app.feature.profile.data.BodyProfileResponseDto
import com.styloai.app.feature.profile.data.BodyProfileUpsertRequestDto
import com.styloai.app.feature.tryon.data.TryOnGateway
import com.styloai.app.feature.tryon.data.TryOnJobResponseDto
import com.styloai.app.feature.tryon.data.TryOnJobUpdate
import com.styloai.app.feature.tryon.data.TryOnReportReason
import com.styloai.app.feature.tryon.data.TryOnReportResponseDto
import com.styloai.app.feature.tryon.data.TryOnStates
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

private class FakeTryOnGateway : TryOnGateway {
    var createResult: ApiResult<TryOnJobResponseDto> = ApiResult.Success(sampleJob())
    var getResult: ApiResult<TryOnJobResponseDto> = ApiResult.Success(sampleJob(status = TryOnStates.DONE))
    var cancelResult: ApiResult<TryOnJobResponseDto> = ApiResult.Success(sampleJob(status = TryOnStates.CANCELLED))
    var reportResult: ApiResult<TryOnReportResponseDto> = ApiResult.Success(
        TryOnReportResponseDto(
            reportId = "rep-1",
            jobId = "job-1",
            reason = "distorted",
            productFlaggedForReview = false,
            createdAt = "2026-12-22T12:00:00Z",
        ),
    )

    val capturedIdempotencyKeys = mutableListOf<String>()
    val progressFlow = MutableSharedFlow<TryOnJobUpdate>(extraBufferCapacity = 16)
    var lastReportedReason: TryOnReportReason? = null
    var lastReportedDescription: String? = null

    override suspend fun createTryOnJob(
        productId: String,
        bodyPhotoId: String?,
        garmentObjectKey: String?,
        idempotencyKey: String,
    ): ApiResult<TryOnJobResponseDto> {
        capturedIdempotencyKeys += idempotencyKey
        return createResult
    }

    override suspend fun getTryOnJob(jobId: String): ApiResult<TryOnJobResponseDto> = getResult

    override suspend fun cancelTryOnJob(jobId: String): ApiResult<TryOnJobResponseDto> = cancelResult

    override suspend fun reportTryOnJob(
        jobId: String,
        reason: TryOnReportReason,
        description: String?,
    ): ApiResult<TryOnReportResponseDto> {
        lastReportedReason = reason
        lastReportedDescription = description
        return reportResult
    }

    override fun observeJobProgress(jobId: String): Flow<TryOnJobUpdate> = progressFlow

    companion object {
        fun sampleJob(
            jobId: String = "job-1",
            status: String = TryOnStates.QUEUED,
            stage: String = status,
            cached: Boolean = false,
            resultUrl: String? = null,
            errorCode: String? = null,
        ) = TryOnJobResponseDto(
            jobId = jobId,
            productId = "prod-1",
            bodyPhotoId = "photo-1",
            productHash = "hash-1",
            garmentCategory = "upper_body",
            status = status,
            stage = stage,
            providerName = "fake",
            cached = cached,
            disclaimerTr = "Tahmini AI görünümüdür; kesin ölçü uyumu için Beden Raporunu esas alın.",
            resultPresignedUrl = resultUrl,
            errorCode = errorCode,
            createdAt = "2026-12-22T12:00:00Z",
            updatedAt = "2026-12-22T12:00:00Z",
        )
    }
}

private class FakeTryOnAuthGateway : AuthGateway {
    val updatedConsents = mutableListOf<Pair<String, Boolean>>()
    override fun hasActiveSession(): Boolean = true
    override suspend fun register(
        firstName: String,
        lastName: String,
        email: String,
        phone: String?,
        password: String,
        birthYear: Int?,
        isAdultConfirmed: Boolean,
        consents: List<ConsentInputDto>,
    ): ApiResult<AuthTokenResponseDto> = error("unused")
    override suspend fun login(email: String, password: String): ApiResult<AuthTokenResponseDto> = error("unused")
    override suspend fun sendOtp(target: String, purpose: String): ApiResult<String> = error("unused")
    override suspend fun verifyOtp(target: String, code: String, purpose: String): ApiResult<String> = error("unused")
    override suspend fun forgotPassword(email: String): ApiResult<String> = error("unused")
    override suspend fun resetPassword(email: String, code: String, newPassword: String): ApiResult<String> = error("unused")
    override suspend fun getCurrentUser(): ApiResult<UserProfileDto> = error("unused")
    override suspend fun listConsents(): ApiResult<List<ConsentItemDto>> = ApiResult.Success(emptyList())
    override suspend fun updateConsent(type: String, granted: Boolean): ApiResult<ConsentItemDto> {
        updatedConsents += type to granted
        return ApiResult.Success(
            ConsentItemDto(
                type = type,
                version = ConsentTypes.CURRENT_VERSION,
                active = granted,
                grantedAt = "2026-12-22T12:00:00Z",
            ),
        )
    }
    override suspend fun logout(): ApiResult<Unit> = ApiResult.Success(Unit)
    override suspend fun logoutAll(): ApiResult<Unit> = ApiResult.Success(Unit)
    override suspend fun deletePersonalData(): ApiResult<Unit> = ApiResult.Success(Unit)
    override suspend fun deleteAccount(): ApiResult<Unit> = ApiResult.Success(Unit)
}

private class FakeTryOnBodyProfileGateway : BodyProfileGateway {
    override suspend fun getBodyProfile(): ApiResult<BodyProfileResponseDto> = error("unused")
    override suspend fun upsertBodyProfile(request: BodyProfileUpsertRequestDto): ApiResult<BodyProfileResponseDto> = error("unused")
    override suspend fun getBodyPhotoStatus(): ApiResult<BodyPhotoStatusResponseDto> = ApiResult.Success(
        BodyPhotoStatusResponseDto(
            hasPhoto = true,
            status = "ready",
            presignedUrl = "https://private.example/body.webp",
        ),
    )
    override suspend fun uploadBodyPhoto(imageBytes: ByteArray, mimeType: String, fileName: String): ApiResult<BodyPhotoStatusResponseDto> = error("unused")
    override suspend fun deleteBodyPhoto(): ApiResult<Unit> = ApiResult.Success(Unit)
}

private class FakeTryOnFitGateway : FitGateway {
    override suspend fun createOrGetFitReport(productId: String, preferredSizeScheme: String): ApiResult<FitReportResponseDto> =
        ApiResult.Success(
            FitReportResponseDto(
                reportId = "fit-1",
                productId = productId,
                productHash = "hash-1",
                profileVersion = "v1",
                recommendedSize = "M",
                score = 92,
                explanation = FitExplanationDto(),
                explanationSource = "fallback",
                promptVersion = "v1",
                createdAt = "2026-12-22T12:00:00Z",
            ),
        )
    override suspend fun getFitReport(reportId: String): ApiResult<FitReportResponseDto> = error("unused")
    override suspend fun submitFitFeedback(reportId: String, fitFeedback: String, regionNote: String?): ApiResult<FitFeedbackResponseDto> = error("unused")
}

@OptIn(ExperimentalCoroutinesApi::class)
class TryOnViewModelTest {
    private val testDispatcher = UnconfinedTestDispatcher()
    private lateinit var tryOnGateway: FakeTryOnGateway
    private lateinit var authGateway: FakeTryOnAuthGateway
    private lateinit var viewModel: TryOnViewModel

    @Before
    fun setup() {
        Dispatchers.setMain(testDispatcher)
        tryOnGateway = FakeTryOnGateway()
        authGateway = FakeTryOnAuthGateway()
        viewModel = TryOnViewModel(
            tryOnGateway = tryOnGateway,
            authGateway = authGateway,
            bodyProfileGateway = FakeTryOnBodyProfileGateway(),
            fitGateway = FakeTryOnFitGateway(),
        )
    }

    @After
    fun tearDown() {
        Dispatchers.resetMain()
    }

    @Test
    fun startTryOn_generatesUuidIdempotencyKey_andTracksStagesToDone() = runTest {
        viewModel.initialize("prod-1")

        assertEquals(1, tryOnGateway.capturedIdempotencyKeys.size)
        assertTrue(tryOnGateway.capturedIdempotencyKeys.first().length >= 32)
        assertEquals(TryOnPhase.WAITING, viewModel.uiState.value.phase)
        assertEquals(4, viewModel.uiState.value.remainingDailyQuota)
        assertEquals("M", viewModel.uiState.value.fitBadge?.recommendedSize)
        assertEquals(92, viewModel.uiState.value.fitBadge?.score)

        tryOnGateway.progressFlow.emit(
            TryOnJobUpdate.StageChanged("job-1", TryOnStates.PREPROCESSING, TryOnStates.PREPROCESSING),
        )
        assertEquals(TryOnStates.PREPROCESSING, viewModel.uiState.value.stage)

        tryOnGateway.progressFlow.emit(
            TryOnJobUpdate.StageChanged("job-1", TryOnStates.PARSING_GARMENT, TryOnStates.PARSING_GARMENT),
        )
        assertEquals(TryOnStates.PARSING_GARMENT, viewModel.uiState.value.stage)

        tryOnGateway.progressFlow.emit(
            TryOnJobUpdate.StageChanged("job-1", TryOnStates.FITTING, TryOnStates.FITTING),
        )
        assertEquals(TryOnStates.FITTING, viewModel.uiState.value.stage)

        tryOnGateway.progressFlow.emit(
            TryOnJobUpdate.StageChanged(
                jobId = "job-1",
                status = TryOnStates.DONE,
                stage = TryOnStates.DONE,
                resultPresignedUrl = "https://private.example/result.webp",
            ),
        )
        assertEquals(TryOnPhase.DONE, viewModel.uiState.value.phase)
        assertEquals("https://private.example/result.webp", viewModel.uiState.value.resultImageUrl)
        assertEquals("https://private.example/body.webp", viewModel.uiState.value.originalPhotoUrl)
    }

    @Test
    fun cachedResult_doesNotDecrementDailyQuota() = runTest {
        tryOnGateway.createResult = ApiResult.Success(
            FakeTryOnGateway.sampleJob(
                status = TryOnStates.DONE,
                cached = true,
                resultUrl = "https://private.example/cached.webp",
            ),
        )

        viewModel.initialize("prod-1")

        assertEquals(TryOnPhase.DONE, viewModel.uiState.value.phase)
        assertTrue(viewModel.uiState.value.cachedResult)
        assertEquals(TryOnUiState.DEFAULT_DAILY_QUOTA, viewModel.uiState.value.remainingDailyQuota)
    }

    @Test
    fun missingConsent_opensDialog_andGrantingRetriesWithNewIdempotencyKey() = runTest {
        tryOnGateway.createResult = ApiResult.Failure(
            ApiError(
                code = "CONSENT_REQUIRED",
                message = "Açık rıza gerekli",
                requestId = "req-1",
                httpStatus = 403,
                missingFields = listOf(ConsentTypes.ACIK_RIZA_FOTO, ConsentTypes.YURTDISI_AKTARIM_AI),
            ),
        )

        viewModel.initialize("prod-1")

        assertTrue(viewModel.uiState.value.showConsentDialog)
        assertEquals(2, viewModel.uiState.value.missingConsents.size)

        tryOnGateway.createResult = ApiResult.Success(FakeTryOnGateway.sampleJob())
        viewModel.grantRequiredConsentsAndRetry()

        assertFalse(viewModel.uiState.value.showConsentDialog)
        assertEquals(
            listOf(
                ConsentTypes.ACIK_RIZA_FOTO to true,
                ConsentTypes.YURTDISI_AKTARIM_AI to true,
            ),
            authGateway.updatedConsents,
        )
        assertEquals(2, tryOnGateway.capturedIdempotencyKeys.size)
        assertNotEquals(
            tryOnGateway.capturedIdempotencyKeys[0],
            tryOnGateway.capturedIdempotencyKeys[1],
        )
        assertEquals(TryOnPhase.WAITING, viewModel.uiState.value.phase)
    }

    @Test
    fun cancelActiveJob_refundsQuotaAndSetsTurkishMessage() = runTest {
        viewModel.initialize("prod-1")
        assertEquals(4, viewModel.uiState.value.remainingDailyQuota)

        viewModel.cancelActiveJob()

        assertEquals(TryOnPhase.CANCELLED, viewModel.uiState.value.phase)
        assertTrue(viewModel.uiState.value.quotaRefunded)
        assertEquals(5, viewModel.uiState.value.remainingDailyQuota)
        assertNotNull(viewModel.uiState.value.errorMessageTr)
    }

    @Test
    fun failedJobUpdate_refundsQuotaAndShowsFriendlyError() = runTest {
        viewModel.initialize("prod-1")
        assertEquals(4, viewModel.uiState.value.remainingDailyQuota)

        tryOnGateway.progressFlow.emit(
            TryOnJobUpdate.StageChanged(
                jobId = "job-1",
                status = TryOnStates.FAILED,
                stage = TryOnStates.FAILED,
                errorCode = "PROVIDER_TIMEOUT",
            ),
        )

        assertEquals(TryOnPhase.FAILED, viewModel.uiState.value.phase)
        assertTrue(viewModel.uiState.value.quotaRefunded)
        assertEquals(5, viewModel.uiState.value.remainingDailyQuota)
        assertTrue(viewModel.uiState.value.errorMessageTr.orEmpty().contains("iade edildi"))
    }

    @Test
    fun submitReport_closesSheetAndSetsConfirmationMessage() = runTest {
        viewModel.initialize("prod-1")
        viewModel.openReportSheet()
        assertTrue(viewModel.uiState.value.showReportSheet)

        viewModel.submitReport(TryOnReportReason.WRONG_GARMENT, "Farklı ceket göründü")

        assertFalse(viewModel.uiState.value.showReportSheet)
        assertEquals(TryOnReportReason.WRONG_GARMENT, tryOnGateway.lastReportedReason)
        assertEquals("Farklı ceket göründü", tryOnGateway.lastReportedDescription)
        assertTrue(viewModel.uiState.value.reportFeedbackMessageTr.orEmpty().contains("Bildiriminiz alındı"))
    }
}
