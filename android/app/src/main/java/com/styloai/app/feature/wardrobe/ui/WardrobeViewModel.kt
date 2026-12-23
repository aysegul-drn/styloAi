package com.styloai.app.feature.wardrobe.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.outfits.data.OutfitSuggestionCardDto
import com.styloai.app.feature.wardrobe.data.SavedOutfitCreateRequestDto
import com.styloai.app.feature.wardrobe.data.SavedOutfitLocalItem
import com.styloai.app.feature.wardrobe.data.WardrobeGateway
import com.styloai.app.feature.wardrobe.data.WardrobeLocalItem
import com.styloai.app.feature.wardrobe.data.WardrobeProductSnapshotDto
import com.styloai.app.feature.wardrobe.data.WardrobeUpdateRequestDto
import com.styloai.app.feature.wardrobe.data.WardrobeUpsertRequestDto
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

enum class WardrobeTab(val labelTr: String) {
    ITEMS("Gardırobum"),
    SAVED_OUTFITS("Kayıtlı Kombinler"),
}

enum class WardrobeFilter(val labelTr: String, val categoryGroup: String?) {
    ALL("Tümü", null),
    UPPER("Üst", "upper"),
    LOWER("Alt", "lower"),
    DRESS("Elbise", "dress"),
    OUTERWEAR("Dış Giyim", "outerwear"),
    FAVORITES("Favoriler", null),
}

data class NoteEditorState(
    val itemId: String,
    val title: String,
    val noteDraft: String,
    val seasonDraft: String,
    val isSaving: Boolean = false,
)

data class WardrobeUiState(
    val activeTab: WardrobeTab = WardrobeTab.ITEMS,
    val selectedFilter: WardrobeFilter = WardrobeFilter.ALL,
    val allItems: List<WardrobeLocalItem> = emptyList(),
    val savedOutfits: List<SavedOutfitLocalItem> = emptyList(),
    val selectedCompareIds: List<String> = emptyList(),
    val inspectedItem: WardrobeLocalItem? = null,
    val noteEditor: NoteEditorState? = null,
    val pendingDeletedItem: WardrobeLocalItem? = null,
    val isSyncing: Boolean = false,
    val isOfflineMode: Boolean = false,
    val transientMessageTr: String? = null,
    val errorMessage: String? = null,
) {
    val filteredItems: List<WardrobeLocalItem>
        get() = when (selectedFilter) {
            WardrobeFilter.ALL -> allItems
            WardrobeFilter.FAVORITES -> allItems.filter { it.isFavorite }
            else -> allItems.filter { it.categoryGroup == selectedFilter.categoryGroup }
        }

    val canLaunchCompare: Boolean
        get() = selectedCompareIds.size == 2 && selectedCompareIds[0] != selectedCompareIds[1]
}

@HiltViewModel
class WardrobeViewModel @Inject constructor(
    private val wardrobeGateway: WardrobeGateway,
) : ViewModel() {

    private val _uiState = MutableStateFlow(WardrobeUiState())
    val uiState: StateFlow<WardrobeUiState> = _uiState.asStateFlow()

    init {
        viewModelScope.launch {
            wardrobeGateway.observeWardrobeItems().collect { localItems ->
                _uiState.update { current ->
                    val validSelected = current.selectedCompareIds.filter { id ->
                        localItems.any { it.id == id }
                    }
                    val updatedInspected = current.inspectedItem?.let { inspected ->
                        localItems.find { it.id == inspected.id }
                    }
                    current.copy(
                        allItems = localItems,
                        selectedCompareIds = validSelected,
                        inspectedItem = updatedInspected,
                    )
                }
            }
        }
        viewModelScope.launch {
            wardrobeGateway.observeSavedOutfits().collect { outfits ->
                _uiState.update { it.copy(savedOutfits = outfits) }
            }
        }
    }

    fun syncFromServer() {
        viewModelScope.launch {
            _uiState.update { it.copy(isSyncing = true, errorMessage = null) }
            when (val result = wardrobeGateway.syncWithServer()) {
                is ApiResult.Success -> _uiState.update {
                    it.copy(isSyncing = false, isOfflineMode = false, errorMessage = null)
                }
                is ApiResult.Failure -> {
                    val offline = result.error.code == "NETWORK_ERROR"
                    _uiState.update {
                        it.copy(
                            isSyncing = false,
                            isOfflineMode = offline,
                            errorMessage = if (offline) null else result.error.message,
                        )
                    }
                }
            }
        }
    }

    fun selectTab(tab: WardrobeTab) {
        _uiState.update { it.copy(activeTab = tab) }
    }

    fun selectFilter(filter: WardrobeFilter) {
        _uiState.update { it.copy(selectedFilter = filter) }
    }

    fun toggleFavorite(itemId: String) {
        val target = _uiState.value.allItems.find { it.id == itemId } ?: return
        val previousValue = target.isFavorite
        val optimisticValue = !previousValue

        viewModelScope.launch {
            // Optimistic local Room update
            wardrobeGateway.setLocalFavorite(itemId, optimisticValue)
            when (
                val result = wardrobeGateway.updateWardrobeItemRemote(
                    itemId = itemId,
                    request = WardrobeUpdateRequestDto(isFavorite = optimisticValue),
                )
            ) {
                is ApiResult.Success -> _uiState.update { it.copy(errorMessage = null) }
                is ApiResult.Failure -> {
                    // Rollback on failure
                    wardrobeGateway.setLocalFavorite(itemId, previousValue)
                    _uiState.update { it.copy(errorMessage = result.error.message) }
                }
            }
        }
    }

    fun openNoteEditor(item: WardrobeLocalItem) {
        _uiState.update {
            it.copy(
                noteEditor = NoteEditorState(
                    itemId = item.id,
                    title = item.title,
                    noteDraft = item.personalNote,
                    seasonDraft = item.seasonTag,
                ),
            )
        }
    }

    fun updateNoteDraft(note: String) {
        _uiState.update { state ->
            state.copy(noteEditor = state.noteEditor?.copy(noteDraft = note.take(500)))
        }
    }

    fun updateSeasonDraft(seasonTag: String) {
        _uiState.update { state ->
            state.copy(noteEditor = state.noteEditor?.copy(seasonDraft = seasonTag))
        }
    }

    fun dismissNoteEditor() {
        _uiState.update { it.copy(noteEditor = null) }
    }

    fun savePersonalNote() {
        val editor = _uiState.value.noteEditor ?: return
        viewModelScope.launch {
            _uiState.update {
                it.copy(noteEditor = editor.copy(isSaving = true), errorMessage = null)
            }
            when (
                val result = wardrobeGateway.updateWardrobeItemRemote(
                    itemId = editor.itemId,
                    request = WardrobeUpdateRequestDto(
                        personalNote = editor.noteDraft.trim(),
                        seasonTag = editor.seasonDraft,
                    ),
                )
            ) {
                is ApiResult.Success -> _uiState.update {
                    it.copy(
                        noteEditor = null,
                        transientMessageTr = "Kişisel notunuz güncellendi.",
                    )
                }
                is ApiResult.Failure -> _uiState.update {
                    it.copy(
                        noteEditor = editor.copy(isSaving = false),
                        errorMessage = result.error.message,
                    )
                }
            }
        }
    }

    fun openItemDetail(item: WardrobeLocalItem) {
        _uiState.update { it.copy(inspectedItem = item) }
    }

    fun dismissItemDetail() {
        _uiState.update { it.copy(inspectedItem = null) }
    }

    fun toggleCompareSelection(itemId: String) {
        _uiState.update { current ->
            val existing = current.selectedCompareIds
            val next = when {
                itemId in existing -> existing - itemId
                existing.size < 2 -> existing + itemId
                else -> listOf(existing[0], itemId)
            }
            current.copy(selectedCompareIds = next)
        }
    }

    fun clearCompareSelection() {
        _uiState.update { it.copy(selectedCompareIds = emptyList()) }
    }

    fun stageDeleteItem(itemId: String) {
        val target = _uiState.value.allItems.find { it.id == itemId } ?: return
        val previousPending = _uiState.value.pendingDeletedItem

        viewModelScope.launch {
            if (previousPending != null && previousPending.id != itemId) {
                wardrobeGateway.deleteWardrobeItemRemote(previousPending.id)
            }
            wardrobeGateway.removeLocalItem(itemId)
            _uiState.update { it.copy(pendingDeletedItem = target, errorMessage = null) }
        }
    }

    fun undoDeleteItem() {
        val pending = _uiState.value.pendingDeletedItem ?: return
        viewModelScope.launch {
            wardrobeGateway.restoreLocalItem(pending)
            _uiState.update {
                it.copy(
                    pendingDeletedItem = null,
                    transientMessageTr = "Silme işlemi geri alındı.",
                )
            }
        }
    }

    fun commitPendingDelete() {
        val pending = _uiState.value.pendingDeletedItem ?: return
        _uiState.update { it.copy(pendingDeletedItem = null) }
        viewModelScope.launch {
            when (val result = wardrobeGateway.deleteWardrobeItemRemote(pending.id)) {
                is ApiResult.Success -> Unit
                is ApiResult.Failure -> {
                    wardrobeGateway.restoreLocalItem(pending)
                    _uiState.update { it.copy(errorMessage = result.error.message) }
                }
            }
        }
    }

    fun deleteSavedOutfit(outfitId: String) {
        viewModelScope.launch {
            when (val result = wardrobeGateway.deleteSavedOutfit(outfitId)) {
                is ApiResult.Success -> _uiState.update {
                    it.copy(transientMessageTr = "Kayıtlı kombin silindi.")
                }
                is ApiResult.Failure -> _uiState.update {
                    it.copy(errorMessage = result.error.message)
                }
            }
        }
    }

    fun upsertProductToWardrobe(
        productId: String?,
        productHash: String? = null,
        fitReportId: String? = null,
        latestTryOnJobId: String? = null,
        snapshot: WardrobeProductSnapshotDto? = null,
    ) {
        viewModelScope.launch {
            when (
                val result = wardrobeGateway.upsertWardrobeItem(
                    WardrobeUpsertRequestDto(
                        productId = productId?.takeIf { it.isNotBlank() },
                        productHash = productHash?.takeIf { it.isNotBlank() },
                        productSnapshot = snapshot,
                        fitReportId = fitReportId?.takeIf { it.isNotBlank() },
                        latestTryOnJobId = latestTryOnJobId?.takeIf { it.isNotBlank() },
                    ),
                )
            ) {
                is ApiResult.Success -> _uiState.update {
                    it.copy(
                        transientMessageTr = "Ürün Dijital Gardırobunuza kaydedildi.",
                        errorMessage = null,
                    )
                }
                is ApiResult.Failure -> _uiState.update {
                    it.copy(errorMessage = result.error.message)
                }
            }
        }
    }

    fun saveOutfitWithProduct(
        productId: String?,
        productHash: String,
        fitReportId: String?,
        occasion: String,
        title: String,
        suggestions: List<OutfitSuggestionCardDto>,
    ) {
        if (suggestions.isEmpty()) return
        viewModelScope.launch {
            val anchorResult = wardrobeGateway.upsertWardrobeItem(
                WardrobeUpsertRequestDto(
                    productId = productId?.takeIf { it.isNotBlank() },
                    productHash = productHash.takeIf { it.isNotBlank() },
                    fitReportId = fitReportId?.takeIf { it.isNotBlank() },
                ),
            )
            when (anchorResult) {
                is ApiResult.Success -> {
                    val saveResult = wardrobeGateway.saveOutfit(
                        SavedOutfitCreateRequestDto(
                            title = title,
                            anchorWardrobeItemId = anchorResult.data.id,
                            suggestions = suggestions,
                            occasion = occasion,
                        ),
                    )
                    when (saveResult) {
                        is ApiResult.Success -> _uiState.update {
                            it.copy(
                                transientMessageTr = "Kombin gardırobunuza kaydedildi.",
                                errorMessage = null,
                            )
                        }
                        is ApiResult.Failure -> _uiState.update {
                            it.copy(errorMessage = saveResult.error.message)
                        }
                    }
                }
                is ApiResult.Failure -> _uiState.update {
                    it.copy(errorMessage = anchorResult.error.message)
                }
            }
        }
    }

    fun consumeTransientMessages() {
        _uiState.update { it.copy(transientMessageTr = null, errorMessage = null) }
    }
}
