package com.styloai.app.ui.preview

import android.content.res.Configuration
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import com.styloai.app.R
import com.styloai.app.feature.auth.data.UserProfileDto
import com.styloai.app.feature.fit.data.FitExplanationDto
import com.styloai.app.feature.fit.data.FitReportResponseDto
import com.styloai.app.feature.fit.data.RegionFitDetailDto
import com.styloai.app.feature.fit.ui.FitReportScreen
import com.styloai.app.feature.fit.ui.FitReportUiState
import com.styloai.app.feature.profile.ui.BodyProfileUiState
import com.styloai.app.feature.profile.ui.MeasurementStepperScreen
import com.styloai.app.feature.settings.ui.SettingsScreen
import com.styloai.app.feature.settings.ui.SettingsUiState
import com.styloai.app.feature.wardrobe.ui.WardrobeScreen
import com.styloai.app.feature.wardrobe.ui.WardrobeUiState
import com.styloai.app.ui.components.StyloEmptyState
import com.styloai.app.ui.components.StyloErrorCard
import com.styloai.app.ui.components.StyloOfflineBanner
import com.styloai.app.ui.theme.StyloTheme
import com.styloai.app.ui.theme.ThemeMode

/**
 * 200% system font-scale (`fontScale = 2.0f`) Compose Previews in both Light and Dark themes
 * verifying zero text truncation or button clipping across critical user flows (F12-2).
 */
@Preview(
    name = "Settings 200% Font Light",
    fontScale = 2.0f,
    showBackground = true,
    widthDp = 360,
    heightDp = 900,
)
@Preview(
    name = "Settings 200% Font Dark",
    fontScale = 2.0f,
    uiMode = Configuration.UI_MODE_NIGHT_YES,
    showBackground = true,
    widthDp = 360,
    heightDp = 900,
)
@Composable
private fun SettingsFontScale200Preview() {
    StyloTheme {
        SettingsScreen(
            state = SettingsUiState(
                profile = UserProfileDto(
                    id = "u_1",
                    firstName = "Ayşe",
                    lastName = "Yılmaz",
                    email = "ayse@styloai.app",
                    birthYear = 1998,
                    isAdultConfirmed = true,
                    phoneVerified = true,
                ),
                themeMode = ThemeMode.DARK,
                photoConsentActive = true,
            ),
            onLoad = {},
            onToggleConsent = { _, _ -> },
            onDeletePersonalData = {},
            onDeleteAccount = {},
            onLogout = {},
            onNavigateBack = {},
            onSessionEnded = {},
        )
    }
}

@Preview(
    name = "FitReport 200% Font Dark",
    fontScale = 2.0f,
    uiMode = Configuration.UI_MODE_NIGHT_YES,
    showBackground = true,
    widthDp = 360,
    heightDp = 980,
)
@Composable
private fun FitReportFontScale200DarkPreview() {
    StyloTheme(themeMode = ThemeMode.DARK) {
        FitReportScreen(
            productId = "prod_1",
            state = FitReportUiState(
                selectedSize = "M",
                report = FitReportResponseDto(
                    reportId = "rep_1",
                    productId = "prod_1",
                    productHash = "hash_1",
                    profileVersion = "v1",
                    recommendedSize = "M",
                    alternativeSize = "L",
                    isEstimatedChart = true,
                    score = 89,
                    regionFit = mapOf(
                        "chest" to RegionFitDetailDto(deltaCm = 4.0, label = "ideal"),
                        "waist" to RegionFitDetailDto(deltaCm = 1.5, label = "tight"),
                    ),
                    explanation = FitExplanationDto(),
                    explanationSource = "fallback",
                    promptVersion = "v1",
                    createdAt = "2026-12-24T09:00:00Z",
                ),
            ),
            onLoadReport = {},
            onSelectSize = {},
            onFeedbackNoteChange = {},
            onSubmitFeedback = {},
            onNavigateToMissingMeasurements = {},
            onNavigateToVirtualTryOn = {},
            onNavigateBack = {},
            onAddToWardrobe = {},
        )
    }
}

@Preview(
    name = "Measurements 200% Font Light",
    fontScale = 2.0f,
    showBackground = true,
    widthDp = 360,
    heightDp = 920,
)
@Composable
private fun MeasurementStepperFontScale200Preview() {
    StyloTheme(themeMode = ThemeMode.LIGHT) {
        MeasurementStepperScreen(
            state = BodyProfileUiState(currentStep = 1),
            onLoad = {},
            onSelectUnit = {},
            onFocusGuidePoint = {},
            onUpdateForm = {},
            onNextStep = {},
            onPreviousStep = {},
            onSubmit = {},
            onNavigateToPhoto = {},
            onNavigateBack = {},
        )
    }
}

@Preview(
    name = "Wardrobe & Status 200% Font Dark",
    fontScale = 2.0f,
    uiMode = Configuration.UI_MODE_NIGHT_YES,
    showBackground = true,
    widthDp = 360,
    heightDp = 900,
)
@Composable
private fun WardrobeAndStatusFontScale200DarkPreview() {
    StyloTheme(themeMode = ThemeMode.DARK) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            StyloOfflineBanner(isOffline = true)
            StyloErrorCard(
                message = stringResource(R.string.err_network_offline),
                requestId = "req_01JFX9A2K3L4",
                onRetry = {},
            )
            StyloEmptyState(
                title = stringResource(R.string.wardrobe_empty_items_title),
                description = stringResource(R.string.wardrobe_empty_items_body),
                primaryActionLabel = stringResource(R.string.wardrobe_empty_items_action),
                onPrimaryAction = {},
            )
            WardrobeScreen(
                state = WardrobeUiState(isOfflineMode = true),
                onSync = {},
                onSelectTab = {},
                onSelectFilter = {},
                onToggleFavorite = {},
                onToggleCompare = {},
                onClearCompare = {},
                onOpenCompare = { _, _ -> },
                onOpenNoteEditor = {},
                onUpdateNoteDraft = {},
                onUpdateSeasonDraft = {},
                onSaveNote = {},
                onDismissNoteEditor = {},
                onOpenItemDetail = {},
                onDismissItemDetail = {},
                onStageDeleteItem = {},
                onUndoDeleteItem = {},
                onCommitPendingDelete = {},
                onDeleteSavedOutfit = {},
                onOpenFitReport = {},
                onConsumeMessages = {},
                onNavigateBack = {},
            )
        }
    }
}
