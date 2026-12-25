package com.styloai.app.feature.wardrobe.data.local

import androidx.room.Database
import androidx.room.RoomDatabase

@Database(
    entities = [
        WardrobeItemEntity::class,
        SavedOutfitEntity::class,
    ],
    version = 1,
    exportSchema = false,
)
abstract class WardrobeDatabase : RoomDatabase() {
    abstract fun wardrobeDao(): WardrobeDao

    companion object {
        const val DATABASE_NAME = "styloai_wardrobe.db"
    }
}
