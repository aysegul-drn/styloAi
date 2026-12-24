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
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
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
import androidx.compose.ui.res.pluralStringResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.styloai.app.R
import com.styloai.app.core.localization.StyloFormatters
import com.styloai.app.feature.outfits.ui.MarketplaceLinkLauncher
import com.styloai.app.feature.wardrobe.data.SavedOutfitLocalItem
import com.styloai.app.feature.wardrobe.data.WardrobeLocalItem
import com.styloai.app.ui.components.StyloEmptyState
import com.styloai.app.ui.components.StyloErrorCard
import com.styloai.app.ui.components.StyloLoadingSkeleton
import com.styloai.app.ui.components.StyloOfflineBanner
import com.styloai.app.ui.components.minTouchTarget
import com.styloai.app.ui.theme.StyloThemeTokens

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
    val context = LocalContext.current
    val undoLabel = stringResource(R.string.action_undo)

    LaunchedEffect(Unit) {
        onSync()
    }

    LaunchedEffect(state.pendingDeletedItem?.id) {
        val deleted = state.pendingDeletedItem ?: return@LaunchedEffect
        val message = context.getString(
            R.string.wardrobe_snack_item_removed,
            deleted.title.take(36),
        )
        val result = snackbarHostState.showSnackbar(
            message = message,
            actionLabel = undoLabel,
            duration = SnackbarDuration.Short,
        )
        if (result == SnackbarResult.ActionPerformed) {
            onUndoDeleteItem()
        } else {
            onCommitPendingDelete()
        }
    }

    LaunchedEffect(state.transientMessageTr) {
        val msg = state.transientMessageTr ?: return@LaunchedEffect
        snackbarHostState.showSnackbar(message = msg)
        onConsumeMessages()
    }

    Scaffold(
        modifier = Modifier.fillMaxSize(),
        snackbarHost = { SnackbarHost(hostState = snackbarHostState) },
        bottomBar = {
            if (state.activeTab == WardrobeTab.ITEMS && state.selectedCompareIds.isNotEmpty()) {
                val missingCount = (2 - state.selectedCompareIds.size).coerceAtLeast(1)
                Surface(
                    tonalElevation = 6.dp,
                    shadowElevation = 8.dp,
                    color = MaterialTheme.colorScheme.surface,
                ) {
                    FlowRow(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp, vertical = 12.dp),
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        TextButton(
                            onClick = onClearCompare,
                            modifier = Modifier.minTouchTarget(),
                        ) {
                            Text(
                                stringResource(
                                    R.string.wardrobe_btn_clear_compare,
                                    state.selectedCompareIds.size,
                                ),
                            )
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
                            modifier = Modifier
                                .weight(1f)
                                .minTouchTarget(),
                        ) {
                            Text(
                                if (state.canLaunchCompare) {
                                    stringResource(R.string.wardrobe_btn_launch_compare)
                                } else {
                                    pluralStringResource(
                                        R.plurals.wardrobe_compare_need_more,
                                        missingCount,
                                        missingCount,
                                    )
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
            FlowRow(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp, vertical = 12.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Column(modifier = Modifier.weight(1f)) {
                    Text(
                        text = stringResource(R.string.wardrobe_title),
                        style = MaterialTheme.typography.headlineSmall,
                        fontWeight = FontWeight.SemiBold,
                    )
                    Text(
                        text = pluralStringResource(
                            R.plurals.wardrobe_item_count,
                            state.allItems.size,
                            state.allItems.size,
                        ),
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(
                        onClick = onSync,
                        modifier = Modifier.minTouchTarget(),
                    ) {
                        Text(stringResource(R.string.action_refresh))
                    }
                    OutlinedButton(
                        onClick = onNavigateBack,
                        modifier = Modifier.minTouchTarget(),
                    ) {
                        Text(stringResource(R.string.action_back))
                    }
                }
            }

            if (state.isSyncing) {
                LinearProgressIndicator(
                    modifier = Modifier.fillMaxWidth(),
                    color = MaterialTheme.colorScheme.primary,
                )
            }

            StyloOfflineBanner(
                isOffline = state.isOfflineMode,
                message = stringResource(R.string.wardrobe_offline_banner),
            )

            state.errorMessage?.let { errMsg ->
                StyloErrorCard(
                    message = errMsg,
                    requestId = state.errorRequestId,
                    onRetry = onSync,
                    modifier = Modifier.padding(horizontal = 16.dp, vertical = 4.dp),
                )
            }

            TabRow(selectedTabIndex = state.activeTab.ordinal) {
                WardrobeTab.entries.forEach { tab ->
                    Tab(
                        selected = state.activeTab == tab,
                        onClick = { onSelectTab(tab) },
                        modifier = Modifier.minTouchTarget(),
                        text = { Text(stringResource(tab.labelRes)) },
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
                        verticalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        WardrobeFilter.entries.forEach { filter ->
                            FilterChip(
                                selected = state.selectedFilter == filter,
                                onClick = { onSelectFilter(filter) },
                                label = { Text(stringResource(filter.labelRes)) },
                                modifier = Modifier.minTouchTarget(),
                            )
                        }
                    }

                    if (state.isSyncing && state.allItems.isEmpty()) {
                        StyloLoadingSkeleton(
                            rowCount = 4,
                            blockHeight = 56.dp,
                            modifier = Modifier.padding(16.dp),
                        )
                    } else if (state.filteredItems.isEmpty()) {
                        Box(
                            modifier = Modifier
                                .fillMaxSize()
                                .padding(20.dp),
                            contentAlignment = Alignment.Center,
                        ) {
                            StyloEmptyState(
                                title = stringResource(R.string.wardrobe_empty_items_title),
                                description = stringResource(R.string.wardrobe_empty_items_body),
                                primaryActionLabel = stringResource(R.string.wardrobe_empty_items_action),
                                onPrimaryAction = onSync,
                            )
                        }
                    } else {
                        LazyColumn(
                            modifier = Modifier.fillMaxSize(),
                            contentPadding = PaddingValues(
                                start = 16.dp,
                                end = 16.dp,
                                top = 4.dp,
                                bottom = 96.dp,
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

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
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
    val extended = StyloThemeTokens.extendedColors
    val favDesc = stringResource(R.string.cd_wardrobe_toggle_favorite, item.title)
    val formattedDate = remember(item.updatedAt) {
        StyloFormatters.formatIsoDateTr(item.updatedAt)
    }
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
                    text = stringResource(R.string.action_delete),
                    color = MaterialTheme.colorScheme.onErrorContainer,
                    fontWeight = FontWeight.SemiBold,
                )
            }
        },
    ) {
        Card(
            modifier = Modifier
                .fillMaxWidth()
                .clickable(role = Role.Button, onClick = onInspectSummary),
            shape = RoundedCornerShape(18.dp),
            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
            border = BorderStroke(
                width = if (isSelectedForCompare) 2.dp else 1.dp,
                color = if (isSelectedForCompare) {
                    MaterialTheme.colorScheme.primary
                } else {
                    extended.cardBorder
                },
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

                    TextButton(
                        onClick = onToggleFavorite,
                        modifier = Modifier
                            .minTouchTarget()
                            .semantics { contentDescription = favDesc },
                    ) {
                        Text(
                            text = if (item.isFavorite) {
                                stringResource(R.string.wardrobe_favorite_active)
                            } else {
                                stringResource(R.string.wardrobe_favorite_inactive)
                            },
                            color = if (item.isFavorite) {
                                MaterialTheme.colorScheme.secondary
                            } else {
                                MaterialTheme.colorScheme.onSurfaceVariant
                            },
                            fontWeight = FontWeight.SemiBold,
                        )
                    }
                }

                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp),
                ) {
                    Surface(
                        shape = RoundedCornerShape(10.dp),
                        color = MaterialTheme.colorScheme.surfaceVariant,
                    ) {
                        Text(
                            text = categoryGroupLabelLocalized(item.categoryGroup),
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                        )
                    }
                    Surface(
                        shape = RoundedCornerShape(10.dp),
                        color = MaterialTheme.colorScheme.secondaryContainer,
                    ) {
                        Text(
                            text = seasonLabelLocalized(item.seasonTag),
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onSecondaryContainer,
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                        )
                    }
                    item.fitScore?.let { score ->
                        Surface(
                            shape = RoundedCornerShape(10.dp),
                            color = MaterialTheme.colorScheme.primaryContainer,
                        ) {
                            Text(
                                text = stringResource(
                                    R.string.wardrobe_fit_score_chip,
                                    score,
                                    item.recommendedSize ?: "-",
                                ),
                                style = MaterialTheme.typography.labelSmall,
                                fontWeight = FontWeight.SemiBold,
                                color = MaterialTheme.colorScheme.onPrimaryContainer,
                                modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                            )
                        }
                    }
                }

                if (item.personalNote.isNotBlank()) {
                    Text(
                        text = stringResource(R.string.wardrobe_personal_note_inline, item.personalNote),
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis,
                    )
                }

                if (formattedDate.isNotBlank()) {
                    Text(
                        text = stringResource(R.string.wardrobe_updated_date_inline, formattedDate),
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }

                FlowRow(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalArrangement = Arrangement.spacedBy(6.dp),
                ) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        FilterChip(
                            selected = isSelectedForCompare,
                            onClick = onToggleCompare,
                            modifier = Modifier.minTouchTarget(),
                            label = {
                                Text(
                                    if (isSelectedForCompare) {
                                        stringResource(R.string.wardrobe_chip_selected_for_compare)
                                    } else {
                                        stringResource(R.string.wardrobe_chip_select_for_compare)
                                    },
                                )
                            },
                        )
                        TextButton(
                            onClick = onEditNote,
                            modifier = Modifier.minTouchTarget(),
                        ) {
                            Text(stringResource(R.string.wardrobe_btn_edit_note))
                        }
                    }
                    TextButton(
                        onClick = onInspectSummary,
                        modifier = Modifier.minTouchTarget(),
                    ) {
                        Text(
                            text = stringResource(R.string.wardrobe_btn_report_summary),
                            color = MaterialTheme.colorScheme.primary,
                        )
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
    val extended = StyloThemeTokens.extendedColors
    if (outfits.isEmpty()) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .padding(20.dp),
            contentAlignment = Alignment.Center,
        ) {
            StyloEmptyState(
                title = stringResource(R.string.wardrobe_empty_outfits_title),
                description = stringResource(R.string.wardrobe_empty_outfits_body),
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
            val occasionText = occasionLabelLocalized(outfit.occasion)
            val subHeader = if (!outfit.anchorTitle.isNullOrBlank()) {
                stringResource(
                    R.string.wardrobe_outfit_anchor_prefix,
                    occasionText,
                    outfit.anchorTitle,
                )
            } else {
                occasionText
            }
            Card(
                shape = RoundedCornerShape(18.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                border = BorderStroke(1.dp, extended.cardBorder),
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
                                text = subHeader,
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                        TextButton(
                            onClick = { onDeleteOutfit(outfit.id) },
                            modifier = Modifier.minTouchTarget(),
                        ) {
                            Text(
                                text = stringResource(R.string.action_delete),
                                color = MaterialTheme.colorScheme.error,
                            )
                        }
                    }

                    outfit.suggestions.forEach { card ->
                        Surface(
                            shape = RoundedCornerShape(12.dp),
                            color = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.65f),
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
                                        color = MaterialTheme.colorScheme.primary,
                                    )
                                }
                                card.marketplaceLinks.firstOrNull()?.let { link ->
                                    TextButton(
                                        onClick = { MarketplaceLinkLauncher.open(context, link) },
                                        modifier = Modifier.minTouchTarget(),
                                    ) {
                                        Text(stringResource(R.string.wardrobe_btn_inspect_link))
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
        "yaz" to stringResource(R.string.wardrobe_season_summer),
        "mevsimlik" to stringResource(R.string.wardrobe_season_all),
        "kis" to stringResource(R.string.wardrobe_season_winter),
    )

    ModalBottomSheet(onDismissRequest = onDismiss) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp, vertical = 12.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text(
                text = stringResource(R.string.wardrobe_note_sheet_title),
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
            )
            Text(
                text = editor.title,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                seasons.forEach { (code, label) ->
                    FilterChip(
                        selected = editor.seasonDraft == code,
                        onClick = { onSeasonChange(code) },
                        label = { Text(label) },
                        modifier = Modifier.minTouchTarget(),
                    )
                }
            }
            OutlinedTextField(
                value = editor.noteDraft,
                onValueChange = onNoteChange,
                label = { Text(stringResource(R.string.wardrobe_note_field_label)) },
                minLines = 3,
                maxLines = 5,
                modifier = Modifier.fillMaxWidth(),
            )
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.End,
            ) {
                TextButton(
                    onClick = onDismiss,
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(stringResource(R.string.action_cancel_short))
                }
                Button(
                    enabled = !editor.isSaving,
                    onClick = onSave,
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(
                        if (editor.isSaving) {
                            stringResource(R.string.action_saving)
                        } else {
                            stringResource(R.string.action_save)
                        },
                    )
                }
            }
            Spacer(modifier = Modifier.height(12.dp))
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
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
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp, vertical = 12.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Text(
                text = item.title,
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
            )
            Text(
                text = item.fabricSummaryTr.ifBlank {
                    stringResource(R.string.wardrobe_fabric_unspecified)
                },
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )

            if (item.fitScore != null) {
                Surface(
                    shape = RoundedCornerShape(14.dp),
                    color = MaterialTheme.colorScheme.primaryContainer,
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Column(
                        modifier = Modifier.padding(12.dp),
                        verticalArrangement = Arrangement.spacedBy(4.dp),
                    ) {
                        Text(
                            text = stringResource(
                                R.string.wardrobe_summary_score_and_size,
                                item.fitScore,
                                item.recommendedSize ?: "-",
                            ),
                            style = MaterialTheme.typography.titleSmall,
                            fontWeight = FontWeight.Bold,
                            color = MaterialTheme.colorScheme.onPrimaryContainer,
                        )
                        item.alternativeSize?.let { alt ->
                            Text(
                                text = stringResource(R.string.wardrobe_summary_alt_size, alt),
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onPrimaryContainer,
                            )
                        }
                        if (item.sizeAdvice.isNotBlank()) {
                            Text(
                                text = item.sizeAdvice,
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onPrimaryContainer,
                            )
                        }
                    }
                }
            } else {
                Text(
                    text = stringResource(R.string.wardrobe_summary_no_local_report),
                    style = MaterialTheme.typography.bodyMedium,
                )
            }

            if (item.warnings.isNotEmpty()) {
                Text(
                    text = stringResource(R.string.wardrobe_summary_warnings_header),
                    style = MaterialTheme.typography.labelLarge,
                    fontWeight = FontWeight.SemiBold,
                )
                item.warnings.forEach { warning ->
                    Text(
                        text = "• ${warning.messageTr}",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.secondary,
                    )
                }
            }

            if (item.personalNote.isNotBlank()) {
                Text(
                    text = stringResource(R.string.wardrobe_summary_personal_note, item.personalNote),
                    style = MaterialTheme.typography.bodySmall,
                )
            }

            FlowRow(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.End,
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                TextButton(
                    onClick = onDismiss,
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(stringResource(R.string.action_close))
                }
                if (!item.productId.isNullOrBlank()) {
                    Button(
                        onClick = onOpenFullFitReport,
                        modifier = Modifier.minTouchTarget(),
                    ) {
                        Text(stringResource(R.string.wardrobe_btn_full_fit_report))
                    }
                }
            }
            Spacer(modifier = Modifier.height(12.dp))
        }
    }
}

@Composable
internal fun categoryGroupLabelLocalized(group: String): String = when (group) {
    "upper" -> stringResource(R.string.wardrobe_category_upper)
    "lower" -> stringResource(R.string.wardrobe_category_lower)
    "dress" -> stringResource(R.string.wardrobe_category_dress)
    "outerwear" -> stringResource(R.string.wardrobe_category_outerwear)
    else -> group
}

@Composable
internal fun seasonLabelLocalized(season: String): String = when (season) {
    "yaz" -> stringResource(R.string.wardrobe_season_summer)
    "kis" -> stringResource(R.string.wardrobe_season_winter)
    else -> stringResource(R.string.wardrobe_season_all)
}

@Composable
private fun occasionLabelLocalized(occasion: String): String = when (occasion) {
    "office" -> stringResource(R.string.wardrobe_occasion_office)
    "evening" -> stringResource(R.string.wardrobe_occasion_evening)
    else -> stringResource(R.string.wardrobe_occasion_casual)
}
