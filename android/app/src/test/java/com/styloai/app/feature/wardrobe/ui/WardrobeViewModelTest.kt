package com.styloai.app.feature.wardrobe.ui

import com.styloai.app.core.network.ApiError
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.wardrobe.data.SavedOutfitCreateRequestDto
import com.styloai.app.feature.wardrobe.data.SavedOutfitLocalItem
import com.styloai.app.feature.wardrobe.data.WardrobeCompareResponseDto
import com.styloai.app.feature.wardrobe.data.WardrobeCompareSideDto
import com.styloai.app.feature.wardrobe.data.WardrobeGateway
import com.styloai.app.feature.wardrobe.data.WardrobeLocalItem
import com.styloai.app.feature.wardrobe.data.WardrobeProductSnapshotDto
import com.styloai.app.feature.wardrobe.data.WardrobeUpdateRequestDto
import com.styloai.app.feature.wardrobe.data.WardrobeUpsertRequestDto
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

internal class FakeWardrobeGateway : WardrobeGateway {
    val itemsFlow = MutableStateFlow<List<WardrobeLocalItem>>(emptyList())
    val outfitsFlow = MutableStateFlow<List<SavedOutfitLocalItem>>(emptyList())

    var syncResult: ApiResult<Unit> = ApiResult.Success(Unit)
    var updateRemoteResult: ApiResult<WardrobeLocalItem>? = null
    var deleteRemoteResult: ApiResult<Unit> = ApiResult.Success(Unit)
    var compareResult: ApiResult<WardrobeCompareResponseDto>? = null

    val favoriteTransitions = mutableListOf<Pair<String, Boolean>>()
    val deletedRemoteIds = mutableListOf<String>()
    val compareCalls = mutableListOf<Pair<String, String>>()

    override fun observeWardrobeItems(): Flow<List<WardrobeLocalItem>> = itemsFlow.asStateFlow()

    override fun observeSavedOutfits(): Flow<List<SavedOutfitLocalItem>> = outfitsFlow.asStateFlow()

    override suspend fun syncWithServer(): ApiResult<Unit> = syncResult

    override suspend fun upsertWardrobeItem(
        request: WardrobeUpsertRequestDto,
    ): ApiResult<WardrobeLocalItem> {
        val created = sampleItem(
            id = "w-new",
            title = request.productSnapshot?.title ?: "Yeni Ürün",
            categoryGroup = "upper",
            isFavorite = request.isFavorite ?: false,
        )
        itemsFlow.value = listOf(created) + itemsFlow.value
        return ApiResult.Success(created)
    }

    override suspend fun setLocalFavorite(itemId: String, isFavorite: Boolean) {
        favoriteTransitions += itemId to isFavorite
        itemsFlow.value = itemsFlow.value.map {
            if (it.id == itemId) it.copy(isFavorite = isFavorite) else it
        }
    }

    override suspend fun updateWardrobeItemRemote(
        itemId: String,
        request: WardrobeUpdateRequestDto,
    ): ApiResult<WardrobeLocalItem> {
        updateRemoteResult?.let { return it }
        val updated = itemsFlow.value.first { it.id == itemId }.let { current ->
            current.copy(
                isFavorite = request.isFavorite ?: current.isFavorite,
                personalNote = request.personalNote ?: current.personalNote,
                seasonTag = request.seasonTag ?: current.seasonTag,
            )
        }
        itemsFlow.value = itemsFlow.value.map { if (it.id == itemId) updated else it }
        return ApiResult.Success(updated)
    }

    override suspend fun removeLocalItem(itemId: String) {
        itemsFlow.value = itemsFlow.value.filterNot { it.id == itemId }
    }

    override suspend fun restoreLocalItem(item: WardrobeLocalItem) {
        itemsFlow.value = listOf(item) + itemsFlow.value.filterNot { it.id == item.id }
    }

    override suspend fun deleteWardrobeItemRemote(itemId: String): ApiResult<Unit> {
        deletedRemoteIds += itemId
        return deleteRemoteResult
    }

    override suspend fun saveOutfit(
        request: SavedOutfitCreateRequestDto,
    ): ApiResult<SavedOutfitLocalItem> {
        val saved = SavedOutfitLocalItem(
            id = "outfit-1",
            title = request.title,
            anchorWardrobeItemId = request.anchorWardrobeItemId,
            occasion = request.occasion,
            suggestions = request.suggestions,
            createdAt = "2026-12-23T12:00:00Z",
        )
        outfitsFlow.value = listOf(saved) + outfitsFlow.value
        return ApiResult.Success(saved)
    }

    override suspend fun deleteSavedOutfit(outfitId: String): ApiResult<Unit> {
        outfitsFlow.value = outfitsFlow.value.filterNot { it.id == outfitId }
        return ApiResult.Success(Unit)
    }

    override suspend fun compareWardrobeItems(
        leftId: String,
        rightId: String,
    ): ApiResult<WardrobeCompareResponseDto> {
        compareCalls += leftId to rightId
        compareResult?.let { return it }
        return ApiResult.Success(
            WardrobeCompareResponseDto(
                left = sampleCompareSide(leftId, "Sol Ürün", 90, "M"),
                right = sampleCompareSide(rightId, "Sağ Ürün", 82, "L"),
                scoreDelta = 8,
                regionalDeltas = emptyList(),
                summaryTr = "Sol Ürün uyum skorunda +8 puan önde (90 vs 82).",
            ),
        )
    }

    override suspend fun clearLocalWardrobe() {
        itemsFlow.value = emptyList()
        outfitsFlow.value = emptyList()
    }

    companion object {
        fun sampleItem(
            id: String,
            title: String,
            categoryGroup: String = "upper",
            isFavorite: Boolean = false,
            fitScore: Int? = 88,
            recommendedSize: String? = "M",
        ) = WardrobeLocalItem(
            id = id,
            productId = "prod-$id",
            productHash = "hash-$id",
            categoryGroup = categoryGroup,
            title = title,
            brand = "Stylo",
            category = categoryGroup,
            fabricSummaryTr = "%100 Keten · Esnemez",
            fitScore = fitScore,
            recommendedSize = recommendedSize,
            personalNote = "",
            seasonTag = "yaz",
            isFavorite = isFavorite,
            createdAt = "2026-12-23T10:00:00Z",
            updatedAt = "2026-12-23T10:00:00Z",
        )

        fun sampleCompareSide(
            id: String,
            title: String,
            score: Int,
            size: String,
        ) = WardrobeCompareSideDto(
            wardrobeItemId = id,
            productHash = "hash-$id",
            categoryGroup = "upper",
            productSnapshot = WardrobeProductSnapshotDto(
                title = title,
                category = "upper",
            ),
            fitScore = score,
            recommendedSize = size,
            fabricSummaryTr = "%100 Pamuk",
        )
    }
}

@OptIn(ExperimentalCoroutinesApi::class)
class WardrobeViewModelTest {
    private val testDispatcher = UnconfinedTestDispatcher()
    private lateinit var gateway: FakeWardrobeGateway
    private lateinit var viewModel: WardrobeViewModel

    @Before
    fun setUp() {
        Dispatchers.setMain(testDispatcher)
        gateway = FakeWardrobeGateway()
        viewModel = WardrobeViewModel(gateway)
    }

    @After
    fun tearDown() {
        Dispatchers.resetMain()
    }

    @Test
    fun offlineSyncFailure_keepsRoomItemsVisibleWithOfflineBannerAndFilters() = runTest {
        gateway.itemsFlow.value = listOf(
            FakeWardrobeGateway.sampleItem("w1", "Keten Gömlek", "upper", isFavorite = true),
            FakeWardrobeGateway.sampleItem("w2", "Midi Elbise", "dress", isFavorite = false),
        )
        gateway.syncResult = ApiResult.Failure(
            ApiError(
                code = "NETWORK_ERROR",
                message = "İnternet bağlantısı yok.",
                requestId = "req-off",
            ),
        )

        viewModel.syncFromServer()

        val state = viewModel.uiState.value
        assertTrue(state.isOfflineMode)
        assertNull(state.errorMessage)
        assertEquals(2, state.filteredItems.size)

        viewModel.selectFilter(WardrobeFilter.DRESS)
        assertEquals(listOf("w2"), viewModel.uiState.value.filteredItems.map { it.id })

        viewModel.selectFilter(WardrobeFilter.FAVORITES)
        assertEquals(listOf("w1"), viewModel.uiState.value.filteredItems.map { it.id })
    }

    @Test
    fun toggleFavorite_optimisticallyUpdatesAndRollsBackOnRemoteError() = runTest {
        gateway.itemsFlow.value = listOf(
            FakeWardrobeGateway.sampleItem("w1", "Keten Gömlek", isFavorite = false),
        )
        gateway.updateRemoteResult = ApiResult.Failure(
            ApiError(
                code = "SERVER_ERROR",
                message = "Sunucuya ulaşılamadı.",
                requestId = "req-err",
            ),
        )

        viewModel.toggleFavorite("w1")

        // Optimistic true followed by rollback to false
        assertEquals(listOf("w1" to true, "w1" to false), gateway.favoriteTransitions)
        assertFalse(viewModel.uiState.value.allItems.first().isFavorite)
        assertEquals("Sunucuya ulaşılamadı.", viewModel.uiState.value.errorMessage)
    }

    @Test
    fun swipeDeleteAndUndo_restoresItemWithoutRemoteDeletion() = runTest {
        gateway.itemsFlow.value = listOf(
            FakeWardrobeGateway.sampleItem("w1", "Keten Gömlek"),
            FakeWardrobeGateway.sampleItem("w2", "Gabardin Pantolon", "lower"),
        )

        viewModel.stageDeleteItem("w1")
        assertEquals(listOf("w2"), viewModel.uiState.value.allItems.map { it.id })
        assertEquals("w1", viewModel.uiState.value.pendingDeletedItem?.id)

        viewModel.undoDeleteItem()
        assertEquals(2, viewModel.uiState.value.allItems.size)
        assertNull(viewModel.uiState.value.pendingDeletedItem)
        assertTrue(gateway.deletedRemoteIds.isEmpty())

        viewModel.stageDeleteItem("w1")
        viewModel.commitPendingDelete()
        assertEquals(listOf("w1"), gateway.deletedRemoteIds)
        assertEquals(listOf("w2"), viewModel.uiState.value.allItems.map { it.id })
    }
}
