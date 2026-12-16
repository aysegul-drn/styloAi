package com.styloai.app.feature.settings.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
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
import androidx.compose.ui.unit.dp
import com.styloai.app.feature.auth.data.ConsentTypes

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
            title = { Text("Verilerimi Sil") },
            text = {
                Text(
                    "Telefon, doğum yılı ve isteğe bağlı açık rıza verileriniz kalıcı olarak " +
                        "temizlenecek. Hesabınız açık kalmaya devam edecek. Onaylıyor musunuz?",
                )
            },
            confirmButton = {
                TextButton(
                    onClick = {
                        confirmDeleteData = false
                        onDeletePersonalData()
                    },
                ) {
                    Text("Verilerimi Sil")
                }
            },
            dismissButton = {
                TextButton(onClick = { confirmDeleteData = false }) {
                    Text("Vazgeç")
                }
            },
        )
    }

    if (confirmDeleteAccount) {
        AlertDialog(
            onDismissRequest = { confirmDeleteAccount = false },
            title = { Text("Hesabımı Kalıcı Olarak Sil") },
            text = {
                Text(
                    "Hesabınız, oturumlarınız, rıza kayıtlarınız ve tüm kişisel verileriniz " +
                        "geri döndürülemez biçimde silinecektir. Devam etmek istiyor musunuz?",
                )
            },
            confirmButton = {
                TextButton(
                    onClick = {
                        confirmDeleteAccount = false
                        onDeleteAccount()
                    },
                ) {
                    Text("Hesabımı Sil", color = MaterialTheme.colorScheme.error)
                }
            },
            dismissButton = {
                TextButton(onClick = { confirmDeleteAccount = false }) {
                    Text("Vazgeç")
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
                Text(text = "Ayarlar ve Gizlilik", style = MaterialTheme.typography.headlineSmall)
                TextButton(onClick = onNavigateBack) { Text("Geri") }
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
                            text = if (user.phoneVerified) "Telefon doğrulandı" else "Telefon doğrulanmadı",
                            style = MaterialTheme.typography.bodySmall,
                        )
                    }
                }
            }

            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(16.dp)) {
                    Text(text = "KVKK Rıza Yönetimi", style = MaterialTheme.typography.titleMedium)
                    Text(
                        text = "KVKK Aydınlatma Metni Sürümü: ${state.kvkkVersion} (Onaylı)",
                        style = MaterialTheme.typography.bodySmall,
                    )
                    Spacer(modifier = Modifier.height(8.dp))

                    ConsentSwitchRow(
                        title = "Fotoğraf İşleme Açık Rızası",
                        checked = state.photoConsentActive,
                        onCheckedChange = { onToggleConsent(ConsentTypes.ACIK_RIZA_FOTO, it) },
                    )
                    ConsentSwitchRow(
                        title = "Yurt Dışı AI Aktarım Rızası",
                        checked = state.crossBorderAiConsentActive,
                        onCheckedChange = { onToggleConsent(ConsentTypes.YURTDISI_AKTARIM_AI, it) },
                    )
                    ConsentSwitchRow(
                        title = "Pazarlama Bildirimleri",
                        checked = state.marketingConsentActive,
                        onCheckedChange = { onToggleConsent(ConsentTypes.PAZARLAMA, it) },
                    )
                }
            }

            state.statusMessage?.let {
                Text(text = it, color = MaterialTheme.colorScheme.primary)
            }
            state.errorMessage?.let {
                Text(text = it, color = MaterialTheme.colorScheme.error)
            }

            OutlinedButton(
                onClick = { onLogout(false) },
                enabled = !state.isLoading,
                modifier = Modifier.fillMaxWidth(),
            ) {
                Text("Çıkış Yap")
            }

            OutlinedButton(
                onClick = { onLogout(true) },
                enabled = !state.isLoading,
                modifier = Modifier.fillMaxWidth(),
            ) {
                Text("Tüm Cihazlardan Çıkış Yap")
            }

            OutlinedButton(
                onClick = { confirmDeleteData = true },
                enabled = !state.isLoading,
                modifier = Modifier.fillMaxWidth(),
            ) {
                Text("Verilerimi Sil")
            }

            Button(
                onClick = { confirmDeleteAccount = true },
                enabled = !state.isLoading,
                colors = ButtonDefaults.buttonColors(
                    containerColor = MaterialTheme.colorScheme.error,
                ),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Text("Hesabımı Sil")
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
            .padding(vertical = 4.dp),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(text = title, modifier = Modifier.weight(1f))
        Switch(checked = checked, onCheckedChange = onCheckedChange)
    }
}
