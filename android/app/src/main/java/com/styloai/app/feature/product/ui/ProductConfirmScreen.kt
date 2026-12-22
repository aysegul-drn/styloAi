package com.styloai.app.feature.product.ui

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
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
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ProductConfirmScreen(
    state: ProductParseUiState,
    onLinkChange: (String) -> Unit,
    onParseLink: () -> Unit,
    onPickScreenshotBytes: (ByteArray, String, String) -> Unit,
    onUpdateForm: ((ProductConfirmFormState) -> ProductConfirmFormState) -> Unit,
    onConfirmSave: () -> Unit,
    onOpenFitReport: (String) -> Unit = {},
    onNavigateBack: () -> Unit,
) {
    val context = LocalContext.current
    val photoPicker = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.PickVisualMedia(),
    ) { uri ->
        if (uri != null) {
            val mimeType = context.contentResolver.getType(uri) ?: "image/jpeg"
            val bytes = context.contentResolver.openInputStream(uri)?.use { it.readBytes() }
            if (bytes != null) {
                onPickScreenshotBytes(bytes, "shared_screenshot.jpg", mimeType)
            }
        }
    }

    Scaffold(modifier = Modifier.fillMaxSize()) { innerPadding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding)
                .padding(16.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                Text(
                    text = "Ürün Çözümleme ve Onay",
                    style = MaterialTheme.typography.headlineSmall,
                )
                OutlinedButton(onClick = onNavigateBack) {
                    Text("Geri")
                }
            }

            OutlinedTextField(
                value = state.linkInput,
                onValueChange = onLinkChange,
                label = { Text("Ürün Bağlantısı (HTTPS)") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )

            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(
                    onClick = onParseLink,
                    enabled = !state.isLoading,
                    modifier = Modifier.weight(1f),
                ) {
                    Text("Linki Çözümle")
                }
                OutlinedButton(
                    onClick = {
                        photoPicker.launch(
                            PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly),
                        )
                    },
                    enabled = !state.isLoading,
                    modifier = Modifier.weight(1f),
                ) {
                    Text("Ekran Görüntüsü Seç")
                }
            }

            if (state.isLoading) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.Center,
                ) {
                    CircularProgressIndicator()
                }
            }

            state.errorMessage?.let { msg ->
                Card(
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.errorContainer,
                    ),
                ) {
                    Text(
                        text = msg,
                        color = MaterialTheme.colorScheme.onErrorContainer,
                        modifier = Modifier.padding(12.dp),
                    )
                }
            }

            state.infoMessage?.let { msg ->
                Card(
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.secondaryContainer,
                    ),
                ) {
                    Text(
                        text = msg,
                        color = MaterialTheme.colorScheme.onSecondaryContainer,
                        modifier = Modifier.padding(12.dp),
                    )
                }
            }

            state.product?.let { product ->
                Text(
                    text = "Güven skoru: ${(product.confidence * 100).toInt()}% • Kaynak: ${product.source}",
                    style = MaterialTheme.typography.bodySmall,
                )

                OutlinedTextField(
                    value = state.form.title,
                    onValueChange = { v -> onUpdateForm { it.copy(title = v) } },
                    label = { Text("Ürün Başlığı") },
                    modifier = Modifier.fillMaxWidth(),
                )

                OutlinedTextField(
                    value = state.form.brand,
                    onValueChange = { v -> onUpdateForm { it.copy(brand = v) } },
                    label = { Text("Marka") },
                    modifier = Modifier.fillMaxWidth(),
                )

                OutlinedTextField(
                    value = state.form.category,
                    onValueChange = { v -> onUpdateForm { it.copy(category = v) } },
                    label = { Text("Kategori (ör. elbise, gomlek, pantolon)") },
                    modifier = Modifier.fillMaxWidth(),
                )

                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(
                        value = state.form.fabricName,
                        onValueChange = { v -> onUpdateForm { it.copy(fabricName = v) } },
                        label = { Text("Ana Kumaş (ör. Pamuk)") },
                        modifier = Modifier.weight(2f),
                    )
                    OutlinedTextField(
                        value = state.form.fabricPct,
                        onValueChange = { v -> onUpdateForm { it.copy(fabricPct = v) } },
                        label = { Text("%") },
                        modifier = Modifier.weight(1f),
                    )
                }

                Text(text = "Kalıp (Fit)", style = MaterialTheme.typography.labelLarge)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    listOf("slim" to "Slim", "regular" to "Regular", "oversize" to "Oversize").forEach { (value, label) ->
                        FilterChip(
                            selected = state.form.fit == value,
                            onClick = { onUpdateForm { it.copy(fit = value) } },
                            label = { Text(label) },
                        )
                    }
                }

                Text(text = "Esneklik", style = MaterialTheme.typography.labelLarge)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    listOf("none" to "Yok", "low" to "Az", "high" to "Yüksek").forEach { (value, label) ->
                        FilterChip(
                            selected = state.form.stretch == value,
                            onClick = { onUpdateForm { it.copy(stretch = value) } },
                            label = { Text(label) },
                        )
                    }
                }

                Spacer(modifier = Modifier.height(8.dp))
                Button(
                    onClick = onConfirmSave,
                    enabled = !state.isSaving,
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text(if (state.isSaving) "Kaydediliyor..." else "Ürünü Onayla ve Kaydet")
                }

                OutlinedButton(
                    onClick = { onOpenFitReport(product.id) },
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text("Beden Uyum Raporunu Gör")
                }
            }
        }
    }
}
