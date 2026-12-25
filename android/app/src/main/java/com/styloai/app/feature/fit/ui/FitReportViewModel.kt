package com.styloai.app.feature.fit.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.styloai.app.R
import com.styloai.app.core.localization.JvmStringsXmlResolver
import com.styloai.app.core.localization.StringResolver
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.fit.data.FitGateway
import com.styloai.app.feature.fit.data.FitReportResponseDto
import com.styloai.app.feature.fit.data.RegionFitDetailDto
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class FitReportUiState(
    val isLoading: Boolean = false,
    val report: FitReportResponseDto? = null,
    val selectedSize: String? = null,
    val needsBodyMeasurements: Boolean = false,
    val errorMessage: String? = null,
    val errorRequestId: String? = null,
    val isSubmittingFeedback: Boolean = false,
    val submittedFeedback: String? = null,
    val feedbackNote: String = "",
    val feedbackMessage: String? = null,
) {
    val displayedRegionFit: Map<String, RegionFitDetailDto>
        get() {
            val currentReport = report ?: return emptyMap()
            val activeSize = selectedSize ?: currentReport.recommendedSize
            return currentReport.sizeRegions[activeSize] ?: currentReport.regionFit
        }

    val displayedScore: Int
        get() {
            val currentReport = report ?: return 0
            val activeSize = selectedSize ?: currentReport.recommendedSize
            return currentReport.sizeScores[activeSize] ?: currentReport.score
        }
}

@HiltViewModel
class FitReportViewModel @Inject constructor(
    private val fitGateway: FitGateway,
    private val strings: StringResolver,
) : ViewModel() {

    constructor(fitGateway: FitGateway) : this(fitGateway, JvmStringsXmlResolver)

    private val _uiState = MutableStateFlow(FitReportUiState())
    val uiState: StateFlow<FitReportUiState> = _uiState.asStateFlow()

    fun loadReportForProduct(productId: String, preferredSizeScheme: String = "auto") {
        if (productId.isBlank()) {
            _uiState.update {
                it.copy(
                    errorMessage = strings.get(R.string.fit_err_invalid_product_id),
                    errorRequestId = null,
                )
            }
            return
        }
        viewModelScope.launch {
            _uiState.update {
                it.copy(
                    isLoading = true,
                    needsBodyMeasurements = false,
                    errorMessage = null,
                    errorRequestId = null,
                    feedbackMessage = null,
                )
            }
            when (val result = fitGateway.createOrGetFitReport(productId, preferredSizeScheme)) {
                is ApiResult.Success -> _uiState.update {
                    it.copy(
                        isLoading = false,
                        report = result.data,
                        selectedSize = result.data.recommendedSize,
                        needsBodyMeasurements = false,
                        errorMessage = null,
                        errorRequestId = null,
                    )
                }
                is ApiResult.Failure -> {
                    val missingBody = result.error.code == "MISSING_BODY_MEASUREMENTS"
                    _uiState.update {
                        it.copy(
                            isLoading = false,
                            needsBodyMeasurements = missingBody,
                            errorMessage = result.error.message,
                            errorRequestId = result.error.requestId,
                        )
                    }
                }
            }
        }
    }

    fun consumeMissingMeasurementsNavigation() {
        _uiState.update { it.copy(needsBodyMeasurements = false) }
    }

    fun selectSize(size: String) {
        _uiState.update { state ->
            if (state.report == null) state else state.copy(selectedSize = size)
        }
    }

    fun updateFeedbackNote(note: String) {
        _uiState.update { it.copy(feedbackNote = note.take(200)) }
    }

    fun submitFeedback(fitFeedback: String) {
        val reportId = _uiState.value.report?.reportId ?: return
        val note = _uiState.value.feedbackNote.trim().takeIf { it.isNotEmpty() }
        viewModelScope.launch {
            _uiState.update { it.copy(isSubmittingFeedback = true, feedbackMessage = null) }
            when (val result = fitGateway.submitFitFeedback(reportId, fitFeedback, note)) {
                is ApiResult.Success -> _uiState.update {
                    it.copy(
                        isSubmittingFeedback = false,
                        submittedFeedback = result.data.fitFeedback,
                        feedbackMessage = strings.get(R.string.fit_msg_feedback_saved),
                    )
                }
                is ApiResult.Failure -> _uiState.update {
                    it.copy(
                        isSubmittingFeedback = false,
                        feedbackMessage = result.error.message,
                    )
                }
            }
        }
    }
}
