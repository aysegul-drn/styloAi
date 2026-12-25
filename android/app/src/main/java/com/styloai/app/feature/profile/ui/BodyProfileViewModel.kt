package com.styloai.app.feature.profile.ui

import androidx.annotation.StringRes
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.styloai.app.R
import com.styloai.app.core.localization.JvmStringsXmlResolver
import com.styloai.app.core.localization.StringResolver
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.profile.data.BodyPhotoStatusResponseDto
import com.styloai.app.feature.profile.data.BodyProfileGateway
import com.styloai.app.feature.profile.data.BodyProfileResponseDto
import com.styloai.app.feature.profile.domain.FullProfileValidationResult
import com.styloai.app.feature.profile.domain.LengthUnit
import com.styloai.app.feature.profile.domain.MeasurementFormInputs
import com.styloai.app.feature.profile.domain.MeasurementGuidePoint
import com.styloai.app.feature.profile.domain.StepValidationResult
import com.styloai.app.feature.profile.domain.ValidateAndConvertMeasurementsUseCase
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

enum class PhotoLifecycleBadge(@StringRes val labelRes: Int) {
    NONE(R.string.photo_badge_none),
    PREVIEW_PENDING(R.string.photo_badge_preview_pending),
    UPLOADING(R.string.photo_badge_uploading),
    READY(R.string.photo_badge_ready),
    CONSENT_REQUIRED(R.string.photo_badge_consent_required),
}

data class PendingPhotoSelection(
    val bytes: ByteArray,
    val mimeType: String,
    val fileName: String,
) {
    override fun equals(other: Any?): Boolean {
        if (this === other) return true
        if (other !is PendingPhotoSelection) return false
        return mimeType == other.mimeType &&
            fileName == other.fileName &&
            bytes.size == other.bytes.size
    }

    override fun hashCode(): Int {
        var result = bytes.size
        result = 31 * result + mimeType.hashCode()
        result = 31 * result + fileName.hashCode()
        return result
    }
}

data class BodyProfileUiState(
    val currentStep: Int = 0,
    val totalSteps: Int = 3,
    val form: MeasurementFormInputs = MeasurementFormInputs(),
    val focusedPoint: MeasurementGuidePoint = MeasurementGuidePoint.HEIGHT,
    val fieldErrors: Map<String, String> = emptyMap(),
    val savedProfile: BodyProfileResponseDto? = null,
    val photoStatus: BodyPhotoStatusResponseDto? = null,
    val photoBadge: PhotoLifecycleBadge = PhotoLifecycleBadge.NONE,
    val pendingPhoto: PendingPhotoSelection? = null,
    val isCameraGuideOpen: Boolean = false,
    val isLoading: Boolean = false,
    val statusMessage: String? = null,
    val errorMessage: String? = null,
    val errorRequestId: String? = null,
)

@HiltViewModel
class BodyProfileViewModel @Inject constructor(
    private val gateway: BodyProfileGateway,
    private val validator: ValidateAndConvertMeasurementsUseCase,
    private val strings: StringResolver,
) : ViewModel() {

    constructor(
        gateway: BodyProfileGateway,
        validator: ValidateAndConvertMeasurementsUseCase,
    ) : this(gateway, validator, JvmStringsXmlResolver)

    private val _uiState = MutableStateFlow(BodyProfileUiState())
    val uiState: StateFlow<BodyProfileUiState> = _uiState.asStateFlow()

    fun loadInitialData() {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, errorMessage = null, errorRequestId = null) }
            val profileResult = gateway.getBodyProfile()
            val photoResult = gateway.getBodyPhotoStatus()

            _uiState.update { state ->
                var next = state.copy(isLoading = false)
                if (profileResult is ApiResult.Success) {
                    val dto = profileResult.data
                    val unit = LengthUnit.fromWire(dto.units)
                    next = next.copy(
                        savedProfile = dto,
                        form = MeasurementFormInputs(
                            unit = unit,
                            heightInput = validator.fromCanonicalCm(unit, dto.heightCm),
                            weightKgInput = validator.fromCanonicalCm(LengthUnit.CM, dto.weightKg),
                            chestInput = validator.fromCanonicalCm(unit, dto.chestCm),
                            waistInput = validator.fromCanonicalCm(unit, dto.waistCm),
                            hipInput = validator.fromCanonicalCm(unit, dto.hipCm),
                            shoulderInput = validator.fromCanonicalCm(unit, dto.shoulderCm),
                            inseamInput = validator.fromCanonicalCm(unit, dto.inseamCm),
                        ),
                    )
                } else if (profileResult is ApiResult.Failure) {
                    val err = profileResult.error
                    if (err.httpStatus != 404 && err.code != "BODY_PROFILE_NOT_FOUND") {
                        next = next.copy(
                            errorMessage = err.message,
                            errorRequestId = err.requestId,
                        )
                    }
                }

                if (photoResult is ApiResult.Success) {
                    next = next.copy(
                        photoStatus = photoResult.data,
                        photoBadge = mapDtoToBadge(photoResult.data),
                    )
                }
                next
            }
        }
    }

    fun selectUnit(targetUnit: LengthUnit) {
        _uiState.update { state ->
            state.copy(
                form = validator.convertFormUnit(state.form, targetUnit),
                fieldErrors = emptyMap(),
                errorMessage = null,
                errorRequestId = null,
            )
        }
    }

    fun focusGuidePoint(point: MeasurementGuidePoint) {
        _uiState.update { it.copy(focusedPoint = point) }
    }

    fun updateForm(transform: (MeasurementFormInputs) -> MeasurementFormInputs) {
        _uiState.update { state ->
            state.copy(
                form = transform(state.form),
                fieldErrors = emptyMap(),
                errorMessage = null,
                errorRequestId = null,
                statusMessage = null,
            )
        }
    }

    fun nextStep() {
        val current = _uiState.value
        when (val check = validator.validateStep(current.currentStep, current.form)) {
            is StepValidationResult.Invalid -> {
                _uiState.update { it.copy(fieldErrors = check.fieldErrors) }
            }
            is StepValidationResult.Valid -> {
                val targetStep = (current.currentStep + 1).coerceAtMost(current.totalSteps - 1)
                _uiState.update {
                    it.copy(
                        currentStep = targetStep,
                        focusedPoint = defaultGuidePointForStep(targetStep),
                        fieldErrors = emptyMap(),
                    )
                }
            }
        }
    }

    fun previousStep() {
        _uiState.update { state ->
            val targetStep = (state.currentStep - 1).coerceAtLeast(0)
            state.copy(
                currentStep = targetStep,
                focusedPoint = defaultGuidePointForStep(targetStep),
                fieldErrors = emptyMap(),
            )
        }
    }

    fun submitMeasurements() {
        val current = _uiState.value
        when (val validation = validator.validateAllAndBuildRequest(current.form)) {
            is FullProfileValidationResult.Invalid -> {
                _uiState.update { it.copy(fieldErrors = validation.fieldErrors) }
            }
            is FullProfileValidationResult.Valid -> {
                viewModelScope.launch {
                    _uiState.update {
                        it.copy(
                            isLoading = true,
                            fieldErrors = emptyMap(),
                            errorMessage = null,
                            errorRequestId = null,
                            statusMessage = null,
                        )
                    }
                    when (val result = gateway.upsertBodyProfile(validation.payload)) {
                        is ApiResult.Success -> {
                            _uiState.update {
                                it.copy(
                                    isLoading = false,
                                    savedProfile = result.data,
                                    statusMessage = strings.get(
                                        R.string.profile_msg_saved,
                                        result.data.bodyShapeLabelTr,
                                    ),
                                )
                            }
                        }
                        is ApiResult.Failure -> {
                            _uiState.update {
                                it.copy(
                                    isLoading = false,
                                    errorMessage = result.error.message,
                                    errorRequestId = result.error.requestId,
                                )
                            }
                        }
                    }
                }
            }
        }
    }

    fun setCameraGuideOpen(open: Boolean) {
        _uiState.update { it.copy(isCameraGuideOpen = open, errorMessage = null, errorRequestId = null) }
    }

    fun stagePhotoForPreview(bytes: ByteArray, mimeType: String, fileName: String) {
        _uiState.update {
            it.copy(
                pendingPhoto = PendingPhotoSelection(bytes, mimeType, fileName),
                photoBadge = PhotoLifecycleBadge.PREVIEW_PENDING,
                isCameraGuideOpen = false,
                errorMessage = null,
                errorRequestId = null,
                statusMessage = null,
            )
        }
    }

    fun cancelPendingPhoto() {
        _uiState.update { state ->
            state.copy(
                pendingPhoto = null,
                photoBadge = mapDtoToBadge(state.photoStatus),
                errorMessage = null,
                errorRequestId = null,
            )
        }
    }

    fun confirmAndUploadPendingPhoto() {
        val pending = _uiState.value.pendingPhoto ?: return
        viewModelScope.launch {
            _uiState.update {
                it.copy(
                    isLoading = true,
                    photoBadge = PhotoLifecycleBadge.UPLOADING,
                    errorMessage = null,
                    errorRequestId = null,
                    statusMessage = null,
                )
            }
            when (
                val result = gateway.uploadBodyPhoto(
                    imageBytes = pending.bytes,
                    mimeType = pending.mimeType,
                    fileName = pending.fileName,
                )
            ) {
                is ApiResult.Success -> {
                    _uiState.update {
                        it.copy(
                            isLoading = false,
                            pendingPhoto = null,
                            photoStatus = result.data,
                            photoBadge = mapDtoToBadge(result.data),
                            statusMessage = strings.get(R.string.photo_msg_uploaded_encrypted),
                        )
                    }
                }
                is ApiResult.Failure -> {
                    _uiState.update { state ->
                        val fallbackBadge = if (
                            result.error.httpStatus == 403 ||
                            result.error.code == "PHOTO_CONSENT_REQUIRED"
                        ) {
                            PhotoLifecycleBadge.CONSENT_REQUIRED
                        } else {
                            PhotoLifecycleBadge.PREVIEW_PENDING
                        }
                        state.copy(
                            isLoading = false,
                            photoBadge = fallbackBadge,
                            errorMessage = result.error.message,
                            errorRequestId = result.error.requestId,
                        )
                    }
                }
            }
        }
    }

    fun deleteCurrentPhoto() {
        viewModelScope.launch {
            _uiState.update {
                it.copy(isLoading = true, errorMessage = null, errorRequestId = null, statusMessage = null)
            }
            when (val result = gateway.deleteBodyPhoto()) {
                is ApiResult.Success -> {
                    _uiState.update {
                        it.copy(
                            isLoading = false,
                            pendingPhoto = null,
                            photoStatus = BodyPhotoStatusResponseDto(hasPhoto = false, status = "none"),
                            photoBadge = PhotoLifecycleBadge.NONE,
                            statusMessage = strings.get(R.string.photo_msg_deleted_with_derivatives),
                        )
                    }
                }
                is ApiResult.Failure -> {
                    _uiState.update {
                        it.copy(
                            isLoading = false,
                            errorMessage = result.error.message,
                            errorRequestId = result.error.requestId,
                        )
                    }
                }
            }
        }
    }

    private fun defaultGuidePointForStep(step: Int): MeasurementGuidePoint = when (step) {
        0 -> MeasurementGuidePoint.HEIGHT
        1 -> MeasurementGuidePoint.CHEST
        else -> MeasurementGuidePoint.HIP
    }

    private fun mapDtoToBadge(dto: BodyPhotoStatusResponseDto?): PhotoLifecycleBadge =
        when (dto?.status) {
            "ready" -> PhotoLifecycleBadge.READY
            "consent_required" -> PhotoLifecycleBadge.CONSENT_REQUIRED
            else -> PhotoLifecycleBadge.NONE
        }
}
