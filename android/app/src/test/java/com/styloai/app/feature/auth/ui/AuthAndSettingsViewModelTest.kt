package com.styloai.app.feature.auth.ui

import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.auth.data.AuthGateway
import com.styloai.app.feature.auth.data.AuthTokenResponseDto
import com.styloai.app.feature.auth.data.ConsentInputDto
import com.styloai.app.feature.auth.data.ConsentItemDto
import com.styloai.app.feature.auth.data.ConsentTypes
import com.styloai.app.feature.auth.data.UserProfileDto
import com.styloai.app.feature.settings.ui.SettingsViewModel
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

private class FakeAuthGateway : AuthGateway {
    var activeSession: Boolean = false
    var lastRegisteredConsents: List<ConsentInputDto>? = null
    var accountDeletedCalled: Boolean = false
    var personalDataDeletedCalled: Boolean = false
    val consentMap = mutableMapOf(
        ConsentTypes.KVKK_AYDINLATMA to true,
        ConsentTypes.ACIK_RIZA_FOTO to true,
        ConsentTypes.YURTDISI_AKTARIM_AI to false,
        ConsentTypes.PAZARLAMA to false,
    )

    override fun hasActiveSession(): Boolean = activeSession

    override suspend fun register(
        firstName: String,
        lastName: String,
        email: String,
        phone: String?,
        password: String,
        birthYear: Int?,
        isAdultConfirmed: Boolean,
        consents: List<ConsentInputDto>,
    ): ApiResult<AuthTokenResponseDto> {
        lastRegisteredConsents = consents
        activeSession = true
        return ApiResult.Success(AuthTokenResponseDto("acc_1", "ref_1"))
    }

    override suspend fun login(email: String, password: String): ApiResult<AuthTokenResponseDto> {
        activeSession = true
        return ApiResult.Success(AuthTokenResponseDto("acc_login", "ref_login"))
    }

    override suspend fun sendOtp(target: String, purpose: String): ApiResult<String> =
        ApiResult.Success("Bilgiler eşleşiyorsa doğrulama kodu gönderildi.")

    override suspend fun verifyOtp(
        target: String,
        code: String,
        purpose: String,
    ): ApiResult<String> = ApiResult.Success("Doğrulama başarılı.")

    override suspend fun forgotPassword(email: String): ApiResult<String> =
        ApiResult.Success("Hesap mevcutsa şifre sıfırlama kodu gönderildi.")

    override suspend fun resetPassword(
        email: String,
        code: String,
        newPassword: String,
    ): ApiResult<String> = ApiResult.Success("Şifreniz başarıyla güncellendi.")

    override suspend fun getCurrentUser(): ApiResult<UserProfileDto> = ApiResult.Success(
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

    override suspend fun listConsents(): ApiResult<List<ConsentItemDto>> = ApiResult.Success(
        consentMap.map { (type, active) ->
            ConsentItemDto(
                type = type,
                version = ConsentTypes.CURRENT_VERSION,
                active = active,
                grantedAt = "2026-12-17T00:00:00Z",
                revokedAt = if (active) null else "2026-12-17T00:05:00Z",
            )
        },
    )

    override suspend fun updateConsent(type: String, granted: Boolean): ApiResult<ConsentItemDto> {
        consentMap[type] = granted
        return ApiResult.Success(
            ConsentItemDto(
                type = type,
                version = ConsentTypes.CURRENT_VERSION,
                active = granted,
                grantedAt = "2026-12-17T00:00:00Z",
                revokedAt = if (granted) null else "2026-12-17T00:10:00Z",
            ),
        )
    }

    override suspend fun logout(): ApiResult<Unit> {
        activeSession = false
        return ApiResult.Success(Unit)
    }

    override suspend fun logoutAll(): ApiResult<Unit> {
        activeSession = false
        return ApiResult.Success(Unit)
    }

    override suspend fun deletePersonalData(): ApiResult<Unit> {
        personalDataDeletedCalled = true
        return ApiResult.Success(Unit)
    }

    override suspend fun deleteAccount(): ApiResult<Unit> {
        accountDeletedCalled = true
        activeSession = false
        return ApiResult.Success(Unit)
    }
}

@OptIn(ExperimentalCoroutinesApi::class)
class AuthAndSettingsViewModelTest {

    private val testDispatcher = UnconfinedTestDispatcher()

    @Before
    fun setUp() {
        Dispatchers.setMain(testDispatcher)
    }

    @After
    fun tearDown() {
        Dispatchers.resetMain()
    }

    @Test
    fun `register consents are never pre-checked and require explicit adult and kvkk approval`() =
        runTest {
            val gateway = FakeAuthGateway()
            val vm = AuthViewModel(gateway)

            val initial = vm.registerState.value
            assertFalse(initial.isAdultConfirmed)
            assertFalse(initial.kvkkAydinlatmaAccepted)
            assertFalse(initial.photoExplicitConsent)
            assertFalse(initial.crossBorderAiConsent)
            assertFalse(initial.marketingConsent)

            vm.updateRegisterForm {
                it.copy(
                    firstName = "Ayşe",
                    lastName = "Yılmaz",
                    email = "ayse@example.com",
                    phone = "+905551112233",
                    password = "GucluSifre#2026",
                )
            }
            vm.submitRegister()
            assertFalse(vm.registerState.value.registeredSuccess)
            assertNotNull(vm.registerState.value.errorMessage)

            vm.updateRegisterForm {
                it.copy(
                    isAdultConfirmed = true,
                    kvkkAydinlatmaAccepted = true,
                    photoExplicitConsent = true,
                )
            }
            vm.submitRegister()

            assertTrue(vm.registerState.value.registeredSuccess)
            val sent = gateway.lastRegisteredConsents!!.associate { it.type to it.granted }
            assertEquals(true, sent[ConsentTypes.KVKK_AYDINLATMA])
            assertEquals(true, sent[ConsentTypes.ACIK_RIZA_FOTO])
            assertEquals(false, sent[ConsentTypes.YURTDISI_AKTARIM_AI])
            assertEquals(false, sent[ConsentTypes.PAZARLAMA])
        }

    @Test
    fun `settings viewModel toggles consents clears personal data and deletes account`() = runTest {
        val gateway = FakeAuthGateway().apply { activeSession = true }
        val vm = SettingsViewModel(gateway)

        vm.loadProfileAndConsents()
        assertTrue(vm.uiState.value.photoConsentActive)
        assertFalse(vm.uiState.value.crossBorderAiConsentActive)

        vm.toggleConsent(ConsentTypes.YURTDISI_AKTARIM_AI, true)
        assertTrue(vm.uiState.value.crossBorderAiConsentActive)

        vm.deletePersonalData()
        assertTrue(gateway.personalDataDeletedCalled)
        assertFalse(vm.uiState.value.photoConsentActive)
        assertFalse(vm.uiState.value.crossBorderAiConsentActive)

        vm.deleteAccount()
        assertTrue(gateway.accountDeletedCalled)
        assertTrue(vm.uiState.value.sessionTerminated)
        assertFalse(gateway.hasActiveSession())
    }
}
