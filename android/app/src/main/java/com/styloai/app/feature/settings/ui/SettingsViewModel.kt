package com.styloai.app.feature.settings.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.auth.data.AuthGateway
import com.styloai.app.feature.auth.data.ConsentTypes
import com.styloai.app.feature.auth.data.UserProfileDto
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class SettingsUiState(
    val profile: UserProfileDto? = null,
    val kvkkVersion: String = ConsentTypes.CURRENT_VERSION,
    val photoConsentActive: Boolean = false,
    val crossBorderAiConsentActive: Boolean = false,
    val marketingConsentActive: Boolean = false,
    val isLoading: Boolean = false,
    val statusMessage: String? = null,
    val errorMessage: String? = null,
    val sessionTerminated: Boolean = false,
)

@HiltViewModel
class SettingsViewModel @Inject constructor(
    private val authGateway: AuthGateway,
) : ViewModel() {

    private val _uiState = MutableStateFlow(SettingsUiState())
    val uiState: StateFlow<SettingsUiState> = _uiState.asStateFlow()

    fun loadProfileAndConsents() {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, errorMessage = null) }
            val profileResult = authGateway.getCurrentUser()
            val consentsResult = authGateway.listConsents()

            _uiState.update { current ->
                var next = current.copy(isLoading = false)
                if (profileResult is ApiResult.Success) {
                    next = next.copy(profile = profileResult.data)
                } else if (profileResult is ApiResult.Failure) {
                    next = next.copy(errorMessage = profileResult.error.message)
                }
                if (consentsResult is ApiResult.Success) {
                    val byType = consentsResult.data.associateBy { it.type }
                    next = next.copy(
                        kvkkVersion = byType[ConsentTypes.KVKK_AYDINLATMA]?.version
                            ?: ConsentTypes.CURRENT_VERSION,
                        photoConsentActive = byType[ConsentTypes.ACIK_RIZA_FOTO]?.active == true,
                        crossBorderAiConsentActive =
                            byType[ConsentTypes.YURTDISI_AKTARIM_AI]?.active == true,
                        marketingConsentActive = byType[ConsentTypes.PAZARLAMA]?.active == true,
                    )
                }
                next
            }
        }
    }

    fun toggleConsent(type: String, granted: Boolean) {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, errorMessage = null, statusMessage = null) }
            when (val result = authGateway.updateConsent(type, granted)) {
                is ApiResult.Success -> {
                    _uiState.update { state ->
                        val updated = when (type) {
                            ConsentTypes.ACIK_RIZA_FOTO ->
                                state.copy(photoConsentActive = result.data.active)
                            ConsentTypes.YURTDISI_AKTARIM_AI ->
                                state.copy(crossBorderAiConsentActive = result.data.active)
                            ConsentTypes.PAZARLAMA ->
                                state.copy(marketingConsentActive = result.data.active)
                            else -> state
                        }
                        updated.copy(
                            isLoading = false,
                            statusMessage = "Rıza tercihiniz güncellendi.",
                        )
                    }
                }
                is ApiResult.Failure -> {
                    _uiState.update {
                        it.copy(isLoading = false, errorMessage = result.error.message)
                    }
                }
            }
        }
    }

    fun deletePersonalData() {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, errorMessage = null, statusMessage = null) }
            when (val result = authGateway.deletePersonalData()) {
                is ApiResult.Success -> {
                    _uiState.update {
                        it.copy(
                            isLoading = false,
                            photoConsentActive = false,
                            crossBorderAiConsentActive = false,
                            marketingConsentActive = false,
                            statusMessage = "Kişisel verileriniz ve isteğe bağlı rızalarınız silindi.",
                        )
                    }
                }
                is ApiResult.Failure -> {
                    _uiState.update {
                        it.copy(isLoading = false, errorMessage = result.error.message)
                    }
                }
            }
        }
    }

    fun deleteAccount() {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, errorMessage = null) }
            when (val result = authGateway.deleteAccount()) {
                is ApiResult.Success -> {
                    _uiState.update {
                        it.copy(isLoading = false, sessionTerminated = true)
                    }
                }
                is ApiResult.Failure -> {
                    _uiState.update {
                        it.copy(isLoading = false, errorMessage = result.error.message)
                    }
                }
            }
        }
    }

    fun logout(allDevices: Boolean = false) {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, errorMessage = null) }
            val result = if (allDevices) authGateway.logoutAll() else authGateway.logout()
            when (result) {
                is ApiResult.Success -> {
                    _uiState.update { it.copy(isLoading = false, sessionTerminated = true) }
                }
                is ApiResult.Failure -> {
                    _uiState.update {
                        it.copy(isLoading = false, errorMessage = result.error.message)
                    }
                }
            }
        }
    }
}
