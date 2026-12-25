package com.styloai.app.core.telemetry

import java.time.Instant
import java.util.UUID
import java.util.concurrent.CopyOnWriteArrayList

/**
 * Strips all PII (e-mail addresses, phone numbers, URL query parameters/presigned signatures,
 * Bearer/JWT tokens, and private storage user/job path IDs) before crash/error telemetry leaves
 * the client (F12-8).
 */
object PiiSanitizer {

    private val jwtRegex =
        Regex("""eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}""")

    private val bearerRegex =
        Regex("""(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{8,}""")

    // URL with query parameters or sensitive private object paths
    private val urlRegex =
        Regex("""https?://[^\s"'<>]+""")

    private val emailRegex =
        Regex("""[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}""")

    // Turkish (+90 5xx..., 05xx...) and international E.164 / grouped phone patterns
    private val phoneRegex =
        Regex("""(?<!\w)(?:\+90|0090|0)\s*5\d{2}[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}(?!\w)|(?<!\w)\+\d{1,3}[\s.-]?\(?\d{2,4}\)?[\s.-]?\d{3,4}[\s.-]?\d{2,4}(?!\w)""")

    private val sensitiveStoragePathRegex =
        Regex("""/(u|tryon)/([A-Za-z0-9_-]{4,})/([A-Za-z0-9_.-]+)""")

    fun scrub(raw: String?): String {
        if (raw.isNullOrEmpty()) return ""
        var text = raw
        text = bearerRegex.replace(text, "Bearer [REDACTED_TOKEN]")
        text = jwtRegex.replace(text, "[REDACTED_JWT]")
        text = urlRegex.replace(text) { match -> sanitizeUrl(match.value) }
        text = emailRegex.replace(text, "[REDACTED_EMAIL]")
        text = phoneRegex.replace(text, "[REDACTED_PHONE]")
        text = sensitiveStoragePathRegex.replace(text, "/$1/[REDACTED_ID]/[REDACTED_OBJECT]")
        return text
    }

    fun sanitizeUrl(rawUrl: String): String {
        val trailingPunct = rawUrl.takeLastWhile { it == ',' || it == '.' || it == ')' || it == ';' }
        val cleanUrl = if (trailingPunct.isEmpty()) rawUrl else rawUrl.dropLast(trailingPunct.length)
        val withoutFragment = cleanUrl.substringBefore('#')
        val hasQuery = '?' in withoutFragment
        val basePart = withoutFragment.substringBefore('?')
        val maskedPath = sensitiveStoragePathRegex.replace(
            basePart,
            "/$1/[REDACTED_ID]/[REDACTED_OBJECT]",
        )
        val rebuilt = if (hasQuery) "$maskedPath?[REDACTED_QUERY]" else maskedPath
        return rebuilt + trailingPunct
    }

    fun sanitizeMap(raw: Map<String, String>): Map<String, String> =
        raw.entries.associate { (k, v) ->
            val lowerKey = k.lowercase()
            val safeVal = if (
                "email" in lowerKey ||
                "phone" in lowerKey ||
                "token" in lowerKey ||
                "password" in lowerKey ||
                "authorization" in lowerKey ||
                "cookie" in lowerKey
            ) {
                "[REDACTED_FIELD]"
            } else {
                scrub(v)
            }
            k to safeVal
        }
}

data class SanitizedStackFrame(
    val className: String,
    val methodName: String,
    val fileName: String?,
    val lineNumber: Int,
)

data class SanitizedCrashEvent(
    val eventId: String,
    val timestampIso: String,
    val exceptionType: String,
    val sanitizedMessage: String,
    val causeChain: List<String>,
    val topFrames: List<SanitizedStackFrame>,
    val breadcrumbs: List<String>,
    val tags: Map<String, String>,
    val isFatal: Boolean,
)

fun interface CrashTransport {
    fun send(event: SanitizedCrashEvent)
}

/**
 * PII-free crash reporter compatible with Sentry / Crashlytics custom transports (F12-8).
 * Ensures every exception message, cause chain, breadcrumb, and tag passes through [PiiSanitizer]
 * before leaving the process.
 */
class PiiScrubbingCrashReporter(
    private val transport: CrashTransport = CrashTransport { },
    private val maxBreadcrumbs: Int = 25,
) {
    private val breadcrumbs = CopyOnWriteArrayList<String>()

    fun addBreadcrumb(category: String, message: String) {
        val scrubbed = "${PiiSanitizer.scrub(category)}: ${PiiSanitizer.scrub(message)}"
        breadcrumbs.add(scrubbed)
        while (breadcrumbs.size > maxBreadcrumbs) {
            breadcrumbs.removeAt(0)
        }
    }

    fun buildSanitizedEvent(
        throwable: Throwable,
        tags: Map<String, String> = emptyMap(),
        isFatal: Boolean = false,
    ): SanitizedCrashEvent {
        val causes = mutableListOf<String>()
        var cursor: Throwable? = throwable.cause
        var depth = 0
        while (cursor != null && depth < 5) {
            val type = cursor.javaClass.name
            val msg = PiiSanitizer.scrub(cursor.message)
            causes += if (msg.isBlank()) type else "$type: $msg"
            cursor = cursor.cause
            depth += 1
        }

        val frames = throwable.stackTrace.take(30).map { frame ->
            SanitizedStackFrame(
                className = frame.className,
                methodName = frame.methodName,
                fileName = frame.fileName,
                lineNumber = frame.lineNumber,
            )
        }

        return SanitizedCrashEvent(
            eventId = UUID.randomUUID().toString().replace("-", ""),
            timestampIso = Instant.now().toString(),
            exceptionType = throwable.javaClass.name,
            sanitizedMessage = PiiSanitizer.scrub(throwable.message),
            causeChain = causes,
            topFrames = frames,
            breadcrumbs = breadcrumbs.toList(),
            tags = PiiSanitizer.sanitizeMap(tags),
            isFatal = isFatal,
        )
    }

    fun recordException(
        throwable: Throwable,
        tags: Map<String, String> = emptyMap(),
        isFatal: Boolean = false,
    ): SanitizedCrashEvent {
        val sanitized = buildSanitizedEvent(throwable = throwable, tags = tags, isFatal = isFatal)
        runCatching { transport.send(sanitized) }
        return sanitized
    }

    fun installUncaughtExceptionHandler() {
        val previous = Thread.getDefaultUncaughtExceptionHandler()
        if (previous is ScrubbingUncaughtHandler) return
        Thread.setDefaultUncaughtExceptionHandler(
            ScrubbingUncaughtHandler(reporter = this, delegate = previous),
        )
    }

    private class ScrubbingUncaughtHandler(
        private val reporter: PiiScrubbingCrashReporter,
        private val delegate: Thread.UncaughtExceptionHandler?,
    ) : Thread.UncaughtExceptionHandler {
        override fun uncaughtException(thread: Thread, throwable: Throwable) {
            runCatching {
                val scrubbedMessage = PiiSanitizer.scrub(throwable.message)
                reporter.recordException(
                    throwable = throwable,
                    tags = mapOf("thread" to thread.name),
                    isFatal = true,
                )
                // Forward a sanitized wrapper to the platform handler so local logcat never dumps raw PII
                val safeThrowable = SanitizedFatalException(
                    typeName = throwable.javaClass.name,
                    sanitizedMessage = scrubbedMessage,
                    originalStack = throwable.stackTrace,
                )
                delegate?.uncaughtException(thread, safeThrowable)
            }.onFailure {
                delegate?.uncaughtException(thread, RuntimeException("Fatal error (sanitized)"))
            }
        }
    }

    internal class SanitizedFatalException(
        typeName: String,
        sanitizedMessage: String,
        originalStack: Array<StackTraceElement>,
    ) : RuntimeException(if (sanitizedMessage.isBlank()) typeName else "$typeName: $sanitizedMessage") {
        init {
            stackTrace = originalStack
        }
    }
}
