package com.styloai.app.feature.wardrobe.data

import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.DELETE
import retrofit2.http.GET
import retrofit2.http.PATCH
import retrofit2.http.POST
import retrofit2.http.Path
import retrofit2.http.Query

interface WardrobeApiService {

    @POST("/api/v1/wardrobe")
    suspend fun upsertWardrobeItem(
        @Body request: WardrobeUpsertRequestDto,
    ): Response<WardrobeItemResponseDto>

    @GET("/api/v1/wardrobe")
    suspend fun listWardrobeItems(
        @Query("category") category: String? = null,
        @Query("is_favorite") isFavorite: Boolean? = null,
        @Query("season_tag") seasonTag: String? = null,
        @Query("cursor") cursor: String? = null,
        @Query("limit") limit: Int = 50,
    ): Response<WardrobeListResponseDto>

    @PATCH("/api/v1/wardrobe/{item_id}")
    suspend fun updateWardrobeItem(
        @Path("item_id") itemId: String,
        @Body request: WardrobeUpdateRequestDto,
    ): Response<WardrobeItemResponseDto>

    @DELETE("/api/v1/wardrobe/{item_id}")
    suspend fun deleteWardrobeItem(
        @Path("item_id") itemId: String,
    ): Response<Unit>

    @GET("/api/v1/wardrobe/compare")
    suspend fun compareWardrobeItems(
        @Query("left_id") leftId: String,
        @Query("right_id") rightId: String,
    ): Response<WardrobeCompareResponseDto>

    @POST("/api/v1/outfits/saved")
    suspend fun createSavedOutfit(
        @Body request: SavedOutfitCreateRequestDto,
    ): Response<SavedOutfitResponseDto>

    @GET("/api/v1/outfits/saved")
    suspend fun listSavedOutfits(
        @Query("occasion") occasion: String? = null,
        @Query("is_favorite") isFavorite: Boolean? = null,
    ): Response<SavedOutfitListResponseDto>

    @DELETE("/api/v1/outfits/saved/{outfit_id}")
    suspend fun deleteSavedOutfit(
        @Path("outfit_id") outfitId: String,
    ): Response<Unit>
}
