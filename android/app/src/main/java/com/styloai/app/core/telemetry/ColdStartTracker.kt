package com.styloai.app.core.telemetry

import android.os.SystemClock
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicLong

/**
 * Tracks cold-start elapsed duration from Application process creation to first drawn frame (F12-6).
 * Zero user or device PII is recorded.
 */
object ColdStartTracker {
    private val processStartElapsedMs = AtomicLong(-1L)
    private val firstFrameElapsedMs = AtomicLong(-1L)
    private val firstFrameRecorded = AtomicBoolean(false)

    fun markProcessStart(nowElapsedMs: Long = SystemClock.elapsedRealtime()) {
        processStartElapsedMs.compareAndSet(-1L, nowElapsedMs)
    }

    /**
     * Marks the first rendered frame once per process lifetime and returns the cold-start duration
     * in milliseconds (or null if already recorded or process start was not marked).
     */
    fun markFirstFrameDrawn(nowElapsedMs: Long = SystemClock.elapsedRealtime()): Long? {
        val start = processStartElapsedMs.get()
        if (start < 0L) return null
        if (!firstFrameRecorded.compareAndSet(false, true)) return null
        val safeEnd = nowElapsedMs.coerceAtLeast(start)
        firstFrameElapsedMs.set(safeEnd)
        return safeEnd - start
    }

    val lastColdStartDurationMs: Long?
        get() {
            val start = processStartElapsedMs.get()
            val end = firstFrameElapsedMs.get()
            return if (start >= 0L && end >= start) end - start else null
        }

    internal fun resetForTesting() {
        processStartElapsedMs.set(-1L)
        firstFrameElapsedMs.set(-1L)
        firstFrameRecorded.set(false)
    }
}
