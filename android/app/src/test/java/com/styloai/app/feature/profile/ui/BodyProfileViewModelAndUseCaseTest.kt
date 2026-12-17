package com.styloai.app.feature.profile.ui

import com.styloai.app.core.network.ApiError
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.profile.data.BodyPhotoStatusResponseDto
import com.styloai.app.feature.profile.data.BodyProfileGateway
import com.styloai.app.feature.profile.data.BodyProfileResponseDto
import com.styloai.app.feature.profile.data.BodyProfileUpsertRequestDto
import com.styloai.app.feature.profile.domain.FullProfileValidationResult
import com.styloai.app.feature.profile.domain.LengthUnit
import com.styloai.app.feature.profile.domain.MeasurementFormInputs
import com.styloai.app.feature.profile.domain.MeasurementGuidePoint
import com.styloai.app.feature.profile.domain.ValidateAndConvertMeasurementsUseCase
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

private class FakeBodyProfileGateway : BodyProfileGateway {
    var storedProfile: BodyProfileResponseDto? = null
    var lastUpsertRequest: BodyProfileUpsertRequestDto? = null
    var photoStatus: BodyPhotoStatusResponseDto = BodyPhotoStatusResponseDto(
        hasPhoto = false,
        status = "none",
    )
    var failUploadWith403: Boolean = false
    var deleteCalled: Boolean = false

    override suspend fun getBodyProfile(): ApiResult<BodyProfileResponseDto> {
        val current = storedProfile
        return if (current != null) {
            ApiResult.Success(current)
        } else {
            ApiResult.Failure(
                ApiError.Http(
                    statusCode = 404,
                    code = "BODY_PROFILE_NOT_FOUND",
                    message = "Kayıtlı ölçü profili bulunamadı.",
                    requestId = "req_404",
                ),
            )
        }
    }

    override suspend fun upsertBodyProfile(
        request: BodyProfileUpsertRequestDto,
    ): ApiResult<BodyProfileResponseDto> {
        lastUpsertRequest = request
        val saved = BodyProfileResponseDto(
            userId = "u_1",
            heightCm = request.heightCm,
            weightKg = request.weightKg,
            chestCm = request.chestCm,
            waistCm = request.waistCm,
            hipCm = request.hipCm,
            shoulderCm = request.shoulderCm,
            inseamCm = request.inseamCm,
            bodyShapeType = "hourglass",
            bodyShapeLabelTr = "Kum Saati",
            units = request.units,
            updatedAt = "2026-12-17T11:30:00Z",
        )
        storedProfile = saved
        return ApiResult.Success(saved)
    }

    override suspend fun getBodyPhotoStatus(): ApiResult<BodyPhotoStatusResponseDto> =
        ApiResult.Success(photoStatus)

    override suspend fun uploadBodyPhoto(
        imageBytes: ByteArray,
        mimeType: String,
        fileName: String,
    ): ApiResult<BodyPhotoStatusResponseDto> {
        if (failUploadWith403) {
            return ApiResult.Failure(
                ApiError.Http(
                    statusCode = 403,
                    code = "PHOTO_CONSENT_REQUIRED",
                    message = "Tam boy fotoğraf yüklemek için KVKK açık rıza onayı gereklidir.",
                    requestId = "req_403",
                ),
            )
        }
        photoStatus = BodyPhotoStatusResponseDto(
            hasPhoto = true,
            status = "ready",
            objectKey = "u/u_1/abcd1234.webp",
            presignedUrl = "https://private.styloai.internal/styloai-private/u/u_1/abcd1234.webp?X-Amz-Expires=900",
            expiresInSeconds = 900,
            width = 683,
            height = 1024,
            updatedAt = "2026-12-17T11:31:00Z",
        )
        return ApiResult.Success(photoStatus)
    }

    override suspend fun deleteBodyPhoto(): ApiResult<Unit> {
        deleteCalled = true
        photoStatus = BodyPhotoStatusResponseDto(hasPhoto = false, status = "none")
        return ApiResult.Success(Unit)
    }
}

@OptIn(ExperimentalCoroutinesApi::class)
class BodyProfileViewModelAndUseCaseTest {

    private val testDispatcher = UnconfinedTestDispatcher()
    private val useCase = ValidateAndConvertMeasurementsUseCase()

    @Before
    fun setUp() {
        Dispatchers.setMain(testDispatcher)
    }

    @After
    fun tearDown() {
        Dispatchers.resetMain()
    }

    @Test
    fun `useCase converts cm and inch inputs and builds canonical centimeter payload`() {
        val cmForm = MeasurementFormInputs(
            unit = LengthUnit.CM,
            heightInput = "170",
            weightKgInput = "62",
            chestInput = "91.4",
            waistInput = "66",
            hipInput = "94",
            shoulderInput = "40.6",
            inseamInput = "",
        )

        val inchForm = useCase.convertFormUnit(cmForm, LengthUnit.INCH)
        assertEquals(LengthUnit.INCH, inchForm.unit)
        assertEquals("66.9", inchForm.heightInput)
        assertEquals("36", inchForm.chestInput)

        val validation = useCase.validateAllAndBuildRequest(inchForm)
        assertTrue(validation is FullProfileValidationResult.Valid)
        val dto = (validation as FullProfileValidationResult.Valid).payload
        assertEquals("in", dto.units)
        assertEquals(169.9, dto.heightCm, 0.2)
        assertEquals(91.4, dto.chestCm, 0.2)
        assertNull(dto.inseamCm)
    }

    @Test
    fun `viewModel enforces step validation advances guide points and saves body profile`() = runTest {
        val gateway = FakeBodyProfileGateway()
        val vm = BodyProfileViewModel(gateway, useCase)

        vm.loadInitialData()
        assertEquals(0, vm.uiState.value.currentStep)
        assertEquals(MeasurementGuidePoint.HEIGHT, vm.uiState.value.focusedPoint)

        // Invalid height (<120 cm) blocks advancing from Step 0
        vm.updateForm { it.copy(heightInput = "100", weightKgInput = "58") }
        vm.nextStep()
        assertEquals(0, vm.uiState.value.currentStep)
        assertNotNull(vm.uiState.value.fieldErrors["height"])

        // Valid Step 0 -> advances to Step 1 (CHEST guide point)
        vm.updateForm { it.copy(heightInput = "168", weightKgInput = "58") }
        vm.nextStep()
        assertEquals(1, vm.uiState.value.currentStep)
        assertEquals(MeasurementGuidePoint.CHEST, vm.uiState.value.focusedPoint)

        // Valid Step 1 -> advances to Step 2 (HIP guide point)
        vm.updateForm { it.copy(chestInput = "92", waistInput = "66", shoulderInput = "39") }
        vm.nextStep()
        assertEquals(2, vm.uiState.value.currentStep)
        assertEquals(MeasurementGuidePoint.HIP, vm.uiState.value.focusedPoint)

        // Toggle unit to inch on Step 2 and enter hip in inches (37 in = 94.0 cm)
        vm.selectUnit(LengthUnit.INCH)
        vm.updateForm { it.copy(hipInput = "37") }
        vm.submitMeasurements()

        assertNotNull(vm.uiState.value.savedProfile)
        assertEquals("Kum Saati", vm.uiState.value.savedProfile?.bodyShapeLabelTr)
        assertEquals("in", gateway.lastUpsertRequest?.units)
        assertEquals(94.0, gateway.lastUpsertRequest!!.hipCm, 0.2)
    }

    @Test
    fun `viewModel stages photo preview handles 403 consent and deletes photo`() = runTest {
        val gateway = FakeBodyProfileGateway()
        val vm = BodyProfileViewModel(gateway, useCase)

        vm.loadInitialData()
        assertEquals(PhotoLifecycleBadge.NONE, vm.uiState.value.photoBadge)

        val sampleBytes = ByteArray(128) { 1 }
        vm.stagePhotoForPreview(sampleBytes, "image/jpeg", "capture.jpg")
        assertEquals(PhotoLifecycleBadge.PREVIEW_PENDING, vm.uiState.value.photoBadge)
        assertNotNull(vm.uiState.value.pendingPhoto)

        // 403 missing consent transitions badge to CONSENT_REQUIRED
        gateway.failUploadWith403 = true
        vm.confirmAndUploadPendingPhoto()
        assertEquals(PhotoLifecycleBadge.CONSENT_REQUIRED, vm.uiState.value.photoBadge)
        assertNotNull(vm.uiState.value.errorMessage)

        // Grant consent & upload succeeds -> READY
        gateway.failUploadWith403 = false
        vm.confirmAndUploadPendingPhoto()
        assertEquals(PhotoLifecycleBadge.READY, vm.uiState.value.photoBadge)
        assertNull(vm.uiState.value.pendingPhoto)
        assertEquals(true, vm.uiState.value.photoStatus?.hasPhoto)

        // Delete clears photo state
        vm.deleteCurrentPhoto()
        assertTrue(gateway.deleteCalled)
        assertEquals(PhotoLifecycleBadge.NONE, vm.uiState.value.photoBadge)
        assertEquals(false, vm.uiState.value.photoStatus?.hasPhoto)
    }
}
