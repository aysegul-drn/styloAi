package com.styloai.app.feature.tryon.data

import com.styloai.app.R
import com.styloai.app.core.localization.JvmStringsXmlResolver
import com.styloai.app.core.localization.StringResolver
import com.styloai.app.core.network.ApiResult
import com.styloai.app.core.network.ExecuteApiCallUseCase
import java.util.UUID
import javax.inject.Inject
import javax.inject.Singleton
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow
import retrofit2.HttpException
import retrofit2.Response

sealed interface TryOnJobUpdate {
    data class StageChanged(
        val jobId: String,
        val status: String,
        val stage: String,
        val resultPresignedUrl: String? = null,
        val expiresInSeconds: Int? = null,
        val errorCode: String? = null,
        val fromPolling: Boolean = false,
    ) : TryOnJobUpdate

    data class Snapshot(val job: TryOnJobResponseDto) : TryOnJobUpdate
    data class ConnectionWarning(val messageTr: String) : TryOnJobUpdate
}

interface TryOnGateway {
    suspend fun createTryOnJob(
        productId: String,
        bodyPhotoId: String? = null,
        garmentObjectKey: String? = null,
        idempotencyKey: String = UUID.randomUUID().toString(),
    ): ApiResult<TryOnJobResponseDto>

    suspend fun getTryOnJob(jobId: String): ApiResult<TryOnJobResponseDto>

    suspend fun cancelTryOnJob(jobId: String): ApiResult<TryOnJobResponseDto>

    suspend fun reportTryOnJob(
        jobId: String,
        reason: TryOnReportReason,
        description: String? = null,
    ): ApiResult<TryOnReportResponseDto>

    fun observeJobProgress(jobId: String): Flow<TryOnJobUpdate>
}

@Singleton
class TryOnRepository @Inject constructor(
    private val api: TryOnApiService,
    private val sseClient: TryOnSseClient,
    private val executeApiCall: ExecuteApiCallUseCase,
    private val strings: StringResolver,
) : TryOnGateway {

    constructor(
        api: TryOnApiService,
        sseClient: TryOnSseClient,
        executeApiCall: ExecuteApiCallUseCase,
    ) : this(api, sseClient, executeApiCall, JvmStringsXmlResolver)

    override suspend fun createTryOnJob(
        productId: String,
        bodyPhotoId: String?,
        garmentObjectKey: String?,
        idempotencyKey: String,
    ): ApiResult<TryOnJobResponseDto> = executeApiCall {
        val response = api.createTryOnJob(
            idempotencyKey = idempotencyKey,
            request = TryOnCreateRequestDto(
                productId = productId,
                bodyPhotoId = bodyPhotoId,
                garmentObjectKey = garmentObjectKey,
            ),
        )
        unwrapResponse(response)
    }

    override suspend fun getTryOnJob(jobId: String): ApiResult<TryOnJobResponseDto> =
        executeApiCall { unwrapResponse(api.getTryOnJob(jobId)) }

    override suspend fun cancelTryOnJob(jobId: String): ApiResult<TryOnJobResponseDto> =
        executeApiCall { unwrapResponse(api.cancelTryOnJob(jobId)) }

    override suspend fun reportTryOnJob(
        jobId: String,
        reason: TryOnReportReason,
        description: String?,
    ): ApiResult<TryOnReportResponseDto> = executeApiCall {
        val response = api.reportTryOnJob(
            jobId = jobId,
            request = TryOnReportRequestDto(
                reason = reason.apiValue,
                description = description?.trim()?.takeIf { it.isNotEmpty() },
            ),
        )
        unwrapResponse(response)
    }

    override fun observeJobProgress(jobId: String): Flow<TryOnJobUpdate> = flow {
        var reachedTerminal = false
        var needsPollingFallback = false

        sseClient.streamJobEvents(jobId).collect { streamEvent ->
            when (streamEvent) {
                is TryOnStreamEvent.Progress -> {
                    val ev = streamEvent.event
                    emit(
                        TryOnJobUpdate.StageChanged(
                            jobId = ev.jobId,
                            status = ev.status,
                            stage = ev.stage,
                            resultPresignedUrl = ev.resultPresignedUrl,
                            expiresInSeconds = ev.expiresInSeconds,
                            errorCode = ev.errorCode,
                            fromPolling = false,
                        ),
                    )
                    if (TryOnStates.isTerminal(ev.status)) {
                        reachedTerminal = true
                    }
                }
                is TryOnStreamEvent.StreamError -> {
                    needsPollingFallback = true
                }
                TryOnStreamEvent.Completed -> {
                    if (!reachedTerminal) {
                        needsPollingFallback = true
                    }
                }
            }
        }

        if (needsPollingFallback && !reachedTerminal) {
            emit(
                TryOnJobUpdate.ConnectionWarning(
                    strings.get(R.string.tryon_connection_polling_fallback),
                ),
            )
            var backoffMs = INITIAL_POLL_DELAY_MS
            repeat(MAX_POLL_ATTEMPTS) {
                when (val result = getTryOnJob(jobId)) {
                    is ApiResult.Success -> {
                        val job = result.data
                        emit(TryOnJobUpdate.Snapshot(job))
                        if (TryOnStates.isTerminal(job.status)) {
                            return@flow
                        }
                        backoffMs = (backoffMs * 3 / 2).coerceAtMost(MAX_POLL_DELAY_MS)
                    }
                    is ApiResult.Failure -> {
                        backoffMs = (backoffMs * 2).coerceAtMost(MAX_POLL_DELAY_MS)
                    }
                }
                delay(backoffMs)
            }
        }
    }

    private fun <T> unwrapResponse(response: Response<T>): T {
        if (!response.isSuccessful) {
            throw HttpException(response)
        }
        return response.body() ?: throw HttpException(response)
    }

    companion object {
        private const val INITIAL_POLL_DELAY_MS = 1_500L
        private const val MAX_POLL_DELAY_MS = 8_000L
        private const val MAX_POLL_ATTEMPTS = 40
    }
}
