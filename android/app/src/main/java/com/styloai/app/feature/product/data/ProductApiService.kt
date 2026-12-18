package com.styloai.app.feature.product.data

import okhttp3.MultipartBody
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.Multipart
import retrofit2.http.PATCH
import retrofit2.http.POST
import retrofit2.http.Part
import retrofit2.http.Path

interface ProductApiService {
    @POST("/api/v1/products/parse-link")
    suspend fun parseLink(@Body body: ProductParseLinkRequestDto): ProductSummaryDto

    @Multipart
    @POST("/api/v1/products/parse-screenshot")
    suspend fun parseScreenshot(@Part file: MultipartBody.Part): ProductSummaryDto

    @GET("/api/v1/products/{product_id}")
    suspend fun getProduct(@Path("product_id") productId: String): ProductSummaryDto

    @PATCH("/api/v1/products/{product_id}")
    suspend fun updateProduct(
        @Path("product_id") productId: String,
        @Body body: ProductUpdateRequestDto,
    ): ProductSummaryDto
}
