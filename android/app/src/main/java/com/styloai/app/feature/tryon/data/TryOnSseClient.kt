package com.styloai.app.feature.tryon.data

import com.squareup.moshi.Moshi
import com.styloai.app.BuildConfig
import java.io.IOException
import java.util.concurrent.TimeUnit
import javax.inject.Inject
import javax.inject.Singleton
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.isActive
import okhttp3.OkHttpClient
import okhttp3.Request

sealed interface TryOnStreamEvent {
    data class Progress(val event: TryOnProgressEventDto) : TryOnStreamEvent
    data class StreamError(val cause: Throwable) : TryOnStreamEvent
    data object Completed : TryOnStreamEvent
}

@Singleton
class TryOnSseClient @Inject constructor(
    okHttpClient: OkHttpClient,
    moshi: Moshi,
) {
    private val sseClient: OkHttpClient = okHttpClient.newBuilder()
        .readTimeout(0, TimeUnit.MILLISECONDS)
        .connectTimeout(15, TimeUnit.SECONDS)
        .retryOnConnectionFailure(true)
        .build()

    private val eventAdapter = moshi.adapter(TryOnProgressEventDto::class.java)

    fun streamJobEvents(jobId: String): Flow<TryOnStreamEvent> = flow {
        val baseUrl = BuildConfig.API_BASE_URL.trimEnd('/')
        val request = Request.Builder()
            .url("$baseUrl/api/v1/try-on/$jobId/events")
            .header("Accept", "text/event-stream")
            .header("Cache-Control", "no-cache")
            .build()

        val call = sseClient.newCall(request)
        try {
            call.execute().use { response ->
                if (!response.isSuccessful) {
                    emit(
                        TryOnStreamEvent.StreamError(
                            IOException("SSE stream failed: HTTP ${response.code}"),
                        ),
                    )
                    return@flow
                }
                val source = response.body?.source()
                if (source == null) {
                    emit(TryOnStreamEvent.StreamError(IOException("Empty SSE response body")))
                    return@flow
                }

                var currentEventName: String? = null
                val dataBuffer = StringBuilder()

                while (currentCoroutineContext().isActive && !source.exhausted()) {
                    val line = source.readUtf8Line() ?: break
                    when {
                        line.startsWith(":") -> Unit
                        line.startsWith("event:") -> {
                            currentEventName = line.removePrefix("event:").trim()
                        }
                        line.startsWith("data:") -> {
                            if (dataBuffer.isNotEmpty()) dataBuffer.append('\n')
                            dataBuffer.append(line.removePrefix("data:").trim())
                        }
                        line.isEmpty() -> {
                            val rawData = dataBuffer.toString()
                            val eventName = currentEventName
                            currentEventName = null
                            dataBuffer.clear()

                            if (rawData.isNotEmpty() && eventName != "ping") {
                                val parsed = runCatching {
                                    eventAdapter.fromJson(rawData)
                                }.getOrNull()
                                if (parsed != null) {
                                    emit(TryOnStreamEvent.Progress(parsed))
                                    if (TryOnStates.isTerminal(parsed.status)) {
                                        emit(TryOnStreamEvent.Completed)
                                        return@flow
                                    }
                                }
                            }
                        }
                    }
                }
                emit(TryOnStreamEvent.Completed)
            }
        } catch (t: Throwable) {
            if (currentCoroutineContext().isActive) {
                emit(TryOnStreamEvent.StreamError(t))
            }
        } finally {
            call.cancel()
        }
    }.flowOn(Dispatchers.IO)
}
