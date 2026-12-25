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
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.styloai.app.R
import com.styloai.app.ui.components.StyloEmptyState
import com.styloai.app.ui.components.StyloErrorCard
import com.styloai.app.ui.components.StyloLoadingSkeleton
import com.styloai.app.ui.components.minTouchTarget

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
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    text = stringResource(R.string.product_title),
                    style = MaterialTheme.typography.headlineSmall,
                    modifier = Modifier.weight(1f),
                )
                OutlinedButton(
                    onClick = onNavigateBack,
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(stringResource(R.string.action_back))
                }
            }

            OutlinedTextField(
                value = state.linkInput,
                onValueChange = onLinkChange,
                label = { Text(stringResource(R.string.product_label_https_link)) },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )

            FlowRow(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Button(
                    onClick = onParseLink,
                    enabled = !state.isLoading,
                    modifier = Modifier
                        .weight(1f)
                        .minTouchTarget(),
                ) {
                    Text(stringResource(R.string.product_btn_parse_link))
                }
                OutlinedButton(
                    onClick = {
                        photoPicker.launch(
                            PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly),
                        )
                    },
                    enabled = !state.isLoading,
                    modifier = Modifier
                        .weight(1f)
                        .minTouchTarget(),
                ) {
                    Text(stringResource(R.string.product_btn_pick_screenshot))
                }
            }

            if (state.isLoading) {
                StyloLoadingSkeleton(rowCount = 4)
            }

            state.errorMessage?.let { msg ->
                StyloErrorCard(
                    message = msg,
                    requestId = state.errorRequestId,
                    onRetry = if (state.linkInput.isNotBlank()) onParseLink else null,
                )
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

            if (!state.isLoading && state.product == null && state.errorMessage == null) {
                StyloEmptyState(
                    title = stringResource(R.string.product_empty_title),
                    description = stringResource(R.string.product_empty_body),
                    primaryActionLabel = stringResource(R.string.product_btn_pick_screenshot),
                    onPrimaryAction = {
                        photoPicker.launch(
                            PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly),
                        )
                    },
                )
            }

            state.product?.let { product ->
                Text(
                    text = stringResource(
                        R.string.product_confidence_and_source,
                        (product.confidence * 100).toInt(),
                        product.source,
                    ),
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )

                OutlinedTextField(
                    value = state.form.title,
                    onValueChange = { v -> onUpdateForm { it.copy(title = v) } },
                    label = { Text(stringResource(R.string.product_label_title)) },
                    modifier = Modifier.fillMaxWidth(),
                )

                OutlinedTextField(
                    value = state.form.brand,
                    onValueChange = { v -> onUpdateForm { it.copy(brand = v) } },
                    label = { Text(stringResource(R.string.product_label_brand)) },
                    modifier = Modifier.fillMaxWidth(),
                )

                OutlinedTextField(
                    value = state.form.category,
                    onValueChange = { v -> onUpdateForm { it.copy(category = v) } },
                    label = { Text(stringResource(R.string.product_label_category)) },
                    modifier = Modifier.fillMaxWidth(),
                )

                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(
                        value = state.form.fabricName,
                        onValueChange = { v -> onUpdateForm { it.copy(fabricName = v) } },
                        label = { Text(stringResource(R.string.product_label_primary_fabric)) },
                        modifier = Modifier.weight(2f),
                    )
                    OutlinedTextField(
                        value = state.form.fabricPct,
                        onValueChange = { v -> onUpdateForm { it.copy(fabricPct = v) } },
                        label = { Text(stringResource(R.string.product_label_percent)) },
                        modifier = Modifier.weight(1f),
                    )
                }

                Text(
                    text = stringResource(R.string.product_label_fit),
                    style = MaterialTheme.typography.labelLarge,
                )
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    val fits = listOf(
                        "slim" to stringResource(R.string.product_fit_slim),
                        "regular" to stringResource(R.string.product_fit_regular),
                        "oversize" to stringResource(R.string.product_fit_oversize),
                    )
                    fits.forEach { (value, label) ->
                        FilterChip(
                            selected = state.form.fit == value,
                            onClick = { onUpdateForm { it.copy(fit = value) } },
                            label = { Text(label) },
                            modifier = Modifier.minTouchTarget(),
                        )
                    }
                }

                Text(
                    text = stringResource(R.string.product_label_stretch),
                    style = MaterialTheme.typography.labelLarge,
                )
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    val stretches = listOf(
                        "none" to stringResource(R.string.product_stretch_none),
                        "low" to stringResource(R.string.product_stretch_low),
                        "high" to stringResource(R.string.product_stretch_high),
                    )
                    stretches.forEach { (value, label) ->
                        FilterChip(
                            selected = state.form.stretch == value,
                            onClick = { onUpdateForm { it.copy(stretch = value) } },
                            label = { Text(label) },
                            modifier = Modifier.minTouchTarget(),
                        )
                    }
                }

                Spacer(modifier = Modifier.height(8.dp))
                Button(
                    onClick = onConfirmSave,
                    enabled = !state.isSaving,
                    modifier = Modifier
                        .fillMaxWidth()
                        .minTouchTarget(),
                ) {
                    Text(
                        if (state.isSaving) {
                            stringResource(R.string.action_saving)
                        } else {
                            stringResource(R.string.product_btn_confirm_save)
                        },
                    )
                }

                OutlinedButton(
                    onClick = { onOpenFitReport(product.id) },
                    modifier = Modifier
                        .fillMaxWidth()
                        .minTouchTarget(),
                ) {
                    Text(stringResource(R.string.product_btn_view_fit_report))
                }
            }
        }
    }
}
