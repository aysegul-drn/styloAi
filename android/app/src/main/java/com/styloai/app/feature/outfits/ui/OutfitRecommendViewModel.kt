package com.styloai.app.feature.outfits.ui

import androidx.annotation.StringRes
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.styloai.app.R
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.outfits.data.OutfitGateway
import com.styloai.app.feature.outfits.data.OutfitRecommendResponseDto
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

enum class OutfitOccasionOption(
    val apiValue: String,
    @StringRes val labelRes: Int,
) {
    CASUAL("casual", R.string.outfit_occasion_casual),
    OFFICE("office", R.string.outfit_occasion_office),
    EVENING("evening", R.string.outfit_occasion_evening),
}

data class OutfitRecommendUiState(
    val productHash: String = "",
    val selectedOccasion: OutfitOccasionOption = OutfitOccasionOption.CASUAL,
    val isLoading: Boolean = false,
    val response: OutfitRecommendResponseDto? = null,
    val errorMessage: String? = null,
    val errorRequestId: String? = null,
    val cachedByOccasion: Map<OutfitOccasionOption, OutfitRecommendResponseDto> = emptyMap(),
)

@HiltViewModel
class OutfitRecommendViewModel @Inject constructor(
    private val outfitGateway: OutfitGateway,
) : ViewModel() {

    private val _uiState = MutableStateFlow(OutfitRecommendUiState())
    val uiState: StateFlow<OutfitRecommendUiState> = _uiState.asStateFlow()

    fun loadForProduct(productHash: String, forceRefresh: Boolean = false) {
        if (productHash.isBlank()) return
        val current = _uiState.value
        val isNewProduct = current.productHash != productHash
        if (!isNewProduct && !forceRefresh && current.response != null) return

        val occasion = if (isNewProduct) OutfitOccasionOption.CASUAL else current.selectedOccasion
        _uiState.update {
            if (isNewProduct) {
                OutfitRecommendUiState(
                    productHash = productHash,
                    selectedOccasion = occasion,
                )
            } else {
                it.copy(errorMessage = null, errorRequestId = null)
            }
        }
        fetchRecommendations(productHash, occasion, forceRefresh = forceRefresh)
    }

    fun selectOccasion(occasion: OutfitOccasionOption) {
        val current = _uiState.value
        if (current.productHash.isBlank()) return
        if (current.selectedOccasion == occasion && current.response != null) return

        val cached = current.cachedByOccasion[occasion]
        if (cached != null) {
            _uiState.update {
                it.copy(
                    selectedOccasion = occasion,
                    response = cached.copy(cacheHit = true),
                    isLoading = false,
                    errorMessage = null,
                    errorRequestId = null,
                )
            }
            return
        }

        _uiState.update {
            it.copy(selectedOccasion = occasion, errorMessage = null, errorRequestId = null)
        }
        fetchRecommendations(current.productHash, occasion, forceRefresh = false)
    }

    private fun fetchRecommendations(
        productHash: String,
        occasion: OutfitOccasionOption,
        forceRefresh: Boolean,
    ) {
        if (!forceRefresh) {
            _uiState.value.cachedByOccasion[occasion]?.let { cached ->
                _uiState.update {
                    it.copy(
                        response = cached.copy(cacheHit = true),
                        isLoading = false,
                        errorMessage = null,
                        errorRequestId = null,
                    )
                }
                return
            }
        }

        _uiState.update { it.copy(isLoading = true, errorMessage = null, errorRequestId = null) }
        viewModelScope.launch {
            when (val result = outfitGateway.recommendOutfits(productHash, occasion.apiValue)) {
                is ApiResult.Success -> {
                    _uiState.update { state ->
                        if (state.productHash != productHash ||
                            state.selectedOccasion != occasion
                        ) {
                            state.copy(
                                cachedByOccasion = state.cachedByOccasion + (occasion to result.data),
                            )
                        } else {
                            state.copy(
                                isLoading = false,
                                response = result.data,
                                errorMessage = null,
                                errorRequestId = null,
                                cachedByOccasion = state.cachedByOccasion + (occasion to result.data),
                            )
                        }
                    }
                }
                is ApiResult.Failure -> {
                    _uiState.update {
                        it.copy(
                            isLoading = false,
                            errorMessage = result.error.message,
                            errorRequestId = result.error.requestId,
                        )
                    }
                }
            }
        }
    }
}
