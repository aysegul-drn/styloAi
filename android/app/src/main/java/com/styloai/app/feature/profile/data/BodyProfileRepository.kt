package com.styloai.app.feature.profile.data

import com.styloai.app.R
import com.styloai.app.core.localization.JvmStringsXmlResolver
import com.styloai.app.core.localization.StringResolver
import com.styloai.app.core.network.ApiError
import com.styloai.app.core.network.ApiResult
import com.styloai.app.core.network.ExecuteApiCallUseCase
import javax.inject.Inject
import javax.inject.Singleton
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.toRequestBody
import retrofit2.HttpException

interface BodyProfileGateway {
    suspend fun getBodyProfile(): ApiResult<BodyProfileResponseDto>
    suspend fun upsertBodyProfile(
        request: BodyProfileUpsertRequestDto,
    ): ApiResult<BodyProfileResponseDto>

    suspend fun getBodyPhotoStatus(): ApiResult<BodyPhotoStatusResponseDto>
    suspend fun uploadBodyPhoto(
        imageBytes: ByteArray,
        mimeType: String,
        fileName: String,
    ): ApiResult<BodyPhotoStatusResponseDto>

    suspend fun deleteBodyPhoto(): ApiResult<Unit>
}

@Singleton
class BodyProfileRepository @Inject constructor(
    private val apiService: BodyProfileApiService,
    private val executeApiCall: ExecuteApiCallUseCase,
    private val strings: StringResolver,
) : BodyProfileGateway {

    constructor(
        apiService: BodyProfileApiService,
        executeApiCall: ExecuteApiCallUseCase,
    ) : this(apiService, executeApiCall, JvmStringsXmlResolver)

    override suspend fun getBodyProfile(): ApiResult<BodyProfileResponseDto> =
        executeApiCall { apiService.getBodyProfile() }

    override suspend fun upsertBodyProfile(
        request: BodyProfileUpsertRequestDto,
    ): ApiResult<BodyProfileResponseDto> =
        executeApiCall { apiService.upsertBodyProfile(request) }

    override suspend fun getBodyPhotoStatus(): ApiResult<BodyPhotoStatusResponseDto> =
        executeApiCall { apiService.getBodyPhotoStatus() }

    override suspend fun uploadBodyPhoto(
        imageBytes: ByteArray,
        mimeType: String,
        fileName: String,
    ): ApiResult<BodyPhotoStatusResponseDto> {
        if (imageBytes.isEmpty()) {
            return ApiResult.Failure(
                ApiError(
                    code = "EMPTY_PHOTO_FILE",
                    message = strings.get(R.string.photo_err_empty_file),
                    requestId = null,
                    httpStatus = 400,
                ),
            )
        }
        if (imageBytes.size > MAX_UPLOAD_BYTES) {
            return ApiResult.Failure(
                ApiError(
                    code = "PHOTO_TOO_LARGE",
                    message = strings.get(R.string.photo_err_max_10mb),
                    requestId = null,
                    httpStatus = 413,
                ),
            )
        }
        return executeApiCall {
            val mediaType = mimeType.toMediaTypeOrNull() ?: "image/jpeg".toMediaTypeOrNull()
            val body = imageBytes.toRequestBody(mediaType)
            val part = MultipartBody.Part.createFormData("file", fileName, body)
            apiService.uploadBodyPhoto(part)
        }
    }

    override suspend fun deleteBodyPhoto(): ApiResult<Unit> = executeApiCall {
        val response = apiService.deleteBodyPhoto()
        if (!response.isSuccessful) {
            throw HttpException(response)
        }
        Unit
    }

    companion object {
        const val MAX_UPLOAD_BYTES: Int = 10 * 1024 * 1024
    }
}
