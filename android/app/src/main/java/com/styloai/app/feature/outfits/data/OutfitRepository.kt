package com.styloai.app.feature.outfits.data

import com.styloai.app.core.network.ApiResult
import com.styloai.app.core.network.ExecuteApiCallUseCase
import javax.inject.Inject
import javax.inject.Singleton
import retrofit2.HttpException

interface OutfitGateway {
    suspend fun recommendOutfits(
        productHash: String,
        occasion: String = "casual",
        dominantColor: String? = null,
        season: String? = null,
    ): ApiResult<OutfitRecommendResponseDto>
}

@Singleton
class OutfitRepository @Inject constructor(
    private val api: OutfitApiService,
    private val executeApiCall: ExecuteApiCallUseCase,
) : OutfitGateway {

    private val memoryCache = mutableMapOf<String, OutfitRecommendResponseDto>()

    override suspend fun recommendOutfits(
        productHash: String,
        occasion: String,
        dominantColor: String?,
        season: String?,
    ): ApiResult<OutfitRecommendResponseDto> {
        val cacheKey = "$productHash:$occasion:${season.orEmpty()}"
        memoryCache[cacheKey]?.let { cached ->
            return ApiResult.Success(cached.copy(cacheHit = true))
        }

        val result = executeApiCall {
            val response = api.recommendOutfits(
                OutfitRecommendRequestDto(
                    productHash = productHash,
                    dominantColor = dominantColor,
                    occasion = occasion,
                    season = season,
                ),
            )
            if (!response.isSuccessful) {
                throw HttpException(response)
            }
            response.body() ?: throw HttpException(response)
        }

        if (result is ApiResult.Success) {
            memoryCache[cacheKey] = result.data
        }
        return result
    }
}
