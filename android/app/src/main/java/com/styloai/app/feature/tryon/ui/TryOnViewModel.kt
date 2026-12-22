package com.styloai.app.feature.tryon.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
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
    val stageLabelTr: String = TryOnStates.labelTr(TryOnStates.QUEUED),
    val stageStepIndex: Int = 0,
    val remainingDailyQuota: Int = DEFAULT_DAILY_QUOTA,
    val dailyQuotaLimit: Int = DEFAULT_DAILY_QUOTA,
    val cachedResult: Boolean = false,
    val originalPhotoUrl: String? = null,
    val resultImageUrl: String? = null,
    val disclaimerTr: String = DEFAULT_DISCLAIMER_TR,
    val fitBadge: FitBadgeSummary? = null,
    val connectionNoticeTr: String? = null,
    val errorMessageTr: String? = null,
    val errorCode: String? = null,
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
        const val DEFAULT_DISCLAIMER_TR =
            "Tahmini AI görünümüdür; kesin ölçü uyumu için Beden Raporunu esas alın."
    }
}

@HiltViewModel
class TryOnViewModel @Inject constructor(
    private val tryOnGateway: TryOnGateway,
    private val authGateway: AuthGateway,
    private val bodyProfileGateway: BodyProfileGateway,
    private val fitGateway: FitGateway,
) : ViewModel() {

    private val _uiState = MutableStateFlow(TryOnUiState())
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
                    _uiState.update { it.copy(originalPhotoUrl = photoResult.data.presignedUrl) }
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
                stageLabelTr = TryOnStates.labelTr(TryOnStates.QUEUED),
                stageStepIndex = 0,
                errorMessageTr = null,
                errorCode = null,
                quotaRefunded = false,
                connectionNoticeTr = null,
                reportFeedbackMessageTr = null,
            )
        }

        viewModelScope.launch {
            when (val result = tryOnGateway.createTryOnJob(
                productId = productId,
                idempotencyKey = idempotencyKey,
            )) {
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
        _uiState.update { it.copy(isConsentSubmitting = true, errorMessageTr = null) }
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
                            stageLabelTr = TryOnStates.labelTr(TryOnStates.CANCELLED),
                            quotaRefunded = true,
                            remainingDailyQuota = (it.remainingDailyQuota + 1)
                                .coerceAtMost(it.dailyQuotaLimit),
                            errorMessageTr = "Deneme iptal edildi; günlük hakkınız iade edildi.",
                        )
                    }
                }
                is ApiResult.Failure -> {
                    _uiState.update {
                        it.copy(
                            isCancelling = false,
                            errorMessageTr = result.error.message,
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
                            reportFeedbackMessageTr =
                                "Bildiriminiz alındı. İnceleme ekibimiz kalite kontrolü yapacaktır.",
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
                wardrobeMessageTr =
                    "Ürün gardırop kısayolunuza eklendi. Faz 9'da tam gardırop yönetimi açılacaktır.",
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
                                stageLabelTr = TryOnStates.labelTr(update.stage),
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
                stageLabelTr = TryOnStates.labelTr(job.stage),
                stageStepIndex = TryOnStates.stepIndex(job.stage),
                cachedResult = job.cached,
                disclaimerTr = job.disclaimerTr.ifBlank { TryOnUiState.DEFAULT_DISCLAIMER_TR },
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
                    )
                }
            }
            "QUOTA_EXCEEDED", "DAILY_QUOTA_EXCEEDED", "MONTHLY_QUOTA_EXCEEDED" -> {
                _uiState.update {
                    it.copy(
                        phase = TryOnPhase.FAILED,
                        remainingDailyQuota = 0,
                        errorCode = error.code,
                        quotaRefunded = false,
                        errorMessageTr = error.message.ifBlank {
                            "Günlük sanal kabin hakkınız doldu. Yarın tekrar deneyebilirsiniz."
                        },
                    )
                }
            }
            "ACTIVE_JOB_EXISTS" -> {
                _uiState.update {
                    it.copy(
                        phase = TryOnPhase.FAILED,
                        errorCode = error.code,
                        quotaRefunded = false,
                        errorMessageTr = error.message.ifBlank {
                            "Devam eden bir sanal giydirme işleminiz var. Lütfen tamamlanmasını bekleyin."
                        },
                    )
                }
            }
            else -> {
                _uiState.update {
                    it.copy(
                        phase = TryOnPhase.FAILED,
                        errorCode = error.code,
                        quotaRefunded = false,
                        errorMessageTr = error.message.ifBlank {
                            "Sanal kabin başlatılamadı. Lütfen tekrar deneyin."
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
            "UNSUPPORTED_CATEGORY" -> "Bu ürün kategorisi sanal giydirmeyi henüz desteklemiyor."
            "OUTPUT_SAFETY_BLOCKED" -> "Güvenlik filtresi nedeniyle sonuç oluşturulamadı."
            "PROVIDER_TIMEOUT" -> "Yapay zekâ servisi zaman aşımına uğradı."
            "INVALID_OUTPUT" -> "Görsel beklenen kalitede üretilemedi."
            else -> "Sanal giydirme sırasında bir hata oluştu."
        }
        return if (refunded) "$base Hakkınız otomatik olarak iade edildi." else base
    }
}
