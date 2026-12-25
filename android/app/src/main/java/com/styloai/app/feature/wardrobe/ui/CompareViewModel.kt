package com.styloai.app.feature.wardrobe.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.styloai.app.R
import com.styloai.app.core.localization.JvmStringsXmlResolver
import com.styloai.app.core.localization.StringResolver
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.wardrobe.data.WardrobeCompareResponseDto
import com.styloai.app.feature.wardrobe.data.WardrobeGateway
import com.styloai.app.feature.wardrobe.data.WardrobeLocalItem
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class CompareUiState(
    val availableItems: List<WardrobeLocalItem> = emptyList(),
    val selectedIds: List<String> = emptyList(),
    val comparison: WardrobeCompareResponseDto? = null,
    val isLoading: Boolean = false,
    val errorMessage: String? = null,
    val errorRequestId: String? = null,
) {
    val leftId: String?
        get() = selectedIds.getOrNull(0)

    val rightId: String?
        get() = selectedIds.getOrNull(1)

    val canCompare: Boolean
        get() = selectedIds.size == 2 && selectedIds[0] != selectedIds[1]
}

@HiltViewModel
class CompareViewModel @Inject constructor(
    private val wardrobeGateway: WardrobeGateway,
    private val strings: StringResolver,
) : ViewModel() {

    constructor(wardrobeGateway: WardrobeGateway) : this(wardrobeGateway, JvmStringsXmlResolver)

    private val _uiState = MutableStateFlow(CompareUiState())
    val uiState: StateFlow<CompareUiState> = _uiState.asStateFlow()

    init {
        viewModelScope.launch {
            wardrobeGateway.observeWardrobeItems().collect { items ->
                _uiState.update { it.copy(availableItems = items) }
            }
        }
    }

    fun initializePair(leftId: String?, rightId: String?) {
        val cleanLeft = leftId?.trim().orEmpty()
        val cleanRight = rightId?.trim().orEmpty()
        if (cleanLeft.isBlank() || cleanRight.isBlank()) {
            val single = listOfNotNull(
                cleanLeft.takeIf { it.isNotBlank() },
                cleanRight.takeIf { it.isNotBlank() },
            ).distinct()
            _uiState.update { it.copy(selectedIds = single, comparison = null) }
            return
        }
        if (cleanLeft == cleanRight) {
            _uiState.update {
                it.copy(
                    selectedIds = listOf(cleanLeft),
                    comparison = null,
                    errorMessage = strings.get(R.string.compare_err_select_two_distinct),
                    errorRequestId = null,
                )
            }
            return
        }
        val current = _uiState.value
        if (
            current.leftId == cleanLeft &&
            current.rightId == cleanRight &&
            current.comparison != null
        ) {
            return
        }
        _uiState.update {
            it.copy(
                selectedIds = listOf(cleanLeft, cleanRight),
                errorMessage = null,
                errorRequestId = null,
            )
        }
        compareSelected()
    }

    fun toggleCandidate(itemId: String) {
        val cleaned = itemId.trim()
        if (cleaned.isBlank()) return

        var shouldLoad = false
        _uiState.update { current ->
            val existing = current.selectedIds
            val next = when {
                cleaned in existing -> existing - cleaned
                existing.size < 2 -> existing + cleaned
                else -> listOf(existing[0], cleaned)
            }
            shouldLoad = next.size == 2 && next[0] != next[1]
            current.copy(
                selectedIds = next,
                comparison = if (shouldLoad) current.comparison else null,
                errorMessage = null,
                errorRequestId = null,
            )
        }
        if (shouldLoad) {
            compareSelected()
        }
    }

    fun swapSides() {
        val current = _uiState.value.selectedIds
        if (current.size != 2) return
        _uiState.update { it.copy(selectedIds = listOf(current[1], current[0])) }
        compareSelected()
    }

    fun compareSelected() {
        val ids = _uiState.value.selectedIds
        if (ids.size != 2 || ids[0] == ids[1]) {
            _uiState.update {
                it.copy(
                    comparison = null,
                    errorMessage = strings.get(R.string.compare_err_select_two_distinct),
                    errorRequestId = null,
                )
            }
            return
        }

        val leftId = ids[0]
        val rightId = ids[1]
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, errorMessage = null, errorRequestId = null) }
            when (val result = wardrobeGateway.compareWardrobeItems(leftId, rightId)) {
                is ApiResult.Success -> _uiState.update {
                    it.copy(
                        isLoading = false,
                        comparison = result.data,
                        errorMessage = null,
                        errorRequestId = null,
                    )
                }
                is ApiResult.Failure -> _uiState.update {
                    it.copy(
                        isLoading = false,
                        comparison = null,
                        errorMessage = result.error.message,
                        errorRequestId = result.error.requestId,
                    )
                }
            }
        }
    }
}
