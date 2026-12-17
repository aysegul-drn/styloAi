package com.styloai.app.feature.auth.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.auth.data.AuthGateway
import com.styloai.app.feature.auth.data.ConsentInputDto
import com.styloai.app.feature.auth.data.ConsentTypes
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

/**
 * Notice: Every KVKK / explicit consent flag defaults strictly to `false` (never pre-checked).
 */
data class RegisterUiState(
    val firstName: String = "",
    val lastName: String = "",
    val email: String = "",
    val phone: String = "",
    val password: String = "",
    val birthYear: String = "",
    val isAdultConfirmed: Boolean = false,
    val kvkkAydinlatmaAccepted: Boolean = false,
    val photoExplicitConsent: Boolean = false,
    val crossBorderAiConsent: Boolean = false,
    val marketingConsent: Boolean = false,
    val isLoading: Boolean = false,
    val errorMessage: String? = null,
    val registeredSuccess: Boolean = false,
)

data class LoginUiState(
    val email: String = "",
    val password: String = "",
    val isLoading: Boolean = false,
    val errorMessage: String? = null,
    val loggedInSuccess: Boolean = false,
)

data class OtpUiState(
    val target: String = "",
    val code: String = "",
    val isLoading: Boolean = false,
    val infoMessage: String? = null,
    val errorMessage: String? = null,
    val verifiedSuccess: Boolean = false,
)

data class ForgotPasswordUiState(
    val email: String = "",
    val code: String = "",
    val newPassword: String = "",
    val codeSent: Boolean = false,
    val isLoading: Boolean = false,
    val infoMessage: String? = null,
    val errorMessage: String? = null,
    val resetCompleted: Boolean = false,
)

@HiltViewModel
class AuthViewModel @Inject constructor(
    private val authGateway: AuthGateway,
) : ViewModel() {

    private val _registerState = MutableStateFlow(RegisterUiState())
    val registerState: StateFlow<RegisterUiState> = _registerState.asStateFlow()

    private val _loginState = MutableStateFlow(LoginUiState())
    val loginState: StateFlow<LoginUiState> = _loginState.asStateFlow()

    private val _otpState = MutableStateFlow(OtpUiState())
    val otpState: StateFlow<OtpUiState> = _otpState.asStateFlow()

    private val _forgotState = MutableStateFlow(ForgotPasswordUiState())
    val forgotState: StateFlow<ForgotPasswordUiState> = _forgotState.asStateFlow()

    fun hasActiveSession(): Boolean = authGateway.hasActiveSession()

    fun updateRegisterForm(transform: (RegisterUiState) -> RegisterUiState) {
        _registerState.update { transform(it).copy(errorMessage = null) }
    }

    fun updateLoginForm(transform: (LoginUiState) -> LoginUiState) {
        _loginState.update { transform(it).copy(errorMessage = null) }
    }

    fun updateOtpForm(transform: (OtpUiState) -> OtpUiState) {
        _otpState.update { transform(it).copy(errorMessage = null, infoMessage = null) }
    }

    fun updateForgotForm(transform: (ForgotPasswordUiState) -> ForgotPasswordUiState) {
        _forgotState.update { transform(it).copy(errorMessage = null, infoMessage = null) }
    }

    fun submitRegister() {
        val state = _registerState.value
        if (state.firstName.isBlank() || state.lastName.isBlank() || state.email.isBlank()) {
            _registerState.update { it.copy(errorMessage = "Ad, soyad ve e-posta alanları zorunludur.") }
            return
        }
        if (!state.isAdultConfirmed) {
            _registerState.update {
                it.copy(errorMessage = "18 yaşından büyük olduğunuzu onaylamalısınız.")
            }
            return
        }
        if (!state.kvkkAydinlatmaAccepted) {
            _registerState.update {
                it.copy(errorMessage = "KVKK Aydınlatma Metni onayı zorunludur.")
            }
            return
        }

        val parsedBirthYear = state.birthYear.trim().takeIf { it.isNotEmpty() }?.toIntOrNull()
        val consents = listOf(
            ConsentInputDto(type = ConsentTypes.KVKK_AYDINLATMA, granted = state.kvkkAydinlatmaAccepted),
            ConsentInputDto(type = ConsentTypes.ACIK_RIZA_FOTO, granted = state.photoExplicitConsent),
            ConsentInputDto(type = ConsentTypes.YURTDISI_AKTARIM_AI, granted = state.crossBorderAiConsent),
            ConsentInputDto(type = ConsentTypes.PAZARLAMA, granted = state.marketingConsent),
        )

        viewModelScope.launch {
            _registerState.update { it.copy(isLoading = true, errorMessage = null) }
            when (
                val result = authGateway.register(
                    firstName = state.firstName.trim(),
                    lastName = state.lastName.trim(),
                    email = state.email.trim(),
                    phone = state.phone.trim().ifBlank { null },
                    password = state.password,
                    birthYear = parsedBirthYear,
                    isAdultConfirmed = state.isAdultConfirmed,
                    consents = consents,
                )
            ) {
                is ApiResult.Success -> {
                    val otpTarget = state.phone.trim().ifBlank { state.email.trim() }
                    _otpState.update { it.copy(target = otpTarget) }
                    _registerState.update { it.copy(isLoading = false, registeredSuccess = true) }
                }
                is ApiResult.Failure -> {
                    _registerState.update {
                        it.copy(isLoading = false, errorMessage = result.error.message)
                    }
                }
            }
        }
    }

    fun submitLogin() {
        val state = _loginState.value
        if (state.email.isBlank() || state.password.isBlank()) {
            _loginState.update { it.copy(errorMessage = "E-posta ve şifre girin.") }
            return
        }
        viewModelScope.launch {
            _loginState.update { it.copy(isLoading = true, errorMessage = null) }
            when (val result = authGateway.login(state.email.trim(), state.password)) {
                is ApiResult.Success -> {
                    _loginState.update { it.copy(isLoading = false, loggedInSuccess = true) }
                }
                is ApiResult.Failure -> {
                    _loginState.update {
                        it.copy(isLoading = false, errorMessage = result.error.message)
                    }
                }
            }
        }
    }

    fun sendOtpCode() {
        val target = _otpState.value.target.trim()
        if (target.isBlank()) {
            _otpState.update { it.copy(errorMessage = "Telefon numarası veya e-posta girin.") }
            return
        }
        viewModelScope.launch {
            _otpState.update { it.copy(isLoading = true, errorMessage = null, infoMessage = null) }
            when (val result = authGateway.sendOtp(target)) {
                is ApiResult.Success -> {
                    _otpState.update { it.copy(isLoading = false, infoMessage = result.data) }
                }
                is ApiResult.Failure -> {
                    _otpState.update {
                        it.copy(isLoading = false, errorMessage = result.error.message)
                    }
                }
            }
        }
    }

    fun verifyOtpCode() {
        val state = _otpState.value
        if (state.code.length != 6 || !state.code.all { it.isDigit() }) {
            _otpState.update { it.copy(errorMessage = "6 haneli doğrulama kodunu girin.") }
            return
        }
        viewModelScope.launch {
            _otpState.update { it.copy(isLoading = true, errorMessage = null) }
            when (val result = authGateway.verifyOtp(state.target.trim(), state.code)) {
                is ApiResult.Success -> {
                    _otpState.update {
                        it.copy(
                            isLoading = false,
                            infoMessage = result.data,
                            verifiedSuccess = true,
                        )
                    }
                }
                is ApiResult.Failure -> {
                    _otpState.update {
                        it.copy(isLoading = false, errorMessage = result.error.message)
                    }
                }
            }
        }
    }

    fun requestPasswordReset() {
        val email = _forgotState.value.email.trim()
        if (email.isBlank()) {
            _forgotState.update { it.copy(errorMessage = "E-posta adresinizi girin.") }
            return
        }
        viewModelScope.launch {
            _forgotState.update { it.copy(isLoading = true, errorMessage = null) }
            when (val result = authGateway.forgotPassword(email)) {
                is ApiResult.Success -> {
                    _forgotState.update {
                        it.copy(isLoading = false, codeSent = true, infoMessage = result.data)
                    }
                }
                is ApiResult.Failure -> {
                    _forgotState.update {
                        it.copy(isLoading = false, errorMessage = result.error.message)
                    }
                }
            }
        }
    }

    fun confirmPasswordReset() {
        val state = _forgotState.value
        if (state.code.length != 6 || state.newPassword.length < 8) {
            _forgotState.update {
                it.copy(errorMessage = "6 haneli kodu ve en az 8 karakterli yeni şifrenizi girin.")
            }
            return
        }
        viewModelScope.launch {
            _forgotState.update { it.copy(isLoading = true, errorMessage = null) }
            when (
                val result = authGateway.resetPassword(
                    email = state.email.trim(),
                    code = state.code,
                    newPassword = state.newPassword,
                )
            ) {
                is ApiResult.Success -> {
                    _forgotState.update {
                        it.copy(
                            isLoading = false,
                            infoMessage = result.data,
                            resetCompleted = true,
                        )
                    }
                }
                is ApiResult.Failure -> {
                    _forgotState.update {
                        it.copy(isLoading = false, errorMessage = result.error.message)
                    }
                }
            }
        }
    }
}
