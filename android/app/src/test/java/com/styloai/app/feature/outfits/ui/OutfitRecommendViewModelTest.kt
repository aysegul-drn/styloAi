package com.styloai.app.feature.outfits.ui

import com.styloai.app.core.network.ApiError
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.outfits.data.OutfitGateway
import com.styloai.app.feature.outfits.data.OutfitMarketplaceLinkDto
import com.styloai.app.feature.outfits.data.OutfitRecommendResponseDto
import com.styloai.app.feature.outfits.data.OutfitSuggestionCardDto
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

private class FakeOutfitGateway : OutfitGateway {
    var calls: Int = 0
    val requestedOccasions = mutableListOf<String>()
    var nextError: ApiError? = null

    override suspend fun recommendOutfits(
        productHash: String,
        occasion: String,
        dominantColor: String?,
        season: String?,
    ): ApiResult<OutfitRecommendResponseDto> {
        calls += 1
        requestedOccasions += occasion
        nextError?.let { return ApiResult.Failure(it) }
        return ApiResult.Success(
            OutfitRecommendResponseDto(
                productHash = productHash,
                anchorCategory = "upper",
                dominantColor = "lacivert",
                anchorHex = "#1F2F4E",
                occasion = occasion,
                season = "mevsimlik",
                querySource = "fallback",
                cacheHit = false,
                items = listOf(
                    OutfitSuggestionCardDto(
                        slot = "lower",
                        categoryLabelTr = "Pantolon",
                        harmonyType = "capsule_neutral",
                        harmonyLabelTr = "Lacivert & Ekru Kapsül Uyumu",
                        targetColors = listOf("ekru", "toprak"),
                        primaryHex = "#F3EDE2",
                        searchQueryTr = "ekru gabardin yüksek bel pantolon",
                        rationaleTr = "Dengeli bir kapsül görünümü sunar.",
                        priceDisplay = "Fiyatı mağazada gör",
                        isAffiliate = true,
                        affiliateDisclosureTr = "İş birliği bağlantısı",
                        marketplaceLinks = listOf(
                            OutfitMarketplaceLinkDto(
                                storeId = "trendyol",
                                storeName = "Trendyol",
                                appDeepLink = "ty://?Page=Search&Query=ekru+pantolon",
                                webFallbackUrl = "https://www.trendyol.com/sr?q=ekru+pantolon",
                                isAffiliate = true,
                                affiliateDisclosureTr = "İş birliği bağlantısı",
                                priceDisplay = "Fiyatı mağazada gör",
                            ),
                        ),
                    ),
                ),
            ),
        )
    }
}

@OptIn(ExperimentalCoroutinesApi::class)
class OutfitRecommendViewModelTest {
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
    fun loadForProduct_loadsCasualAndCachesPerOccasion() = runTest {
        val gateway = FakeOutfitGateway()
        val viewModel = OutfitRecommendViewModel(gateway)

        viewModel.loadForProduct("hash-123")
        val initial = viewModel.uiState.value
        assertEquals(OutfitOccasionOption.CASUAL, initial.selectedOccasion)
        assertNotNull(initial.response)
        assertEquals(1, gateway.calls)

        // Switching to Office triggers a new request
        viewModel.selectOccasion(OutfitOccasionOption.OFFICE)
        assertEquals(OutfitOccasionOption.OFFICE, viewModel.uiState.value.selectedOccasion)
        assertEquals("office", viewModel.uiState.value.response?.occasion)
        assertEquals(2, gateway.calls)

        // Switching back to Casual serves from in-memory ViewModel cache
        viewModel.selectOccasion(OutfitOccasionOption.CASUAL)
        assertEquals(OutfitOccasionOption.CASUAL, viewModel.uiState.value.selectedOccasion)
        assertEquals(true, viewModel.uiState.value.response?.cacheHit)
        assertEquals(2, gateway.calls)
    }

    @Test
    fun loadForProduct_failureSetsTurkishErrorMessage() = runTest {
        val gateway = FakeOutfitGateway().apply {
            nextError = ApiError(
                code = "NETWORK_ERROR",
                message = "Bağlantı kurulamadı.",
                requestId = "req-1",
            )
        }
        val viewModel = OutfitRecommendViewModel(gateway)

        viewModel.loadForProduct("hash-999")
        val state = viewModel.uiState.value
        assertNull(state.response)
        assertEquals("Bağlantı kurulamadı.", state.errorMessage)
        assertTrue(!state.isLoading)
    }

    @Test
    fun loadForProduct_newProductResetsCacheAndOccasion() = runTest {
        val gateway = FakeOutfitGateway()
        val viewModel = OutfitRecommendViewModel(gateway)

        viewModel.loadForProduct("hash-A")
        viewModel.selectOccasion(OutfitOccasionOption.EVENING)
        assertEquals(2, gateway.calls)

        viewModel.loadForProduct("hash-B")
        assertEquals("hash-B", viewModel.uiState.value.productHash)
        assertEquals(OutfitOccasionOption.CASUAL, viewModel.uiState.value.selectedOccasion)
        assertEquals(3, gateway.calls)
    }
}
