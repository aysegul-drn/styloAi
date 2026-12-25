package com.styloai.app.feature.wardrobe.data.local

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import androidx.room.Transaction
import kotlinx.coroutines.flow.Flow

@Dao
interface WardrobeDao {

    @Query("SELECT * FROM wardrobe_items ORDER BY updated_at DESC, id DESC")
    fun observeWardrobeItems(): Flow<List<WardrobeItemEntity>>

    @Query("SELECT * FROM wardrobe_items ORDER BY updated_at DESC, id DESC")
    suspend fun getWardrobeItemsOnce(): List<WardrobeItemEntity>

    @Query("SELECT * FROM wardrobe_items WHERE id = :itemId LIMIT 1")
    suspend fun getWardrobeItemById(itemId: String): WardrobeItemEntity?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertWardrobeItem(item: WardrobeItemEntity)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertWardrobeItems(items: List<WardrobeItemEntity>)

    @Query("UPDATE wardrobe_items SET is_favorite = :isFavorite, updated_at = :updatedAt WHERE id = :itemId")
    suspend fun updateFavorite(itemId: String, isFavorite: Boolean, updatedAt: String)

    @Query(
        "UPDATE wardrobe_items SET personal_note = :personalNote, season_tag = :seasonTag, updated_at = :updatedAt WHERE id = :itemId",
    )
    suspend fun updateNoteAndSeason(
        itemId: String,
        personalNote: String,
        seasonTag: String,
        updatedAt: String,
    )

    @Query("DELETE FROM wardrobe_items WHERE id = :itemId")
    suspend fun deleteWardrobeItemById(itemId: String)

    @Query("DELETE FROM wardrobe_items")
    suspend fun clearAllWardrobeItems()

    @Transaction
    suspend fun replaceAllWardrobeItems(items: List<WardrobeItemEntity>) {
        clearAllWardrobeItems()
        if (items.isNotEmpty()) {
            upsertWardrobeItems(items)
        }
    }

    @Query("SELECT * FROM saved_outfits ORDER BY created_at DESC, id DESC")
    fun observeSavedOutfits(): Flow<List<SavedOutfitEntity>>

    @Query("SELECT * FROM saved_outfits ORDER BY created_at DESC, id DESC")
    suspend fun getSavedOutfitsOnce(): List<SavedOutfitEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertSavedOutfit(outfit: SavedOutfitEntity)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertSavedOutfits(outfits: List<SavedOutfitEntity>)

    @Query("DELETE FROM saved_outfits WHERE id = :outfitId")
    suspend fun deleteSavedOutfitById(outfitId: String)

    @Query("DELETE FROM saved_outfits WHERE anchor_wardrobe_item_id = :anchorId")
    suspend fun deleteSavedOutfitsByAnchorId(anchorId: String)

    @Query("DELETE FROM saved_outfits")
    suspend fun clearAllSavedOutfits()

    @Transaction
    suspend fun replaceAllSavedOutfits(outfits: List<SavedOutfitEntity>) {
        clearAllSavedOutfits()
        if (outfits.isNotEmpty()) {
            upsertSavedOutfits(outfits)
        }
    }
}
