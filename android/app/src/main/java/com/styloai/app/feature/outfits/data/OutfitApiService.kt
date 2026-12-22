package com.styloai.app.feature.outfits.data

import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.POST

interface OutfitApiService {
    @POST("/api/v1/outfits/recommend")
    suspend fun recommendOutfits(
        @Body request: OutfitRecommendRequestDto,
    ): Response<OutfitRecommendResponseDto>
}
