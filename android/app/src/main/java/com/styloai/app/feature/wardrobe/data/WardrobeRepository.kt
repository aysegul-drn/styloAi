package com.styloai.app.feature.wardrobe.data

import com.squareup.moshi.Moshi
import com.squareup.moshi.Types
import com.styloai.app.R
import com.styloai.app.core.localization.JvmStringsXmlResolver
import com.styloai.app.core.localization.StringResolver
import com.styloai.app.core.network.ApiResult
import com.styloai.app.core.network.ExecuteApiCallUseCase
import com.styloai.app.feature.fit.data.FitWarningItemDto
import com.styloai.app.feature.fit.data.RegionFitDetailDto
import com.styloai.app.feature.outfits.data.OutfitSuggestionCardDto
import com.styloai.app.feature.product.data.FabricComponentDto
import com.styloai.app.feature.wardrobe.data.local.SavedOutfitEntity
import com.styloai.app.feature.wardrobe.data.local.WardrobeDao
import com.styloai.app.feature.wardrobe.data.local.WardrobeItemEntity
import java.time.Instant
import javax.inject.Inject
import javax.inject.Singleton
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import retrofit2.HttpException

data class WardrobeLocalItem(
    val id: String,
    val productId: String? = null,
    val productHash: String,
    val categoryGroup: String,
    val title: String,
    val brand: String? = null,
    val category: String,
    val imageUrl: String? = null,
    val price: Double? = null,
    val currency: String? = null,
    val fabricSummaryTr: String = "",
    val fit: String? = null,
    val stretch: String? = null,
    val fitReportId: String? = null,
    val fitScore: Int? = null,
    val recommendedSize: String? = null,
    val alternativeSize: String? = null,
    val isEstimatedChart: Boolean = false,
    val sizeAdvice: String = "",
    val warnings: List<FitWarningItemDto> = emptyList(),
    val regionFit: Map<String, RegionFitDetailDto> = emptyMap(),
    val latestTryOnJobId: String? = null,
    val personalNote: String = "",
    val seasonTag: String = "mevsimlik",
    val isFavorite: Boolean = false,
    val createdAt: String,
    val updatedAt: String,
)

data class SavedOutfitLocalItem(
    val id: String,
    val title: String,
    val anchorWardrobeItemId: String,
    val anchorTitle: String? = null,
    val anchorCategoryGroup: String? = null,
    val suggestions: List<OutfitSuggestionCardDto> = emptyList(),
    val occasion: String = "casual",
    val isFavorite: Boolean = false,
    val createdAt: String,
)

interface WardrobeLocalCleaner {
    suspend fun clearLocalWardrobe()
}

object NoOpWardrobeLocalCleaner : WardrobeLocalCleaner {
    override suspend fun clearLocalWardrobe() = Unit
}

interface WardrobeGateway : WardrobeLocalCleaner {
    fun observeWardrobeItems(): Flow<List<WardrobeLocalItem>>
    fun observeSavedOutfits(): Flow<List<SavedOutfitLocalItem>>
    suspend fun syncWithServer(): ApiResult<Unit>
    suspend fun upsertWardrobeItem(request: WardrobeUpsertRequestDto): ApiResult<WardrobeLocalItem>
    suspend fun setLocalFavorite(itemId: String, isFavorite: Boolean)
    suspend fun updateWardrobeItemRemote(
        itemId: String,
        request: WardrobeUpdateRequestDto,
    ): ApiResult<WardrobeLocalItem>
    suspend fun removeLocalItem(itemId: String)
    suspend fun restoreLocalItem(item: WardrobeLocalItem)
    suspend fun deleteWardrobeItemRemote(itemId: String): ApiResult<Unit>
    suspend fun saveOutfit(request: SavedOutfitCreateRequestDto): ApiResult<SavedOutfitLocalItem>
    suspend fun deleteSavedOutfit(outfitId: String): ApiResult<Unit>
    suspend fun compareWardrobeItems(
        leftId: String,
        rightId: String,
    ): ApiResult<WardrobeCompareResponseDto>
}

@Singleton
class WardrobeRepository @Inject constructor(
    private val api: WardrobeApiService,
    private val dao: WardrobeDao,
    private val executeApiCall: ExecuteApiCallUseCase,
    moshi: Moshi,
    private val strings: StringResolver,
) : WardrobeGateway {

    constructor(
        api: WardrobeApiService,
        dao: WardrobeDao,
        executeApiCall: ExecuteApiCallUseCase,
        moshi: Moshi,
    ) : this(api, dao, executeApiCall, moshi, JvmStringsXmlResolver)

    private val warningsAdapter = moshi.adapter<List<FitWarningItemDto>>(
        Types.newParameterizedType(List::class.java, FitWarningItemDto::class.java),
    )
    private val regionFitAdapter = moshi.adapter<Map<String, RegionFitDetailDto>>(
        Types.newParameterizedType(
            Map::class.java,
            String::class.java,
            RegionFitDetailDto::class.java,
        ),
    )
    private val suggestionsAdapter = moshi.adapter<List<OutfitSuggestionCardDto>>(
        Types.newParameterizedType(List::class.java, OutfitSuggestionCardDto::class.java),
    )

    override fun observeWardrobeItems(): Flow<List<WardrobeLocalItem>> =
        dao.observeWardrobeItems().map { rows -> rows.map(::entityToDomain) }

    override fun observeSavedOutfits(): Flow<List<SavedOutfitLocalItem>> =
        dao.observeSavedOutfits().map { rows -> rows.map(::outfitEntityToDomain) }

    override suspend fun syncWithServer(): ApiResult<Unit> {
        val allRemoteItems = mutableListOf<WardrobeItemResponseDto>()
        var nextCursor: String? = null
        var safetyPages = 0

        while (safetyPages < 20) {
            safetyPages += 1
            val pageResult = executeApiCall {
                val resp = api.listWardrobeItems(cursor = nextCursor, limit = 50)
                if (!resp.isSuccessful) throw HttpException(resp)
                resp.body() ?: throw HttpException(resp)
            }
            when (pageResult) {
                is ApiResult.Success -> {
                    allRemoteItems += pageResult.data.items
                    if (pageResult.data.hasMore && !pageResult.data.nextCursor.isNullOrBlank()) {
                        nextCursor = pageResult.data.nextCursor
                    } else {
                        break
                    }
                }
                is ApiResult.Failure -> return ApiResult.Failure(pageResult.error)
            }
        }

        dao.replaceAllWardrobeItems(allRemoteItems.map(::dtoToEntity))

        val outfitsResult = executeApiCall {
            val resp = api.listSavedOutfits()
            if (!resp.isSuccessful) throw HttpException(resp)
            resp.body() ?: throw HttpException(resp)
        }
        return when (outfitsResult) {
            is ApiResult.Success -> {
                dao.replaceAllSavedOutfits(outfitsResult.data.items.map(::outfitDtoToEntity))
                ApiResult.Success(Unit)
            }
            is ApiResult.Failure -> ApiResult.Failure(outfitsResult.error)
        }
    }

    override suspend fun upsertWardrobeItem(
        request: WardrobeUpsertRequestDto,
    ): ApiResult<WardrobeLocalItem> {
        val result = executeApiCall {
            val resp = api.upsertWardrobeItem(request)
            if (!resp.isSuccessful) throw HttpException(resp)
            resp.body() ?: throw HttpException(resp)
        }
        return when (result) {
            is ApiResult.Success -> {
                val entity = dtoToEntity(result.data)
                dao.upsertWardrobeItem(entity)
                ApiResult.Success(entityToDomain(entity))
            }
            is ApiResult.Failure -> ApiResult.Failure(result.error)
        }
    }

    override suspend fun setLocalFavorite(itemId: String, isFavorite: Boolean) {
        dao.updateFavorite(itemId, isFavorite, Instant.now().toString())
    }

    override suspend fun updateWardrobeItemRemote(
        itemId: String,
        request: WardrobeUpdateRequestDto,
    ): ApiResult<WardrobeLocalItem> {
        val result = executeApiCall {
            val resp = api.updateWardrobeItem(itemId, request)
            if (!resp.isSuccessful) throw HttpException(resp)
            resp.body() ?: throw HttpException(resp)
        }
        return when (result) {
            is ApiResult.Success -> {
                val entity = dtoToEntity(result.data)
                dao.upsertWardrobeItem(entity)
                ApiResult.Success(entityToDomain(entity))
            }
            is ApiResult.Failure -> ApiResult.Failure(result.error)
        }
    }

    override suspend fun removeLocalItem(itemId: String) {
        dao.deleteWardrobeItemById(itemId)
    }

    override suspend fun restoreLocalItem(item: WardrobeLocalItem) {
        dao.upsertWardrobeItem(domainToEntity(item))
    }

    override suspend fun deleteWardrobeItemRemote(itemId: String): ApiResult<Unit> {
        val result = executeApiCall {
            val resp = api.deleteWardrobeItem(itemId)
            if (!resp.isSuccessful) throw HttpException(resp)
            Unit
        }
        if (result is ApiResult.Success) {
            dao.deleteSavedOutfitsByAnchorId(itemId)
            dao.deleteWardrobeItemById(itemId)
        }
        return result
    }

    override suspend fun saveOutfit(
        request: SavedOutfitCreateRequestDto,
    ): ApiResult<SavedOutfitLocalItem> {
        val result = executeApiCall {
            val resp = api.createSavedOutfit(request)
            if (!resp.isSuccessful) throw HttpException(resp)
            resp.body() ?: throw HttpException(resp)
        }
        return when (result) {
            is ApiResult.Success -> {
                val entity = outfitDtoToEntity(result.data)
                dao.upsertSavedOutfit(entity)
                ApiResult.Success(outfitEntityToDomain(entity))
            }
            is ApiResult.Failure -> ApiResult.Failure(result.error)
        }
    }

    override suspend fun deleteSavedOutfit(outfitId: String): ApiResult<Unit> {
        val result = executeApiCall {
            val resp = api.deleteSavedOutfit(outfitId)
            if (!resp.isSuccessful) throw HttpException(resp)
            Unit
        }
        if (result is ApiResult.Success) {
            dao.deleteSavedOutfitById(outfitId)
        }
        return result
    }

    override suspend fun compareWardrobeItems(
        leftId: String,
        rightId: String,
    ): ApiResult<WardrobeCompareResponseDto> {
        val remote = executeApiCall {
            val resp = api.compareWardrobeItems(leftId = leftId, rightId = rightId)
            if (!resp.isSuccessful) throw HttpException(resp)
            resp.body() ?: throw HttpException(resp)
        }
        if (remote is ApiResult.Success) {
            return remote
        }

        // Offline fallback: synthesize text comparison from local Room cache when network is unavailable
        if (remote is ApiResult.Failure && remote.error.code == "NETWORK_ERROR") {
            val leftEntity = dao.getWardrobeItemById(leftId)
            val rightEntity = dao.getWardrobeItemById(rightId)
            if (leftEntity != null && rightEntity != null && leftId != rightId) {
                return ApiResult.Success(
                    buildOfflineComparison(
                        left = entityToDomain(leftEntity),
                        right = entityToDomain(rightEntity),
                    ),
                )
            }
        }
        return remote
    }

    override suspend fun clearLocalWardrobe() {
        dao.clearAllSavedOutfits()
        dao.clearAllWardrobeItems()
    }

    private fun formatFabricSummary(
        fabric: List<FabricComponentDto>,
        stretch: String?,
    ): String {
        val parts = mutableListOf<String>()
        if (fabric.isNotEmpty()) {
            parts += fabric.take(3).joinToString(", ") { comp ->
                val pct = comp.pct
                if (pct != null) {
                    val formatted = if (pct % 1.0 == 0.0) pct.toInt().toString() else pct.toString()
                    "%$formatted ${comp.name}"
                } else {
                    comp.name
                }
            }
        } else {
            parts += strings.get(R.string.wardrobe_fabric_unspecified)
        }
        stretch?.let {
            val stretchTr = when (it) {
                "none" -> strings.get(R.string.wardrobe_stretch_none)
                "low" -> strings.get(R.string.wardrobe_stretch_low)
                "high" -> strings.get(R.string.wardrobe_stretch_high)
                else -> it
            }
            parts += stretchTr
        }
        return parts.joinToString(" · ")
    }

    private fun dtoToEntity(dto: WardrobeItemResponseDto): WardrobeItemEntity {
        val snap = dto.productSnapshot
        val fit = dto.fitSummary
        return WardrobeItemEntity(
            id = dto.id,
            productId = dto.productId ?: snap.productId,
            productHash = dto.productHash,
            categoryGroup = dto.categoryGroup,
            title = snap.title,
            brand = snap.brand,
            category = snap.category,
            imageUrl = snap.imageUrl,
            price = snap.price,
            currency = snap.currency,
            fabricSummaryTr = formatFabricSummary(snap.fabric, snap.stretch),
            fit = snap.fit,
            stretch = snap.stretch,
            fitReportId = dto.fitReportId ?: fit?.reportId,
            fitScore = fit?.score,
            recommendedSize = fit?.recommendedSize,
            alternativeSize = fit?.alternativeSize,
            isEstimatedChart = fit?.isEstimatedChart ?: false,
            sizeAdvice = fit?.sizeAdvice.orEmpty(),
            warningsJson = warningsAdapter.toJson(fit?.warnings.orEmpty()),
            regionFitJson = regionFitAdapter.toJson(fit?.regionFit.orEmpty()),
            latestTryOnJobId = dto.latestTryOnJobId,
            personalNote = dto.personalNote,
            seasonTag = dto.seasonTag,
            isFavorite = dto.isFavorite,
            createdAt = dto.createdAt,
            updatedAt = dto.updatedAt,
        )
    }

    private fun entityToDomain(entity: WardrobeItemEntity): WardrobeLocalItem {
        val warnings = runCatching {
            warningsAdapter.fromJson(entity.warningsJson).orEmpty()
        }.getOrDefault(emptyList())
        val regionFit = runCatching {
            regionFitAdapter.fromJson(entity.regionFitJson).orEmpty()
        }.getOrDefault(emptyMap())

        return WardrobeLocalItem(
            id = entity.id,
            productId = entity.productId,
            productHash = entity.productHash,
            categoryGroup = entity.categoryGroup,
            title = entity.title,
            brand = entity.brand,
            category = entity.category,
            imageUrl = entity.imageUrl,
            price = entity.price,
            currency = entity.currency,
            fabricSummaryTr = entity.fabricSummaryTr,
            fit = entity.fit,
            stretch = entity.stretch,
            fitReportId = entity.fitReportId,
            fitScore = entity.fitScore,
            recommendedSize = entity.recommendedSize,
            alternativeSize = entity.alternativeSize,
            isEstimatedChart = entity.isEstimatedChart,
            sizeAdvice = entity.sizeAdvice,
            warnings = warnings,
            regionFit = regionFit,
            latestTryOnJobId = entity.latestTryOnJobId,
            personalNote = entity.personalNote,
            seasonTag = entity.seasonTag,
            isFavorite = entity.isFavorite,
            createdAt = entity.createdAt,
            updatedAt = entity.updatedAt,
        )
    }

    private fun domainToEntity(item: WardrobeLocalItem): WardrobeItemEntity =
        WardrobeItemEntity(
            id = item.id,
            productId = item.productId,
            productHash = item.productHash,
            categoryGroup = item.categoryGroup,
            title = item.title,
            brand = item.brand,
            category = item.category,
            imageUrl = item.imageUrl,
            price = item.price,
            currency = item.currency,
            fabricSummaryTr = item.fabricSummaryTr,
            fit = item.fit,
            stretch = item.stretch,
            fitReportId = item.fitReportId,
            fitScore = item.fitScore,
            recommendedSize = item.recommendedSize,
            alternativeSize = item.alternativeSize,
            isEstimatedChart = item.isEstimatedChart,
            sizeAdvice = item.sizeAdvice,
            warningsJson = warningsAdapter.toJson(item.warnings),
            regionFitJson = regionFitAdapter.toJson(item.regionFit),
            latestTryOnJobId = item.latestTryOnJobId,
            personalNote = item.personalNote,
            seasonTag = item.seasonTag,
            isFavorite = item.isFavorite,
            createdAt = item.createdAt,
            updatedAt = item.updatedAt,
        )

    private fun outfitDtoToEntity(dto: SavedOutfitResponseDto): SavedOutfitEntity =
        SavedOutfitEntity(
            id = dto.id,
            title = dto.title,
            anchorWardrobeItemId = dto.anchorWardrobeItemId,
            anchorTitle = dto.anchorTitle,
            anchorCategoryGroup = dto.anchorCategoryGroup,
            suggestionsJson = suggestionsAdapter.toJson(dto.suggestions),
            occasion = dto.occasion,
            isFavorite = dto.isFavorite,
            createdAt = dto.createdAt,
        )

    private fun outfitEntityToDomain(entity: SavedOutfitEntity): SavedOutfitLocalItem {
        val cards = runCatching {
            suggestionsAdapter.fromJson(entity.suggestionsJson).orEmpty()
        }.getOrDefault(emptyList())
        return SavedOutfitLocalItem(
            id = entity.id,
            title = entity.title,
            anchorWardrobeItemId = entity.anchorWardrobeItemId,
            anchorTitle = entity.anchorTitle,
            anchorCategoryGroup = entity.anchorCategoryGroup,
            suggestions = cards,
            occasion = entity.occasion,
            isFavorite = entity.isFavorite,
            createdAt = entity.createdAt,
        )
    }

    private fun buildOfflineComparison(
        left: WardrobeLocalItem,
        right: WardrobeLocalItem,
    ): WardrobeCompareResponseDto {
        val leftSide = localItemToCompareSide(left)
        val rightSide = localItemToCompareSide(right)
        val regionLabels = mapOf(
            "chest" to strings.get(R.string.fit_region_chest),
            "waist" to strings.get(R.string.fit_region_waist),
            "hip" to strings.get(R.string.profile_point_hip),
            "shoulder" to strings.get(R.string.fit_region_shoulder),
            "inseam" to strings.get(R.string.profile_point_inseam),
            "length" to strings.get(R.string.fit_region_length),
        )
        val allRegions = (left.regionFit.keys + right.regionFit.keys).distinct()
        val diffs = allRegions.map { region ->
            val l = left.regionFit[region]
            val r = right.regionFit[region]
            RegionalCompareDiffDto(
                region = region,
                regionLabelTr = regionLabels[region] ?: region,
                leftDeltaCm = l?.deltaCm,
                leftLabel = l?.label,
                rightDeltaCm = r?.deltaCm,
                rightLabel = r?.label,
                differenceCm = if (l != null && r != null) l.deltaCm - r.deltaCm else null,
            )
        }
        val scoreDelta = if (left.fitScore != null && right.fitScore != null) {
            left.fitScore - right.fitScore
        } else {
            null
        }
        val summary = when {
            scoreDelta != null && scoreDelta > 0 ->
                strings.get(R.string.wardrobe_offline_cmp_ahead, left.title.take(40), scoreDelta)
            scoreDelta != null && scoreDelta < 0 ->
                strings.get(R.string.wardrobe_offline_cmp_ahead, right.title.take(40), -scoreDelta)
            scoreDelta == 0 ->
                strings.get(R.string.wardrobe_offline_cmp_tie)
            else ->
                strings.get(R.string.wardrobe_offline_cmp_fallback)
        }
        return WardrobeCompareResponseDto(
            left = leftSide,
            right = rightSide,
            scoreDelta = scoreDelta,
            regionalDeltas = diffs,
            summaryTr = summary,
        )
    }

    private fun localItemToCompareSide(item: WardrobeLocalItem): WardrobeCompareSideDto =
        WardrobeCompareSideDto(
            wardrobeItemId = item.id,
            productHash = item.productHash,
            categoryGroup = item.categoryGroup,
            productSnapshot = WardrobeProductSnapshotDto(
                productId = item.productId,
                title = item.title,
                brand = item.brand,
                category = item.category,
                imageUrl = item.imageUrl,
                price = item.price,
                currency = item.currency,
                fit = item.fit,
                stretch = item.stretch,
            ),
            personalNote = item.personalNote,
            seasonTag = item.seasonTag,
            isFavorite = item.isFavorite,
            fitScore = item.fitScore,
            recommendedSize = item.recommendedSize,
            alternativeSize = item.alternativeSize,
            isEstimatedChart = item.isEstimatedChart,
            regionFit = item.regionFit,
            fabricSummaryTr = item.fabricSummaryTr.ifBlank {
                strings.get(R.string.wardrobe_fabric_unspecified)
            },
            warnings = item.warnings,
            tryOnJobId = item.latestTryOnJobId,
            tryOnPresignedUrl = null,
            tryOnExpiresInSeconds = null,
        )
}
