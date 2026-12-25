package com.styloai.app.ui.theme

import com.styloai.app.core.image.StyloImageCacheKeys
import com.styloai.app.core.localization.JvmStringsXmlResolver
import com.styloai.app.core.localization.StyloFormatters
import com.styloai.app.core.localization.WeightUnit
import com.styloai.app.core.network.ApiError
import com.styloai.app.core.network.ApiResult
import com.styloai.app.core.network.StaticConnectivityObserver
import com.styloai.app.core.telemetry.ColdStartTracker
import com.styloai.app.core.telemetry.PiiSanitizer
import com.styloai.app.core.telemetry.PiiScrubbingCrashReporter
import com.styloai.app.core.telemetry.SanitizedCrashEvent
import com.styloai.app.feature.auth.data.AuthGateway
import com.styloai.app.feature.auth.data.AuthTokenResponseDto
import com.styloai.app.feature.auth.data.ConsentInputDto
import com.styloai.app.feature.auth.data.ConsentItemDto
import com.styloai.app.feature.auth.data.UserProfileDto
import com.styloai.app.feature.profile.domain.LengthUnit
import com.styloai.app.feature.settings.ui.SettingsViewModel
import java.time.ZoneOffset
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

private class StubSettingsAuthGateway : AuthGateway {
    var failWithRequestId: String? = null
    override fun hasActiveSession(): Boolean = true
    override suspend fun register(
        firstName: String,
        lastName: String,
        email: String,
        phone: String?,
        password: String,
        birthYear: Int?,
        isAdultConfirmed: Boolean,
        consents: List<ConsentInputDto>,
    ): ApiResult<AuthTokenResponseDto> = error("unused")

    override suspend fun login(email: String, password: String): ApiResult<AuthTokenResponseDto> =
        error("unused")

    override suspend fun sendOtp(target: String, purpose: String): ApiResult<String> =
        error("unused")

    override suspend fun verifyOtp(target: String, code: String, purpose: String): ApiResult<String> =
        error("unused")

    override suspend fun forgotPassword(email: String): ApiResult<String> = error("unused")

    override suspend fun resetPassword(
        email: String,
        code: String,
        newPassword: String,
    ): ApiResult<String> = error("unused")

    override suspend fun getCurrentUser(): ApiResult<UserProfileDto> {
        val reqId = failWithRequestId
        if (reqId != null) {
            return ApiResult.Failure(
                ApiError(
                    code = "INTERNAL_ERROR",
                    message = "Sunucu geçici olarak yanıt veremiyor.",
                    requestId = reqId,
                    httpStatus = 503,
                ),
            )
        }
        return ApiResult.Success(
            UserProfileDto(
                id = "u_1",
                firstName = "Ayşe",
                lastName = "Yılmaz",
                email = "ayse@example.com",
                birthYear = 1998,
                isAdultConfirmed = true,
                phoneVerified = true,
            ),
        )
    }

    override suspend fun listConsents(): ApiResult<List<ConsentItemDto>> =
        ApiResult.Success(emptyList())

    override suspend fun updateConsent(type: String, granted: Boolean): ApiResult<ConsentItemDto> =
        error("unused")

    override suspend fun logout(): ApiResult<Unit> = ApiResult.Success(Unit)
    override suspend fun logoutAll(): ApiResult<Unit> = ApiResult.Success(Unit)
    override suspend fun deletePersonalData(): ApiResult<Unit> = ApiResult.Success(Unit)
    override suspend fun deleteAccount(): ApiResult<Unit> = ApiResult.Success(Unit)
}

@OptIn(ExperimentalCoroutinesApi::class)
class Phase12PolishAndPrivacyTest {

    private val testDispatcher = UnconfinedTestDispatcher()

    @Before
    fun setUp() {
        Dispatchers.setMain(testDispatcher)
        ColdStartTracker.resetForTesting()
    }

    @After
    fun tearDown() {
        Dispatchers.resetMain()
        ColdStartTracker.resetForTesting()
    }

    @Test
    fun `light and dark color schemes satisfy WCAG AA 4_5 to 1 contrast on all pairs`() {
        val light = StyloLightColorScheme
        val lightPairs = listOf(
            "light primary/onPrimary" to (light.onPrimary to light.primary),
            "light primary on background" to (light.primary to light.background),
            "light primaryContainer" to (light.onPrimaryContainer to light.primaryContainer),
            "light secondary/onSecondary" to (light.onSecondary to light.secondary),
            "light secondaryContainer" to (light.onSecondaryContainer to light.secondaryContainer),
            "light background" to (light.onBackground to light.background),
            "light surface" to (light.onSurface to light.surface),
            "light surfaceVariant" to (light.onSurfaceVariant to light.surfaceVariant),
            "light error" to (light.onError to light.error),
            "light errorContainer" to (light.onErrorContainer to light.errorContainer),
        )

        val dark = StyloDarkColorScheme
        val darkPairs = listOf(
            "dark primary/onPrimary" to (dark.onPrimary to dark.primary),
            "dark primary on surface" to (dark.primary to dark.surface),
            "dark primaryContainer" to (dark.onPrimaryContainer to dark.primaryContainer),
            "dark secondary/onSecondary" to (dark.onSecondary to dark.secondary),
            "dark secondary on surface" to (dark.secondary to dark.surface),
            "dark secondaryContainer" to (dark.onSecondaryContainer to dark.secondaryContainer),
            "dark background" to (dark.onBackground to dark.background),
            "dark surface" to (dark.onSurface to dark.surface),
            "dark surfaceVariant" to (dark.onSurfaceVariant to dark.surfaceVariant),
            "dark error" to (dark.onError to dark.error),
            "dark errorContainer" to (dark.onErrorContainer to dark.errorContainer),
        )

        (lightPairs + darkPairs).forEach { (label, pair) ->
            val ratio = WcagContrast.contrastRatio(pair.first, pair.second)
            assertTrue(
                "Expected WCAG AA >= 4.5 for '$label', got $ratio",
                ratio >= WcagContrast.AA_NORMAL_TEXT_RATIO,
            )
        }
    }

    @Test
    fun `settings viewModel persists theme mode selection and surfaces support request_id`() = runTest {
        val gateway = StubSettingsAuthGateway().apply { failWithRequestId = "req_support_991" }
        val themeStorage = InMemoryThemePreferenceStorage(ThemeMode.SYSTEM)
        val viewModel = SettingsViewModel(
            authGateway = gateway,
            themeStorage = themeStorage,
            strings = JvmStringsXmlResolver,
        )

        assertEquals(ThemeMode.SYSTEM, viewModel.uiState.value.themeMode)
        viewModel.selectThemeMode(ThemeMode.DARK)
        assertEquals(ThemeMode.DARK, viewModel.uiState.value.themeMode)
        assertEquals(ThemeMode.DARK, themeStorage.themeMode.value)

        viewModel.selectThemeMode(ThemeMode.LIGHT)
        assertEquals(ThemeMode.LIGHT, viewModel.uiState.value.themeMode)

        viewModel.loadProfileAndConsents()
        assertEquals("req_support_991", viewModel.uiState.value.errorRequestId)
    }

    @Test
    fun `connectivity observer emits offline and online state transitions`() = runTest {
        val observer = StaticConnectivityObserver(online = true)
        assertTrue(observer.isOnline.first())

        observer.setOnline(false)
        assertFalse(observer.isOnline.first())
    }

    @Test
    fun `turkish formatters standardize cm inch kg lb and date formatting`() {
        assertEquals(
            "170 cm",
            StyloFormatters.formatLength(170.0, LengthUnit.CM, JvmStringsXmlResolver),
        )
        assertEquals(
            "66,9 inç",
            StyloFormatters.formatLength(170.0, LengthUnit.INCH, JvmStringsXmlResolver),
        )
        assertEquals(
            "60 kg",
            StyloFormatters.formatWeight(60.0, WeightUnit.KG, JvmStringsXmlResolver),
        )
        assertEquals(
            "132,3 lb",
            StyloFormatters.formatWeight(60.0, WeightUnit.LB, JvmStringsXmlResolver),
        )
        assertEquals("+4,2 cm", StyloFormatters.formatSignedDeltaCm(4.2))
        assertEquals(
            "24 Ara 2026",
            StyloFormatters.formatIsoDateTr("2026-12-24T08:30:00Z", ZoneOffset.UTC),
        )
    }

    @Test
    fun `coil cache keys stay identical when presigned URL signatures rotate every 15 minutes`() {
        val urlT0 =
            "https://private.styloai.app/styloai-private/u/user-123/photo_a.webp?X-Amz-Date=20261224T080000Z&X-Amz-Signature=sigAAA"
        val urlT15 =
            "https://private.styloai.app/styloai-private/u/user-123/photo_a.webp?X-Amz-Date=20261224T081500Z&X-Amz-Signature=sigBBB"

        val bodyKey0 = StyloImageCacheKeys.bodyPhotoCacheKey(objectKey = null, presignedUrl = urlT0)
        val bodyKey15 = StyloImageCacheKeys.bodyPhotoCacheKey(objectKey = null, presignedUrl = urlT15)
        assertNotNull(bodyKey0)
        assertEquals(bodyKey0, bodyKey15)

        assertEquals(
            "product:sha256_abc",
            StyloImageCacheKeys.productCacheKey("sha256_abc"),
        )
        assertEquals(
            "tryon_result:job_987",
            StyloImageCacheKeys.tryOnResultCacheKey("job_987"),
        )
    }

    @Test
    fun `cold start tracker records single process startup duration`() {
        assertNull(ColdStartTracker.lastColdStartDurationMs)
        ColdStartTracker.markProcessStart(1_000L)
        val recorded = ColdStartTracker.markFirstFrameDrawn(1_420L)
        assertEquals(420L, recorded)
        assertEquals(420L, ColdStartTracker.lastColdStartDurationMs)
        // Subsequent frames must not overwrite cold start duration
        assertNull(ColdStartTracker.markFirstFrameDrawn(2_500L))
        assertEquals(420L, ColdStartTracker.lastColdStartDurationMs)
    }

    @Test
    fun `pii sanitizer and crash reporter strip email phone presigned queries tokens and object keys`() {
        var capturedEvent: SanitizedCrashEvent? = null
        val reporter = PiiScrubbingCrashReporter(
            transport = { event -> capturedEvent = event },
        )

        reporter.addBreadcrumb(
            category = "network",
            message = "GET https://private.styloai.app/tryon/user-uuid-42/job-uuid-99.webp?X-Amz-Signature=secret123&Expires=900",
        )

        val rootCause = IllegalArgumentException(
            "Auth failed for ayse.yilmaz@example.com phone +90 555 123 45 67 Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1MSJ9.c2lnbmF0dXJl",
        )
        val topError = IllegalStateException(
            "Upload failed for 05321112233 at https://api.styloai.app/u/user-uuid-42/body.webp?token=xyz987",
            rootCause,
        )

        val event = reporter.recordException(
            throwable = topError,
            tags = mapOf(
                "user_email" to "ayse.yilmaz@example.com",
                "screen" to "TryOnScreen",
                "last_url" to "https://cdn.example.com/item.jpg?utm_source=ig&sig=secret",
            ),
            isFatal = false,
        )

        assertNotNull(capturedEvent)
        val fullDump = buildString {
            appendLine(event.sanitizedMessage)
            appendLine(event.causeChain.joinToString("\n"))
            appendLine(event.breadcrumbs.joinToString("\n"))
            appendLine(event.tags.entries.joinToString("\n") { "${it.key}=${it.value}" })
        }

        assertFalse(fullDump.contains("ayse.yilmaz@example.com"))
        assertFalse(fullDump.contains("555 123 45 67"))
        assertFalse(fullDump.contains("05321112233"))
        assertFalse(fullDump.contains("secret123"))
        assertFalse(fullDump.contains("xyz987"))
        assertFalse(fullDump.contains("user-uuid-42"))
        assertFalse(fullDump.contains("eyJhbGci"))

        assertTrue(fullDump.contains("[REDACTED_EMAIL]"))
        assertTrue(fullDump.contains("[REDACTED_PHONE]"))
        assertTrue(fullDump.contains("[REDACTED_QUERY]"))
        assertTrue(fullDump.contains("[REDACTED_FIELD]"))
    }
}
