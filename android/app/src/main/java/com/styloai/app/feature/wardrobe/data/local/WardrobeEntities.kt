package com.styloai.app.feature.wardrobe.data.local

import androidx.room.ColumnInfo
import androidx.room.Entity
import androidx.room.Index
import androidx.room.PrimaryKey

@Entity(
    tableName = "wardrobe_items",
    indices = [
        Index(value = ["product_hash"], unique = true),
        Index(value = ["category_group"]),
        Index(value = ["is_favorite"]),
        Index(value = ["updated_at"]),
    ],
)
data class WardrobeItemEntity(
    @PrimaryKey
    @ColumnInfo(name = "id")
    val id: String,
    @ColumnInfo(name = "product_id")
    val productId: String? = null,
    @ColumnInfo(name = "product_hash")
    val productHash: String,
    @ColumnInfo(name = "category_group")
    val categoryGroup: String,
    @ColumnInfo(name = "title")
    val title: String,
    @ColumnInfo(name = "brand")
    val brand: String? = null,
    @ColumnInfo(name = "category")
    val category: String,
    @ColumnInfo(name = "image_url")
    val imageUrl: String? = null,
    @ColumnInfo(name = "price")
    val price: Double? = null,
    @ColumnInfo(name = "currency")
    val currency: String? = null,
    @ColumnInfo(name = "fabric_summary_tr")
    val fabricSummaryTr: String = "",
    @ColumnInfo(name = "fit")
    val fit: String? = null,
    @ColumnInfo(name = "stretch")
    val stretch: String? = null,
    @ColumnInfo(name = "fit_report_id")
    val fitReportId: String? = null,
    @ColumnInfo(name = "fit_score")
    val fitScore: Int? = null,
    @ColumnInfo(name = "recommended_size")
    val recommendedSize: String? = null,
    @ColumnInfo(name = "alternative_size")
    val alternativeSize: String? = null,
    @ColumnInfo(name = "is_estimated_chart")
    val isEstimatedChart: Boolean = false,
    @ColumnInfo(name = "size_advice")
    val sizeAdvice: String = "",
    @ColumnInfo(name = "warnings_json")
    val warningsJson: String = "[]",
    @ColumnInfo(name = "region_fit_json")
    val regionFitJson: String = "{}",
    @ColumnInfo(name = "latest_tryon_job_id")
    val latestTryOnJobId: String? = null,
    @ColumnInfo(name = "personal_note")
    val personalNote: String = "",
    @ColumnInfo(name = "season_tag")
    val seasonTag: String = "mevsimlik",
    @ColumnInfo(name = "is_favorite")
    val isFavorite: Boolean = false,
    @ColumnInfo(name = "created_at")
    val createdAt: String,
    @ColumnInfo(name = "updated_at")
    val updatedAt: String,
)

@Entity(
    tableName = "saved_outfits",
    indices = [
        Index(value = ["anchor_wardrobe_item_id"]),
        Index(value = ["created_at"]),
    ],
)
data class SavedOutfitEntity(
    @PrimaryKey
    @ColumnInfo(name = "id")
    val id: String,
    @ColumnInfo(name = "title")
    val title: String,
    @ColumnInfo(name = "anchor_wardrobe_item_id")
    val anchorWardrobeItemId: String,
    @ColumnInfo(name = "anchor_title")
    val anchorTitle: String? = null,
    @ColumnInfo(name = "anchor_category_group")
    val anchorCategoryGroup: String? = null,
    @ColumnInfo(name = "suggestions_json")
    val suggestionsJson: String = "[]",
    @ColumnInfo(name = "occasion")
    val occasion: String = "casual",
    @ColumnInfo(name = "is_favorite")
    val isFavorite: Boolean = false,
    @ColumnInfo(name = "created_at")
    val createdAt: String,
)
