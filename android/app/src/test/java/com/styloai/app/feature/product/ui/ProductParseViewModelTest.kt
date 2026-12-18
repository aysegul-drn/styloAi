package com.styloai.app.feature.product.ui

import com.styloai.app.core.network.ApiError
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.product.data.FabricComponentDto
import com.styloai.app.feature.product.data.ProductGateway
import com.styloai.app.feature.product.data.ProductSummaryDto
import com.styloai.app.feature.product.data.ProductUpdateRequestDto
import com.styloai.app.feature.product.domain.ExtractSharedProductInputUseCase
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

private class FakeProductGateway : ProductGateway {
    var lastUpdatedRequest: ProductUpdateRequestDto? = null
    var failNext: Boolean = false

    private val baseProduct = ProductSummaryDto(
        id = "prod-1",
        productHash = "hash-1",
        title = "Ekru Oversize Tişört",
        brand = "Mavi",
        category = "tisort",
        fabric = emptyList(),
        fit = null,
        stretch = null,
        source = "screenshot_vision",
        confidence = 0.58,
        needsUserConfirmation = true,
        missingFields = listOf("fabric", "fit"),
        cacheHit = false,
        updatedAt = "2026-12-18T10:00:00Z",
    )

    override suspend fun parseLink(url: String): ApiResult<ProductSummaryDto> {
        if (failNext) {
            return ApiResult.Failure(ApiError("SSRF_BLOCKED", "Engellendi", "req-1"))
        }
        return ApiResult.Success(
            baseProduct.copy(
                source = "link_jsonld",
                confidence = 0.92,
                needsUserConfirmation = false,
                missingFields = emptyList(),
                fabric = listOf(FabricComponentDto("Pamuk", 100.0)),
                fit = "regular",
            ),
        )
    }

    override suspend fun parseScreenshot(
        bytes: ByteArray,
        fileName: String,
        mimeType: String,
    ): ApiResult<ProductSummaryDto> = ApiResult.Success(baseProduct)

    override suspend fun getProduct(productId: String): ApiResult<ProductSummaryDto> =
        ApiResult.Success(baseProduct)

    override suspend fun updateProduct(
        productId: String,
        request: ProductUpdateRequestDto,
    ): ApiResult<ProductSummaryDto> {
        lastUpdatedRequest = request
        return ApiResult.Success(
            baseProduct.copy(
                title = request.title ?: baseProduct.title,
                fabric = request.fabric ?: emptyList(),
                fit = request.fit,
                stretch = request.stretch,
                source = "user_edited",
                confidence = 1.0,
                needsUserConfirmation = false,
                missingFields = emptyList(),
            ),
        )
    }
}

@OptIn(ExperimentalCoroutinesApi::class)
class ProductParseViewModelTest {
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
    fun extractSharedHttpsUrlFromMarketplaceText() {
        val shared = "Harika bir ürün buldum! https://www.trendyol.com/mavi/tisort-p-123, göz at"
        assertEquals(
            "https://www.trendyol.com/mavi/tisort-p-123",
            ExtractSharedProductInputUseCase.extractFirstHttpsUrl(shared),
        )
        assertNull(ExtractSharedProductInputUseCase.extractFirstHttpsUrl("http://insecure.local/x"))
    }

    @Test
    fun parseScreenshotThenEditAndConfirmUpdatesProduct() = runTest {
        val gateway = FakeProductGateway()
        val vm = ProductParseViewModel(gateway)

        vm.parseScreenshot(byteArrayOf(1, 2, 3), "shot.png", "image/png")
        val afterParse = vm.uiState.value
        assertNotNull(afterParse.product)
        assertTrue(afterParse.product!!.needsUserConfirmation)
        assertFalse(afterParse.confirmed)

        vm.updateForm {
            it.copy(
                fabricName = "Pamuk",
                fabricPct = "95",
                fit = "oversize",
                stretch = "low",
            )
        }
        vm.confirmAndSave()

        val afterSave = vm.uiState.value
        assertTrue(afterSave.confirmed)
        assertEquals("oversize", gateway.lastUpdatedRequest?.fit)
        assertEquals("Pamuk", gateway.lastUpdatedRequest?.fabric?.firstOrNull()?.name)
        assertEquals(95.0, gateway.lastUpdatedRequest?.fabric?.firstOrNull()?.pct)
        assertEquals("user_edited", afterSave.product?.source)
    }

    @Test
    fun parseLinkSetsErrorMessageOnFailure() = runTest {
        val gateway = FakeProductGateway().apply { failNext = true }
        val vm = ProductParseViewModel(gateway)

        vm.parseLink("https://evil.example.com/item")
        assertEquals("Engellendi", vm.uiState.value.errorMessage)
        assertNull(vm.uiState.value.product)
    }
}
