package com.styloai.app.feature.tryon.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.styloai.app.R
import com.styloai.app.core.localization.JvmStringsXmlResolver
import com.styloai.app.core.localization.StringResolver
import com.styloai.app.core.network.ApiError
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.auth.data.AuthGateway
import com.styloai.app.feature.auth.data.ConsentTypes
import com.styloai.app.feature.fit.data.FitGateway
import com.styloai.app.feature.profile.data.BodyProfileGateway
import com.styloai.app.feature.tryon.data.TryOnGateway
import com.styloai.app.feature.tryon.data.TryOnJobResponseDto
import com.styloai.app.feature.tryon.data.TryOnJobUpdate
import com.styloai.app.feature.tryon.data.TryOnReportReason
import com.styloai.app.feature.tryon.data.TryOnStates
import dagger.hilt.android.lifecycle.HiltViewModel
import java.util.UUID
import javax.inject.Inject
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

enum class TryOnPhase {
    IDLE,
    PREPARING,
    WAITING,
    DONE,
    FAILED,
    CANCELLED,
}

data class FitBadgeSummary(
    val recommendedSize: String,
    val score: Int,
)

data class TryOnUiState(
    val productId: String = "",
    val jobId: String? = null,
    val phase: TryOnPhase = TryOnPhase.IDLE,
    val stage: String = TryOnStates.QUEUED,
    val status: String = TryOnStates.QUEUED,
    val stageLabelTr: String = "",
    val stageStepIndex: Int = 0,
    val remainingDailyQuota: Int = DEFAULT_DAILY_QUOTA,
    val dailyQuotaLimit: Int = DEFAULT_DAILY_QUOTA,
    val cachedResult: Boolean = false,
    val originalPhotoUrl: String? = null,
    val originalPhotoObjectKey: String? = null,
    val resultImageUrl: String? = null,
    val disclaimerTr: String = "",
    val fitBadge: FitBadgeSummary? = null,
    val connectionNoticeTr: String? = null,
    val errorMessageTr: String? = null,
    val errorCode: String? = null,
    val errorRequestId: String? = null,
    val quotaRefunded: Boolean = false,
    val showConsentDialog: Boolean = false,
    val missingConsents: List<String> = emptyList(),
    val isConsentSubmitting: Boolean = false,
    val isCancelling: Boolean = false,
    val showReportSheet: Boolean = false,
    val isSubmittingReport: Boolean = false,
    val reportFeedbackMessageTr: String? = null,
    val wardrobeMessageTr: String? = null,
) {
    companion object {
        const val DEFAULT_DAILY_QUOTA = 5
    }
}

@HiltViewModel
class TryOnViewModel @Inject constructor(
    private val tryOnGateway: TryOnGateway,
    private val authGateway: AuthGateway,
    private val bodyProfileGateway: BodyProfileGateway,
    private val fitGateway: FitGateway,
    private val strings: StringResolver,
) : ViewModel() {

    constructor(
        tryOnGateway: TryOnGateway,
        authGateway: AuthGateway,
        bodyProfileGateway: BodyProfileGateway,
        fitGateway: FitGateway,
    ) : this(tryOnGateway, authGateway, bodyProfileGateway, fitGateway, JvmStringsXmlResolver)

    private val _uiState = MutableStateFlow(
        TryOnUiState(
            stageLabelTr = TryOnStates.labelTr(TryOnStates.QUEUED, strings),
            disclaimerTr = strings.get(R.string.tryon_default_disclaimer),
        ),
    )
    val uiState: StateFlow<TryOnUiState> = _uiState.asStateFlow()

    private var progressJob: Job? = null
    private var currentIdempotencyKey: String? = null
    private var initializedForKey: String? = null

    fun initialize(productId: String, existingJobId: String? = null) {
        val initKey = "$productId|${existingJobId.orEmpty()}"
        if (initializedForKey == initKey) return
        initializedForKey = initKey

        _uiState.update { it.copy(productId = productId, jobId = existingJobId) }
        loadContextData(productId)

        if (!existingJobId.isNullOrBlank()) {
            resumeExistingJob(existingJobId)
        } else {
            startTryOn(productId)
        }
    }

    private fun loadContextData(productId: String) {
        viewModelScope.launch {
            when (val photoResult = bodyProfileGateway.getBodyPhotoStatus()) {
                is ApiResult.Success -> {
                    _uiState.update {
                        it.copy(
                            originalPhotoUrl = photoResult.data.presignedUrl,
                            originalPhotoObjectKey = photoResult.data.objectKey,
                        )
                    }
                }
                is ApiResult.Failure -> Unit
            }
        }
        if (productId.isNotBlank()) {
            viewModelScope.launch {
                when (val fitResult = fitGateway.createOrGetFitReport(productId)) {
                    is ApiResult.Success -> {
                        val r = fitResult.data
                        _uiState.update {
                            it.copy(
                                fitBadge = FitBadgeSummary(
                                    recommendedSize = r.recommendedSize,
                                    score = r.score,
                                ),
                            )
                        }
                    }
                    is ApiResult.Failure -> Unit
                }
            }
        }
    }

    fun startTryOn(
        productId: String = _uiState.value.productId,
        forceNewIdempotencyKey: Boolean = true,
    ) {
        if (productId.isBlank()) return
        progressJob?.cancel()

        val idempotencyKey = if (forceNewIdempotencyKey || currentIdempotencyKey == null) {
            UUID.randomUUID().toString().also { currentIdempotencyKey = it }
        } else {
            currentIdempotencyKey!!
        }

        _uiState.update {
            it.copy(
                productId = productId,
                phase = TryOnPhase.PREPARING,
                stage = TryOnStates.QUEUED,
                status = TryOnStates.QUEUED,
                stageLabelTr = TryOnStates.labelTr(TryOnStates.QUEUED, strings),
                stageStepIndex = 0,
                errorMessageTr = null,
                errorCode = null,
                errorRequestId = null,
                quotaRefunded = false,
                connectionNoticeTr = null,
                reportFeedbackMessageTr = null,
            )
        }

        viewModelScope.launch {
            when (
                val result = tryOnGateway.createTryOnJob(
                    productId = productId,
                    idempotencyKey = idempotencyKey,
                )
            ) {
                is ApiResult.Success -> {
                    val job = result.data
                    val quotaAfter = if (job.cached) {
                        _uiState.value.remainingDailyQuota
                    } else {
                        (_uiState.value.remainingDailyQuota - 1).coerceAtLeast(0)
                    }
                    applyJobSnapshot(job, remainingQuotaOverride = quotaAfter)
                    if (!TryOnStates.isTerminal(job.status)) {
                        observeJob(job.jobId)
                    }
                }
                is ApiResult.Failure -> handleStartFailure(result.error)
            }
        }
    }

    fun resumeExistingJob(jobId: String) {
        progressJob?.cancel()
        _uiState.update {
            it.copy(
                jobId = jobId,
                phase = TryOnPhase.WAITING,
                errorMessageTr = null,
                errorCode = null,
                errorRequestId = null,
            )
        }
        viewModelScope.launch {
            when (val result = tryOnGateway.getTryOnJob(jobId)) {
                is ApiResult.Success -> {
                    applyJobSnapshot(result.data)
                    if (!TryOnStates.isTerminal(result.data.status)) {
                        observeJob(jobId)
                    }
                }
                is ApiResult.Failure -> handleStartFailure(result.error)
            }
        }
    }

    fun grantRequiredConsentsAndRetry() {
        val missing = _uiState.value.missingConsents.ifEmpty {
            listOf(ConsentTypes.ACIK_RIZA_FOTO, ConsentTypes.YURTDISI_AKTARIM_AI)
        }
        _uiState.update { it.copy(isConsentSubmitting = true, errorMessageTr = null, errorRequestId = null) }
        viewModelScope.launch {
            var failedError: ApiError? = null
            for (consentType in missing) {
                when (val res = authGateway.updateConsent(consentType, granted = true)) {
                    is ApiResult.Success -> Unit
                    is ApiResult.Failure -> {
                        failedError = res.error
                        break
                    }
                }
            }
            if (failedError != null) {
                _uiState.update {
                    it.copy(
                        isConsentSubmitting = false,
                        errorMessageTr = failedError.message,
                        errorRequestId = failedError.requestId,
                    )
                }
            } else {
                _uiState.update {
                    it.copy(
                        isConsentSubmitting = false,
                        showConsentDialog = false,
                        missingConsents = emptyList(),
                    )
                }
                startTryOn(_uiState.value.productId, forceNewIdempotencyKey = true)
            }
        }
    }

    fun dismissConsentDialog() {
        _uiState.update { it.copy(showConsentDialog = false) }
    }

    fun cancelActiveJob() {
        val activeJobId = _uiState.value.jobId ?: run {
            _uiState.update { it.copy(phase = TryOnPhase.CANCELLED) }
            return
        }
        _uiState.update { it.copy(isCancelling = true) }
        progressJob?.cancel()
        viewModelScope.launch {
            when (val result = tryOnGateway.cancelTryOnJob(activeJobId)) {
                is ApiResult.Success -> {
                    _uiState.update {
                        it.copy(
                            isCancelling = false,
                            phase = TryOnPhase.CANCELLED,
                            status = TryOnStates.CANCELLED,
                            stage = TryOnStates.CANCELLED,
                            stageLabelTr = TryOnStates.labelTr(TryOnStates.CANCELLED, strings),
                            quotaRefunded = true,
                            remainingDailyQuota = (it.remainingDailyQuota + 1)
                                .coerceAtMost(it.dailyQuotaLimit),
                            errorMessageTr = strings.get(R.string.tryon_msg_cancelled_refunded),
                            errorRequestId = null,
                        )
                    }
                }
                is ApiResult.Failure -> {
                    _uiState.update {
                        it.copy(
                            isCancelling = false,
                            errorMessageTr = result.error.message,
                            errorRequestId = result.error.requestId,
                        )
                    }
                }
            }
        }
    }

    fun openReportSheet() {
        _uiState.update { it.copy(showReportSheet = true, reportFeedbackMessageTr = null) }
    }

    fun dismissReportSheet() {
        _uiState.update { it.copy(showReportSheet = false) }
    }

    fun submitReport(reason: TryOnReportReason, description: String? = null) {
        val jobId = _uiState.value.jobId ?: return
        _uiState.update { it.copy(isSubmittingReport = true) }
        viewModelScope.launch {
            when (val result = tryOnGateway.reportTryOnJob(jobId, reason, description)) {
                is ApiResult.Success -> {
                    _uiState.update {
                        it.copy(
                            isSubmittingReport = false,
                            showReportSheet = false,
                            reportFeedbackMessageTr = strings.get(R.string.tryon_msg_report_received),
                        )
                    }
                }
                is ApiResult.Failure -> {
                    _uiState.update {
                        it.copy(
                            isSubmittingReport = false,
                            reportFeedbackMessageTr = result.error.message,
                        )
                    }
                }
            }
        }
    }

    fun onAddToWardrobeClicked() {
        _uiState.update {
            it.copy(
                wardrobeMessageTr = strings.get(R.string.tryon_msg_added_to_wardrobe),
            )
        }
    }

    fun consumeTransientMessages() {
        _uiState.update {
            it.copy(reportFeedbackMessageTr = null, wardrobeMessageTr = null)
        }
    }

    private fun observeJob(jobId: String) {
        progressJob?.cancel()
        progressJob = viewModelScope.launch {
            tryOnGateway.observeJobProgress(jobId).collect { update ->
                when (update) {
                    is TryOnJobUpdate.StageChanged -> {
                        val phase = phaseForStatus(update.status)
                        val refunded = update.status == TryOnStates.FAILED ||
                            update.status == TryOnStates.CANCELLED
                        _uiState.update { current ->
                            current.copy(
                                jobId = update.jobId,
                                phase = phase,
                                status = update.status,
                                stage = update.stage,
                                stageLabelTr = TryOnStates.labelTr(update.stage, strings),
                                stageStepIndex = TryOnStates.stepIndex(update.stage),
                                resultImageUrl = update.resultPresignedUrl ?: current.resultImageUrl,
                                errorCode = update.errorCode,
                                quotaRefunded = if (refunded) true else current.quotaRefunded,
                                remainingDailyQuota = if (refunded && !current.quotaRefunded) {
                                    (current.remainingDailyQuota + 1)
                                        .coerceAtMost(current.dailyQuotaLimit)
                                } else {
                                    current.remainingDailyQuota
                                },
                                errorMessageTr = if (update.status == TryOnStates.FAILED) {
                                    friendlyErrorMessage(update.errorCode, refunded = true)
                                } else {
                                    current.errorMessageTr
                                },
                            )
                        }
                    }
                    is TryOnJobUpdate.Snapshot -> applyJobSnapshot(update.job)
                    is TryOnJobUpdate.ConnectionWarning -> {
                        _uiState.update { it.copy(connectionNoticeTr = update.messageTr) }
                    }
                }
            }
        }
    }

    private fun applyJobSnapshot(
        job: TryOnJobResponseDto,
        remainingQuotaOverride: Int? = null,
    ) {
        val phase = phaseForStatus(job.status)
        val refunded = job.status == TryOnStates.FAILED || job.status == TryOnStates.CANCELLED
        _uiState.update { current ->
            val nextQuota = remainingQuotaOverride ?: if (refunded && !current.quotaRefunded) {
                (current.remainingDailyQuota + 1).coerceAtMost(current.dailyQuotaLimit)
            } else {
                current.remainingDailyQuota
            }
            current.copy(
                jobId = job.jobId,
                productId = job.productId ?: current.productId,
                phase = phase,
                status = job.status,
                stage = job.stage,
                stageLabelTr = TryOnStates.labelTr(job.stage, strings),
                stageStepIndex = TryOnStates.stepIndex(job.stage),
                cachedResult = job.cached,
                disclaimerTr = job.disclaimerTr.ifBlank {
                    strings.get(R.string.tryon_default_disclaimer)
                },
                resultImageUrl = job.resultPresignedUrl ?: current.resultImageUrl,
                errorCode = job.errorCode,
                remainingDailyQuota = nextQuota,
                quotaRefunded = if (refunded) true else current.quotaRefunded,
                connectionNoticeTr = null,
                errorMessageTr = if (job.status == TryOnStates.FAILED) {
                    friendlyErrorMessage(job.errorCode, refunded = true)
                } else {
                    null
                },
            )
        }
    }

    private fun handleStartFailure(error: ApiError) {
        when (error.code) {
            "CONSENT_REQUIRED" -> {
                val missing = error.missingFields.ifEmpty {
                    listOf(ConsentTypes.ACIK_RIZA_FOTO, ConsentTypes.YURTDISI_AKTARIM_AI)
                }
                _uiState.update {
                    it.copy(
                        phase = TryOnPhase.IDLE,
                        showConsentDialog = true,
                        missingConsents = missing,
                        errorCode = error.code,
                        errorMessageTr = error.message,
                        errorRequestId = error.requestId,
                    )
                }
            }
            "QUOTA_EXCEEDED", "DAILY_QUOTA_EXCEEDED", "MONTHLY_QUOTA_EXCEEDED" -> {
                _uiState.update {
                    it.copy(
                        phase = TryOnPhase.FAILED,
                        remainingDailyQuota = 0,
                        errorCode = error.code,
                        errorRequestId = error.requestId,
                        quotaRefunded = false,
                        errorMessageTr = error.message.ifBlank {
                            strings.get(R.string.tryon_err_quota_exceeded)
                        },
                    )
                }
            }
            "ACTIVE_JOB_EXISTS" -> {
                _uiState.update {
                    it.copy(
                        phase = TryOnPhase.FAILED,
                        errorCode = error.code,
                        errorRequestId = error.requestId,
                        quotaRefunded = false,
                        errorMessageTr = error.message.ifBlank {
                            strings.get(R.string.tryon_err_active_job_exists)
                        },
                    )
                }
            }
            else -> {
                _uiState.update {
                    it.copy(
                        phase = TryOnPhase.FAILED,
                        errorCode = error.code,
                        errorRequestId = error.requestId,
                        quotaRefunded = false,
                        errorMessageTr = error.message.ifBlank {
                            strings.get(R.string.tryon_err_start_failed)
                        },
                    )
                }
            }
        }
    }

    private fun phaseForStatus(status: String): TryOnPhase = when (status) {
        TryOnStates.DONE -> TryOnPhase.DONE
        TryOnStates.FAILED -> TryOnPhase.FAILED
        TryOnStates.CANCELLED -> TryOnPhase.CANCELLED
        else -> TryOnPhase.WAITING
    }

    private fun friendlyErrorMessage(errorCode: String?, refunded: Boolean): String {
        val base = when (errorCode) {
            "UNSUPPORTED_CATEGORY" -> strings.get(R.string.tryon_err_unsupported_category)
            "OUTPUT_SAFETY_BLOCKED" -> strings.get(R.string.tryon_err_safety_blocked)
            "PROVIDER_TIMEOUT" -> strings.get(R.string.tryon_err_provider_timeout)
            "INVALID_OUTPUT" -> strings.get(R.string.tryon_err_invalid_output)
            else -> strings.get(R.string.tryon_err_generic_failure)
        }
        return if (refunded) strings.get(R.string.tryon_err_refund_suffix, base) else base
    }
}
