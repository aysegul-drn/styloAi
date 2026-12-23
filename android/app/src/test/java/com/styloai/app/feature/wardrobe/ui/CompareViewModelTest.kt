package com.styloai.app.feature.wardrobe.ui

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
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class CompareViewModelTest {
    private val testDispatcher = UnconfinedTestDispatcher()
    private lateinit var gateway: FakeWardrobeGateway
    private lateinit var viewModel: CompareViewModel

    @Before
    fun setUp() {
        Dispatchers.setMain(testDispatcher)
        gateway = FakeWardrobeGateway()
        gateway.itemsFlow.value = listOf(
            FakeWardrobeGateway.sampleItem("w1", "Keten Gömlek"),
            FakeWardrobeGateway.sampleItem("w2", "Poplin Gömlek"),
            FakeWardrobeGateway.sampleItem("w3", "Viskon Bluz"),
        )
        viewModel = CompareViewModel(gateway)
    }

    @After
    fun tearDown() {
        Dispatchers.resetMain()
    }

    @Test
    fun toggleCandidate_selectsTwoDistinctItemsAndTriggersCompare() = runTest {
        viewModel.toggleCandidate("w1")
        assertEquals(listOf("w1"), viewModel.uiState.value.selectedIds)
        assertFalse(viewModel.uiState.value.canCompare)
        assertNull(viewModel.uiState.value.comparison)

        viewModel.toggleCandidate("w2")
        assertEquals(listOf("w1", "w2"), viewModel.uiState.value.selectedIds)
        assertTrue(viewModel.uiState.value.canCompare)
        assertNotNull(viewModel.uiState.value.comparison)
        assertEquals(8, viewModel.uiState.value.comparison?.scoreDelta)
        assertEquals(listOf("w1" to "w2"), gateway.compareCalls)

        // Selecting a 3rd item replaces the right side and triggers a fresh compare
        viewModel.toggleCandidate("w3")
        assertEquals(listOf("w1", "w3"), viewModel.uiState.value.selectedIds)
        assertEquals(listOf("w1" to "w2", "w1" to "w3"), gateway.compareCalls)

        // Swapping sides flips left/right order
        viewModel.swapSides()
        assertEquals(listOf("w3", "w1"), viewModel.uiState.value.selectedIds)
        assertEquals("w3" to "w1", gateway.compareCalls.last())
    }

    @Test
    fun initializePair_sameIdShowsValidationErrorWithoutCallingGateway() = runTest {
        viewModel.initializePair("w1", "w1")

        val state = viewModel.uiState.value
        assertFalse(state.canCompare)
        assertNull(state.comparison)
        assertTrue(state.errorMessage.orEmpty().contains("farklı"))
        assertTrue(gateway.compareCalls.isEmpty())
    }

    @Test
    fun initializePair_distinctIdsLoadsComparisonImmediately() = runTest {
        viewModel.initializePair("w1", "w2")

        val state = viewModel.uiState.value
        assertTrue(state.canCompare)
        assertNotNull(state.comparison)
        assertNull(state.errorMessage)
        assertEquals("M", state.comparison?.left?.recommendedSize)
        assertEquals("L", state.comparison?.right?.recommendedSize)
    }
}
