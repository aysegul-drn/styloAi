package com.styloai.app.feature.settings.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import com.styloai.app.R
import com.styloai.app.feature.auth.data.ConsentTypes
import com.styloai.app.ui.components.StyloErrorCard
import com.styloai.app.ui.components.StyloLoadingSkeleton
import com.styloai.app.ui.components.minTouchTarget
import com.styloai.app.ui.theme.ThemeMode

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun SettingsScreen(
    state: SettingsUiState,
    onLoad: () -> Unit,
    onToggleConsent: (String, Boolean) -> Unit,
    onDeletePersonalData: () -> Unit,
    onDeleteAccount: () -> Unit,
    onLogout: (Boolean) -> Unit,
    onNavigateBack: () -> Unit,
    onSessionEnded: () -> Unit,
    onSelectThemeMode: (ThemeMode) -> Unit = {},
) {
    var confirmDeleteData by remember { mutableStateOf(false) }
    var confirmDeleteAccount by remember { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        onLoad()
    }
    LaunchedEffect(state.sessionTerminated) {
        if (state.sessionTerminated) onSessionEnded()
    }

    if (confirmDeleteData) {
        AlertDialog(
            onDismissRequest = { confirmDeleteData = false },
            title = { Text(stringResource(R.string.settings_dialog_delete_data_title)) },
            text = { Text(stringResource(R.string.settings_dialog_delete_data_body)) },
            confirmButton = {
                TextButton(
                    onClick = {
                        confirmDeleteData = false
                        onDeletePersonalData()
                    },
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(stringResource(R.string.settings_btn_delete_data))
                }
            },
            dismissButton = {
                TextButton(
                    onClick = { confirmDeleteData = false },
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(stringResource(R.string.action_cancel))
                }
            },
        )
    }

    if (confirmDeleteAccount) {
        AlertDialog(
            onDismissRequest = { confirmDeleteAccount = false },
            title = { Text(stringResource(R.string.settings_dialog_delete_account_title)) },
            text = { Text(stringResource(R.string.settings_dialog_delete_account_body)) },
            confirmButton = {
                TextButton(
                    onClick = {
                        confirmDeleteAccount = false
                        onDeleteAccount()
                    },
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(
                        text = stringResource(R.string.settings_btn_delete_account),
                        color = MaterialTheme.colorScheme.error,
                    )
                }
            },
            dismissButton = {
                TextButton(
                    onClick = { confirmDeleteAccount = false },
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(stringResource(R.string.action_cancel))
                }
            },
        )
    }

    Scaffold { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(24.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    text = stringResource(R.string.settings_title),
                    style = MaterialTheme.typography.headlineSmall,
                    modifier = Modifier.weight(1f),
                )
                TextButton(
                    onClick = onNavigateBack,
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(stringResource(R.string.action_back))
                }
            }

            if (state.isLoading && state.profile == null) {
                StyloLoadingSkeleton(rowCount = 3)
            }

            state.profile?.let { user ->
                Card(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(16.dp)) {
                        Text(
                            text = "${user.firstName} ${user.lastName}",
                            style = MaterialTheme.typography.titleMedium,
                        )
                        Text(text = user.email, style = MaterialTheme.typography.bodyMedium)
                        Text(
                            text = if (user.phoneVerified) {
                                stringResource(R.string.settings_phone_verified)
                            } else {
                                stringResource(R.string.settings_phone_not_verified)
                            },
                            style = MaterialTheme.typography.bodySmall,
                        )
                    }
                }
            }

            // F12-1: Theme selector (Sistem Varsayılanı / Açık / Koyu)
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(
                    modifier = Modifier.padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    Text(
                        text = stringResource(R.string.settings_theme_section_title),
                        style = MaterialTheme.typography.titleMedium,
                    )
                    Text(
                        text = stringResource(R.string.settings_theme_section_subtitle),
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    FlowRow(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        val options = listOf(
                            ThemeMode.SYSTEM to stringResource(R.string.settings_theme_system),
                            ThemeMode.LIGHT to stringResource(R.string.settings_theme_light),
                            ThemeMode.DARK to stringResource(R.string.settings_theme_dark),
                        )
                        options.forEach { (mode, label) ->
                            FilterChip(
                                selected = state.themeMode == mode,
                                onClick = { onSelectThemeMode(mode) },
                                label = { Text(label) },
                                modifier = Modifier.minTouchTarget(),
                            )
                        }
                    }
                }
            }

            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(16.dp)) {
                    Text(
                        text = stringResource(R.string.settings_kvkk_section_title),
                        style = MaterialTheme.typography.titleMedium,
                    )
                    Text(
                        text = stringResource(R.string.settings_kvkk_version_approved, state.kvkkVersion),
                        style = MaterialTheme.typography.bodySmall,
                    )
                    Spacer(modifier = Modifier.height(8.dp))

                    ConsentSwitchRow(
                        title = stringResource(R.string.settings_consent_photo),
                        checked = state.photoConsentActive,
                        onCheckedChange = { onToggleConsent(ConsentTypes.ACIK_RIZA_FOTO, it) },
                    )
                    ConsentSwitchRow(
                        title = stringResource(R.string.settings_consent_cross_border),
                        checked = state.crossBorderAiConsentActive,
                        onCheckedChange = { onToggleConsent(ConsentTypes.YURTDISI_AKTARIM_AI, it) },
                    )
                    ConsentSwitchRow(
                        title = stringResource(R.string.settings_consent_marketing),
                        checked = state.marketingConsentActive,
                        onCheckedChange = { onToggleConsent(ConsentTypes.PAZARLAMA, it) },
                    )
                }
            }

            state.statusMessage?.let {
                Text(text = it, color = MaterialTheme.colorScheme.primary)
            }
            state.errorMessage?.let { msg ->
                StyloErrorCard(
                    message = msg,
                    requestId = state.errorRequestId,
                    onRetry = onLoad,
                )
            }

            OutlinedButton(
                onClick = { onLogout(false) },
                enabled = !state.isLoading,
                modifier = Modifier
                    .fillMaxWidth()
                    .minTouchTarget(),
            ) {
                Text(stringResource(R.string.settings_btn_logout))
            }

            OutlinedButton(
                onClick = { onLogout(true) },
                enabled = !state.isLoading,
                modifier = Modifier
                    .fillMaxWidth()
                    .minTouchTarget(),
            ) {
                Text(stringResource(R.string.settings_btn_logout_all))
            }

            OutlinedButton(
                onClick = { confirmDeleteData = true },
                enabled = !state.isLoading,
                modifier = Modifier
                    .fillMaxWidth()
                    .minTouchTarget(),
            ) {
                Text(stringResource(R.string.settings_btn_delete_data))
            }

            Button(
                onClick = { confirmDeleteAccount = true },
                enabled = !state.isLoading,
                colors = ButtonDefaults.buttonColors(
                    containerColor = MaterialTheme.colorScheme.error,
                    contentColor = MaterialTheme.colorScheme.onError,
                ),
                modifier = Modifier
                    .fillMaxWidth()
                    .minTouchTarget(),
            ) {
                Text(stringResource(R.string.settings_btn_delete_account))
            }
        }
    }
}

@Composable
private fun ConsentSwitchRow(
    title: String,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit,
) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .minTouchTarget()
            .toggleable(
                value = checked,
                role = Role.Switch,
                onValueChange = onCheckedChange,
            )
            .padding(vertical = 6.dp),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            text = title,
            modifier = Modifier
                .weight(1f)
                .padding(end = 12.dp),
        )
        Switch(checked = checked, onCheckedChange = null)
    }
}
