package com.styloai.app.feature.tryon.background

import android.content.Context
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.Data
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.tryon.data.TryOnGateway
import com.styloai.app.feature.tryon.data.TryOnStates
import dagger.hilt.EntryPoint
import dagger.hilt.InstallIn
import dagger.hilt.android.EntryPointAccessors
import dagger.hilt.components.SingletonComponent
import kotlinx.coroutines.delay

@EntryPoint
@InstallIn(SingletonComponent::class)
interface TryOnWorkerEntryPoint {
    fun tryOnGateway(): TryOnGateway
}

class TryOnBackgroundWorker(
    appContext: Context,
    workerParams: WorkerParameters,
) : CoroutineWorker(appContext, workerParams) {

    override suspend fun doWork(): Result {
        val jobId = inputData.getString(KEY_JOB_ID).orEmpty()
        val productId = inputData.getString(KEY_PRODUCT_ID).orEmpty()
        if (jobId.isBlank()) return Result.failure()

        val entryPoint = EntryPointAccessors.fromApplication(
            applicationContext,
            TryOnWorkerEntryPoint::class.java,
        )
        val gateway = entryPoint.tryOnGateway()

        var delayMs = INITIAL_POLL_MS
        repeat(MAX_POLL_COUNT) {
            if (isStopped) return Result.success()
            when (val res = gateway.getTryOnJob(jobId)) {
                is ApiResult.Success -> {
                    val status = res.data.status
                    if (TryOnStates.isTerminal(status)) {
                        TryOnNotificationHelper.showJobFinishedNotification(
                            context = applicationContext,
                            jobId = jobId,
                            productId = productId,
                            status = status,
                        )
                        return Result.success()
                    }
                    delayMs = (delayMs * 3 / 2).coerceAtMost(MAX_POLL_MS)
                }
                is ApiResult.Failure -> {
                    delayMs = (delayMs * 2).coerceAtMost(MAX_POLL_MS)
                }
            }
            delay(delayMs)
        }
        return Result.retry()
    }

    companion object {
        const val KEY_JOB_ID = "job_id"
        const val KEY_PRODUCT_ID = "product_id"
        private const val INITIAL_POLL_MS = 2_000L
        private const val MAX_POLL_MS = 10_000L
        private const val MAX_POLL_COUNT = 30

        fun enqueue(context: Context, jobId: String, productId: String) {
            val data = Data.Builder()
                .putString(KEY_JOB_ID, jobId)
                .putString(KEY_PRODUCT_ID, productId)
                .build()
            val constraints = Constraints.Builder()
                .setRequiredNetworkType(NetworkType.CONNECTED)
                .build()
            val request = OneTimeWorkRequestBuilder<TryOnBackgroundWorker>()
                .setInputData(data)
                .setConstraints(constraints)
                .build()
            WorkManager.getInstance(context).enqueueUniqueWork(
                "tryon_poll_$jobId",
                ExistingWorkPolicy.REPLACE,
                request,
            )
        }
    }
}
