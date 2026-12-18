package com.styloai.app.feature.product.data

import com.styloai.app.core.network.ApiResult
import com.styloai.app.core.network.ExecuteApiCallUseCase
import javax.inject.Inject
import javax.inject.Singleton
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.toRequestBody

interface ProductGateway {
    suspend fun parseLink(url: String): ApiResult<ProductSummaryDto>
    suspend fun parseScreenshot(
        bytes: ByteArray,
        fileName: String,
        mimeType: String,
    ): ApiResult<ProductSummaryDto>

    suspend fun getProduct(productId: String): ApiResult<ProductSummaryDto>
    suspend fun updateProduct(
        productId: String,
        request: ProductUpdateRequestDto,
    ): ApiResult<ProductSummaryDto>
}

@Singleton
class ProductRepository @Inject constructor(
    private val api: ProductApiService,
    private val executeApiCall: ExecuteApiCallUseCase,
) : ProductGateway {

    override suspend fun parseLink(url: String): ApiResult<ProductSummaryDto> =
        executeApiCall { api.parseLink(ProductParseLinkRequestDto(url)) }

    override suspend fun parseScreenshot(
        bytes: ByteArray,
        fileName: String,
        mimeType: String,
    ): ApiResult<ProductSummaryDto> = executeApiCall {
        val requestBody = bytes.toRequestBody(mimeType.toMediaTypeOrNull())
        val part = MultipartBody.Part.createFormData("file", fileName, requestBody)
        api.parseScreenshot(part)
    }

    override suspend fun getProduct(productId: String): ApiResult<ProductSummaryDto> =
        executeApiCall { api.getProduct(productId) }

    override suspend fun updateProduct(
        productId: String,
        request: ProductUpdateRequestDto,
    ): ApiResult<ProductSummaryDto> = executeApiCall { api.updateProduct(productId, request) }
}
