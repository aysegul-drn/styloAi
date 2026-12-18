package com.styloai.app.feature.product.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.styloai.app.core.network.ApiResult
import com.styloai.app.feature.product.data.FabricComponentDto
import com.styloai.app.feature.product.data.ProductGateway
import com.styloai.app.feature.product.data.ProductSummaryDto
import com.styloai.app.feature.product.data.ProductUpdateRequestDto
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class ProductConfirmFormState(
    val title: String = "",
    val brand: String = "",
    val category: String = "",
    val fabricName: String = "",
    val fabricPct: String = "",
    val fit: String = "",
    val stretch: String = "",
)

data class ProductParseUiState(
    val linkInput: String = "",
    val isLoading: Boolean = false,
    val isSaving: Boolean = false,
    val product: ProductSummaryDto? = null,
    val form: ProductConfirmFormState = ProductConfirmFormState(),
    val errorMessage: String? = null,
    val infoMessage: String? = null,
    val confirmed: Boolean = false,
)

@HiltViewModel
class ProductParseViewModel @Inject constructor(
    private val productGateway: ProductGateway,
) : ViewModel() {

    private val _uiState = MutableStateFlow(ProductParseUiState())
    val uiState: StateFlow<ProductParseUiState> = _uiState.asStateFlow()

    fun updateLinkInput(url: String) {
        _uiState.update { it.copy(linkInput = url, errorMessage = null) }
    }

    fun updateForm(transform: (ProductConfirmFormState) -> ProductConfirmFormState) {
        _uiState.update { it.copy(form = transform(it.form), errorMessage = null, confirmed = false) }
    }

    fun parseLink(url: String = _uiState.value.linkInput) {
        val trimmed = url.trim()
        if (trimmed.isEmpty()) {
            _uiState.update { it.copy(errorMessage = "Lütfen bir ürün bağlantısı girin.") }
            return
        }
        viewModelScope.launch {
            _uiState.update {
                it.copy(
                    linkInput = trimmed,
                    isLoading = true,
                    errorMessage = null,
                    infoMessage = null,
                    confirmed = false,
                )
            }
            when (val result = productGateway.parseLink(trimmed)) {
                is ApiResult.Success -> applyParsedProduct(result.data)
                is ApiResult.Failure -> _uiState.update {
                    it.copy(isLoading = false, errorMessage = result.error.message)
                }
            }
        }
    }

    fun parseScreenshot(bytes: ByteArray, fileName: String = "screenshot.jpg", mimeType: String = "image/jpeg") {
        viewModelScope.launch {
            _uiState.update {
                it.copy(
                    isLoading = true,
                    errorMessage = null,
                    infoMessage = null,
                    confirmed = false,
                )
            }
            when (val result = productGateway.parseScreenshot(bytes, fileName, mimeType)) {
                is ApiResult.Success -> applyParsedProduct(result.data)
                is ApiResult.Failure -> _uiState.update {
                    it.copy(isLoading = false, errorMessage = result.error.message)
                }
            }
        }
    }

    fun confirmAndSave() {
        val current = _uiState.value.product ?: return
        val form = _uiState.value.form
        val fabricList = if (form.fabricName.isNotBlank()) {
            listOf(
                FabricComponentDto(
                    name = form.fabricName.trim(),
                    pct = form.fabricPct.trim().replace(',', '.').toDoubleOrNull(),
                ),
            )
        } else {
            emptyList()
        }

        val request = ProductUpdateRequestDto(
            title = form.title.trim().ifEmpty { current.title },
            brand = form.brand.trim().ifEmpty { null },
            category = form.category.trim().ifEmpty { current.category },
            fabric = fabricList,
            fit = form.fit.ifBlank { null },
            stretch = form.stretch.ifBlank { null },
        )

        viewModelScope.launch {
            _uiState.update { it.copy(isSaving = true, errorMessage = null, infoMessage = null) }
            when (val result = productGateway.updateProduct(current.id, request)) {
                is ApiResult.Success -> {
                    val updated = result.data
                    _uiState.update {
                        it.copy(
                            isSaving = false,
                            product = updated,
                            form = formFromProduct(updated),
                            confirmed = true,
                            infoMessage = "Ürün bilgileri onaylandı ve kaydedildi.",
                        )
                    }
                }
                is ApiResult.Failure -> _uiState.update {
                    it.copy(isSaving = false, errorMessage = result.error.message)
                }
            }
        }
    }

    private fun applyParsedProduct(product: ProductSummaryDto) {
        _uiState.update {
            it.copy(
                isLoading = false,
                product = product,
                form = formFromProduct(product),
                infoMessage = if (product.needsUserConfirmation) {
                    "Bazı alanlar düşük güvenle çözümlendi; lütfen kumaş ve kalıp bilgisini kontrol edin."
                } else {
                    "Ürün başarıyla çözümlendi."
                },
            )
        }
    }

    private fun formFromProduct(product: ProductSummaryDto): ProductConfirmFormState {
        val primaryFabric = product.fabric.firstOrNull()
        return ProductConfirmFormState(
            title = product.title,
            brand = product.brand.orEmpty(),
            category = product.category,
            fabricName = primaryFabric?.name.orEmpty(),
            fabricPct = primaryFabric?.pct?.let { if (it % 1.0 == 0.0) it.toInt().toString() else it.toString() }.orEmpty(),
            fit = product.fit.orEmpty(),
            stretch = product.stretch.orEmpty(),
        )
    }
}
