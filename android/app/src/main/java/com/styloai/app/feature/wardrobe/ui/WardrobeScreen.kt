package com.styloai.app.feature.wardrobe.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarDuration
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.SnackbarResult
import androidx.compose.material3.Surface
import androidx.compose.material3.SwipeToDismissBox
import androidx.compose.material3.SwipeToDismissBoxValue
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRow
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberSwipeToDismissBoxState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.styloai.app.feature.outfits.ui.MarketplaceLinkLauncher
import com.styloai.app.feature.wardrobe.data.SavedOutfitLocalItem
import com.styloai.app.feature.wardrobe.data.WardrobeLocalItem
import com.styloai.app.ui.theme.EarthBrown
import com.styloai.app.ui.theme.EarthBrownContainer
import com.styloai.app.ui.theme.ForestGreen
import com.styloai.app.ui.theme.ForestGreenContainer
import com.styloai.app.ui.theme.OnEarthBrownContainer
import com.styloai.app.ui.theme.OnForestGreenContainer
import com.styloai.app.ui.theme.PureWhiteSurface
import com.styloai.app.ui.theme.SoftSurfaceVariant

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun WardrobeScreen(
    state: WardrobeUiState,
    onSync: () -> Unit,
    onSelectTab: (WardrobeTab) -> Unit,
    onSelectFilter: (WardrobeFilter) -> Unit,
    onToggleFavorite: (String) -> Unit,
    onToggleCompare: (String) -> Unit,
    onClearCompare: () -> Unit,
    onOpenCompare: (leftId: String, rightId: String) -> Unit,
    onOpenNoteEditor: (WardrobeLocalItem) -> Unit,
    onUpdateNoteDraft: (String) -> Unit,
    onUpdateSeasonDraft: (String) -> Unit,
    onSaveNote: () -> Unit,
    onDismissNoteEditor: () -> Unit,
    onOpenItemDetail: (WardrobeLocalItem) -> Unit,
    onDismissItemDetail: () -> Unit,
    onStageDeleteItem: (String) -> Unit,
    onUndoDeleteItem: () -> Unit,
    onCommitPendingDelete: () -> Unit,
    onDeleteSavedOutfit: (String) -> Unit,
    onOpenFitReport: (String) -> Unit,
    onConsumeMessages: () -> Unit,
    onNavigateBack: () -> Unit,
) {
    val snackbarHostState = remember { SnackbarHostState() }

    LaunchedEffect(Unit) {
        onSync()
    }

    LaunchedEffect(state.pendingDeletedItem?.id) {
        val deleted = state.pendingDeletedItem ?: return@LaunchedEffect
        val result = snackbarHostState.showSnackbar(
            message = "\"${deleted.title.take(36)}\" gardıroptan kaldırıldı.",
            actionLabel = "Geri Al",
            duration = SnackbarDuration.Short,
        )
        if (result == SnackbarResult.ActionPerformed) {
            onUndoDeleteItem()
        } else {
            onCommitPendingDelete()
        }
    }

    LaunchedEffect(state.transientMessageTr, state.errorMessage) {
        val msg = state.errorMessage ?: state.transientMessageTr ?: return@LaunchedEffect
        snackbarHostState.showSnackbar(message = msg)
        onConsumeMessages()
    }

    Scaffold(
        modifier = Modifier.fillMaxSize(),
        snackbarHost = { SnackbarHost(hostState = snackbarHostState) },
        bottomBar = {
            if (state.activeTab == WardrobeTab.ITEMS && state.selectedCompareIds.isNotEmpty()) {
                Surface(
                    tonalElevation = 6.dp,
                    shadowElevation = 8.dp,
                    color = PureWhiteSurface,
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp, vertical = 12.dp),
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        TextButton(onClick = onClearCompare) {
                            Text("Temizle (${state.selectedCompareIds.size}/2)")
                        }
                        Button(
                            enabled = state.canLaunchCompare,
                            onClick = {
                                if (state.canLaunchCompare) {
                                    onOpenCompare(
                                        state.selectedCompareIds[0],
                                        state.selectedCompareIds[1],
                                    )
                                }
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = ForestGreen),
                            modifier = Modifier.weight(1f),
                        ) {
                            Text(
                                if (state.canLaunchCompare) {
                                    "Yan Yana Kıyasla"
                                } else {
                                    "Kıyas için 1 ürün daha seçin"
                                },
                            )
                        }
                    }
                }
            }
        },
    ) { innerPadding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding),
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp, vertical = 12.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    text = "Dijital Gardırobum",
                    style = MaterialTheme.typography.headlineSmall,
                    fontWeight = FontWeight.SemiBold,
                )
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(onClick = onSync) {
                        Text("Yenile")
                    }
                    OutlinedButton(onClick = onNavigateBack) {
                        Text("Geri")
                    }
                }
            }

            if (state.isSyncing) {
                LinearProgressIndicator(
                    modifier = Modifier.fillMaxWidth(),
                    color = ForestGreen,
                )
            }

            if (state.isOfflineMode) {
                Surface(
                    color = EarthBrownContainer,
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp, vertical = 4.dp),
                    shape = RoundedCornerShape(12.dp),
                ) {
                    Text(
                        text = "Çevrimdışı mod — gardırop ve beden özetleri yerel önbellekten gösteriliyor.",
                        style = MaterialTheme.typography.bodySmall,
                        color = OnEarthBrownContainer,
                        modifier = Modifier.padding(10.dp),
                    )
                }
            }

            TabRow(selectedTabIndex = state.activeTab.ordinal) {
                WardrobeTab.entries.forEach { tab ->
                    Tab(
                        selected = state.activeTab == tab,
                        onClick = { onSelectTab(tab) },
                        text = { Text(tab.labelTr) },
                    )
                }
            }

            when (state.activeTab) {
                WardrobeTab.ITEMS -> {
                    FlowRow(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp, vertical = 10.dp),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        WardrobeFilter.entries.forEach { filter ->
                            FilterChip(
                                selected = state.selectedFilter == filter,
                                onClick = { onSelectFilter(filter) },
                                label = { Text(filter.labelTr) },
                            )
                        }
                    }

                    if (state.filteredItems.isEmpty()) {
                        Box(
                            modifier = Modifier
                                .fillMaxSize()
                                .padding(24.dp),
                            contentAlignment = Alignment.Center,
                        ) {
                            Text(
                                text = "Bu filtrede henüz kayıtlı ürün bulunmuyor.",
                                style = MaterialTheme.typography.bodyLarge,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                    } else {
                        LazyColumn(
                            modifier = Modifier.fillMaxSize(),
                            contentPadding = PaddingValues(
                                start = 16.dp,
                                end = 16.dp,
                                top = 4.dp,
                                bottom = 88.dp,
                            ),
                            verticalArrangement = Arrangement.spacedBy(12.dp),
                        ) {
                            items(
                                items = state.filteredItems,
                                key = { it.id },
                            ) { item ->
                                SwipeableWardrobeCard(
                                    item = item,
                                    isSelectedForCompare = item.id in state.selectedCompareIds,
                                    onToggleFavorite = { onToggleFavorite(item.id) },
                                    onToggleCompare = { onToggleCompare(item.id) },
                                    onEditNote = { onOpenNoteEditor(item) },
                                    onInspectSummary = { onOpenItemDetail(item) },
                                    onSwipedToDelete = { onStageDeleteItem(item.id) },
                                )
                            }
                        }
                    }
                }

                WardrobeTab.SAVED_OUTFITS -> {
                    SavedOutfitsListSection(
                        outfits = state.savedOutfits,
                        onDeleteOutfit = onDeleteSavedOutfit,
                    )
                }
            }
        }
    }

    state.noteEditor?.let { editor ->
        PersonalNoteBottomSheet(
            editor = editor,
            onNoteChange = onUpdateNoteDraft,
            onSeasonChange = onUpdateSeasonDraft,
            onSave = onSaveNote,
            onDismiss = onDismissNoteEditor,
        )
    }

    state.inspectedItem?.let { item ->
        OfflineFitSummarySheet(
            item = item,
            onOpenFullFitReport = {
                val pid = item.productId
                onDismissItemDetail()
                if (!pid.isNullOrBlank()) {
                    onOpenFitReport(pid)
                }
            },
            onDismiss = onDismissItemDetail,
        )
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SwipeableWardrobeCard(
    item: WardrobeLocalItem,
    isSelectedForCompare: Boolean,
    onToggleFavorite: () -> Unit,
    onToggleCompare: () -> Unit,
    onEditNote: () -> Unit,
    onInspectSummary: () -> Unit,
    onSwipedToDelete: () -> Unit,
) {
    val dismissState = rememberSwipeToDismissBoxState(
        confirmValueChange = { value ->
            if (value == SwipeToDismissBoxValue.EndToStart) {
                onSwipedToDelete()
                true
            } else {
                false
            }
        },
    )

    SwipeToDismissBox(
        state = dismissState,
        enableDismissFromStartToEnd = false,
        backgroundContent = {
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .background(
                        color = MaterialTheme.colorScheme.errorContainer,
                        shape = RoundedCornerShape(18.dp),
                    )
                    .padding(horizontal = 20.dp),
                contentAlignment = Alignment.CenterEnd,
            ) {
                Text(
                    text = "Sil",
                    color = MaterialTheme.colorScheme.onErrorContainer,
                    fontWeight = FontWeight.SemiBold,
                )
            }
        },
    ) {
        Card(
            modifier = Modifier
                .fillMaxWidth()
                .clickable(onClick = onInspectSummary),
            shape = RoundedCornerShape(18.dp),
            colors = CardDefaults.cardColors(containerColor = PureWhiteSurface),
            border = BorderStroke(
                width = if (isSelectedForCompare) 2.dp else 1.dp,
                color = if (isSelectedForCompare) ForestGreen else SoftSurfaceVariant,
            ),
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.Top,
                ) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            text = item.title,
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.SemiBold,
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis,
                        )
                        if (!item.brand.isNullOrBlank()) {
                            Text(
                                text = item.brand,
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                    }

                    TextButton(onClick = onToggleFavorite) {
                        Text(
                            text = if (item.isFavorite) "★ Favori" else "☆ Favori",
                            color = if (item.isFavorite) EarthBrown else MaterialTheme.colorScheme.onSurfaceVariant,
                            fontWeight = FontWeight.SemiBold,
                        )
                    }
                }

                Row(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Surface(
                        shape = RoundedCornerShape(10.dp),
                        color = SoftSurfaceVariant,
                    ) {
                        Text(
                            text = categoryGroupLabelTr(item.categoryGroup),
                            style = MaterialTheme.typography.labelSmall,
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                        )
                    }
                    Surface(
                        shape = RoundedCornerShape(10.dp),
                        color = EarthBrownContainer,
                    ) {
                        Text(
                            text = seasonLabelTr(item.seasonTag),
                            style = MaterialTheme.typography.labelSmall,
                            color = OnEarthBrownContainer,
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                        )
                    }
                    item.fitScore?.let { score ->
                        Surface(
                            shape = RoundedCornerShape(10.dp),
                            color = ForestGreenContainer,
                        ) {
                            Text(
                                text = "Uyum $score/100 · ${item.recommendedSize ?: "-"}",
                                style = MaterialTheme.typography.labelSmall,
                                fontWeight = FontWeight.SemiBold,
                                color = OnForestGreenContainer,
                                modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                            )
                        }
                    }
                }

                if (item.personalNote.isNotBlank()) {
                    Text(
                        text = "Not: ${item.personalNote}",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis,
                    )
                }

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        FilterChip(
                            selected = isSelectedForCompare,
                            onClick = onToggleCompare,
                            label = {
                                Text(if (isSelectedForCompare) "Kıyasta Seçili" else "Kıyasla")
                            },
                        )
                        TextButton(onClick = onEditNote) {
                            Text("Not Düzenle")
                        }
                    }
                    TextButton(onClick = onInspectSummary) {
                        Text("Rapor Özeti", color = ForestGreen)
                    }
                }
            }
        }
    }
}

@Composable
private fun SavedOutfitsListSection(
    outfits: List<SavedOutfitLocalItem>,
    onDeleteOutfit: (String) -> Unit,
) {
    val context = LocalContext.current
    if (outfits.isEmpty()) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .padding(24.dp),
            contentAlignment = Alignment.Center,
        ) {
            Text(
                text = "Henüz kayıtlı kombininiz bulunmuyor.",
                style = MaterialTheme.typography.bodyLarge,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
        return
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        items(items = outfits, key = { it.id }) { outfit ->
            Card(
                shape = RoundedCornerShape(18.dp),
                colors = CardDefaults.cardColors(containerColor = PureWhiteSurface),
                border = BorderStroke(1.dp, SoftSurfaceVariant),
            ) {
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(14.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text(
                                text = outfit.title,
                                style = MaterialTheme.typography.titleMedium,
                                fontWeight = FontWeight.SemiBold,
                            )
                            Text(
                                text = buildString {
                                    append(occasionLabelTr(outfit.occasion))
                                    outfit.anchorTitle?.let { append(" · Ana parça: $it") }
                                },
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                        TextButton(onClick = { onDeleteOutfit(outfit.id) }) {
                            Text("Sil", color = MaterialTheme.colorScheme.error)
                        }
                    }

                    outfit.suggestions.forEach { card ->
                        Surface(
                            shape = RoundedCornerShape(12.dp),
                            color = SoftSurfaceVariant.copy(alpha = 0.55f),
                            modifier = Modifier.fillMaxWidth(),
                        ) {
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(10.dp),
                                horizontalArrangement = Arrangement.SpaceBetween,
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Column(modifier = Modifier.weight(1f)) {
                                    Text(
                                        text = "${card.categoryLabelTr}: ${card.searchQueryTr}",
                                        style = MaterialTheme.typography.bodyMedium,
                                        fontWeight = FontWeight.Medium,
                                    )
                                    Text(
                                        text = card.harmonyLabelTr,
                                        style = MaterialTheme.typography.labelSmall,
                                        color = ForestGreen,
                                    )
                                }
                                card.marketplaceLinks.firstOrNull()?.let { link ->
                                    TextButton(
                                        onClick = { MarketplaceLinkLauncher.open(context, link) },
                                    ) {
                                        Text("İncele ↗")
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
private fun PersonalNoteBottomSheet(
    editor: NoteEditorState,
    onNoteChange: (String) -> Unit,
    onSeasonChange: (String) -> Unit,
    onSave: () -> Unit,
    onDismiss: () -> Unit,
) {
    val seasons = listOf(
        "yaz" to "Yazlık",
        "mevsimlik" to "Mevsimlik",
        "kis" to "Kışlık",
    )

    ModalBottomSheet(onDismissRequest = onDismiss) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp, vertical = 12.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text(
                text = "Kişisel Not & Sezon Etiketi",
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
            )
            Text(
                text = editor.title,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                seasons.forEach { (code, label) ->
                    FilterChip(
                        selected = editor.seasonDraft == code,
                        onClick = { onSeasonChange(code) },
                        label = { Text(label) },
                    )
                }
            }
            OutlinedTextField(
                value = editor.noteDraft,
                onValueChange = onNoteChange,
                label = { Text("Kişisel notunuz (ör. Terzi paça boyu, kombin fikri)") },
                minLines = 3,
                maxLines = 5,
                modifier = Modifier.fillMaxWidth(),
            )
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.End,
            ) {
                TextButton(onClick = onDismiss) {
                    Text("İptal")
                }
                Button(
                    enabled = !editor.isSaving,
                    onClick = onSave,
                    colors = ButtonDefaults.buttonColors(containerColor = ForestGreen),
                ) {
                    Text(if (editor.isSaving) "Kaydediliyor..." else "Kaydet")
                }
            }
            Spacer(modifier = Modifier.height(12.dp))
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun OfflineFitSummarySheet(
    item: WardrobeLocalItem,
    onOpenFullFitReport: () -> Unit,
    onDismiss: () -> Unit,
) {
    ModalBottomSheet(onDismissRequest = onDismiss) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp, vertical = 12.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Text(
                text = item.title,
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
            )
            Text(
                text = item.fabricSummaryTr.ifBlank { "Kumaş bilgisi belirtilmemiş" },
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )

            if (item.fitScore != null) {
                Surface(
                    shape = RoundedCornerShape(14.dp),
                    color = ForestGreenContainer,
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Column(
                        modifier = Modifier.padding(12.dp),
                        verticalArrangement = Arrangement.spacedBy(4.dp),
                    ) {
                        Text(
                            text = "Uyum Skoru: ${item.fitScore}/100 · Önerilen Beden: ${item.recommendedSize ?: "-"}",
                            style = MaterialTheme.typography.titleSmall,
                            fontWeight = FontWeight.Bold,
                            color = OnForestGreenContainer,
                        )
                        item.alternativeSize?.let { alt ->
                            Text(
                                text = "Alternatif Beden: $alt",
                                style = MaterialTheme.typography.bodySmall,
                                color = OnForestGreenContainer,
                            )
                        }
                        if (item.sizeAdvice.isNotBlank()) {
                            Text(
                                text = item.sizeAdvice,
                                style = MaterialTheme.typography.bodySmall,
                                color = OnForestGreenContainer,
                            )
                        }
                    }
                }
            } else {
                Text(
                    text = "Bu ürün için henüz yerel beden raporu özeti kaydedilmemiş.",
                    style = MaterialTheme.typography.bodyMedium,
                )
            }

            if (item.warnings.isNotEmpty()) {
                Text(
                    text = "Kumaş & Kalıp Uyarıları",
                    style = MaterialTheme.typography.labelLarge,
                    fontWeight = FontWeight.SemiBold,
                )
                item.warnings.forEach { warning ->
                    Text(
                        text = "• ${warning.messageTr}",
                        style = MaterialTheme.typography.bodySmall,
                        color = EarthBrown,
                    )
                }
            }

            if (item.personalNote.isNotBlank()) {
                Text(
                    text = "Kişisel Not: ${item.personalNote}",
                    style = MaterialTheme.typography.bodySmall,
                )
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.End,
            ) {
                TextButton(onClick = onDismiss) {
                    Text("Kapat")
                }
                if (!item.productId.isNullOrBlank()) {
                    Button(
                        onClick = onOpenFullFitReport,
                        colors = ButtonDefaults.buttonColors(containerColor = ForestGreen),
                    ) {
                        Text("Detaylı Beden Raporu")
                    }
                }
            }
            Spacer(modifier = Modifier.height(12.dp))
        }
    }
}

internal fun categoryGroupLabelTr(group: String): String = when (group) {
    "upper" -> "Üst Giyim"
    "lower" -> "Alt Giyim"
    "dress" -> "Elbise"
    "outerwear" -> "Dış Giyim"
    else -> group
}

internal fun seasonLabelTr(season: String): String = when (season) {
    "yaz" -> "Yazlık"
    "kis" -> "Kışlık"
    else -> "Mevsimlik"
}

private fun occasionLabelTr(occasion: String): String = when (occasion) {
    "office" -> "Ofis"
    "evening" -> "Gece / Davet"
    else -> "Günlük"
}
