package com.styloai.app.feature.profile.ui

import androidx.compose.foundation.Canvas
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
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.styloai.app.R
import com.styloai.app.feature.profile.domain.LengthUnit
import com.styloai.app.feature.profile.domain.MeasurementFormInputs
import com.styloai.app.feature.profile.domain.MeasurementGuidePoint
import com.styloai.app.ui.components.StyloErrorCard
import com.styloai.app.ui.components.minTouchTarget

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun MeasurementStepperScreen(
    state: BodyProfileUiState,
    onLoad: () -> Unit,
    onSelectUnit: (LengthUnit) -> Unit,
    onFocusGuidePoint: (MeasurementGuidePoint) -> Unit,
    onUpdateForm: ((MeasurementFormInputs) -> MeasurementFormInputs) -> Unit,
    onNextStep: () -> Unit,
    onPreviousStep: () -> Unit,
    onSubmit: () -> Unit,
    onNavigateToPhoto: () -> Unit,
    onNavigateBack: () -> Unit,
) {
    LaunchedEffect(Unit) {
        onLoad()
    }

    val unitLabel = stringResource(state.form.unit.labelRes)
    val weightUnitLabel = stringResource(R.string.unit_kg)
    val stepTitles = listOf(
        stringResource(R.string.profile_step_1_title),
        stringResource(R.string.profile_step_2_title),
        stringResource(R.string.profile_step_3_title),
    )
    val stepProgressCd = stringResource(
        R.string.cd_profile_step_progress,
        state.currentStep + 1,
        state.totalSteps,
    )

    Scaffold(modifier = Modifier.fillMaxSize()) { innerPadding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding)
                .padding(horizontal = 20.dp, vertical = 16.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            FlowRow(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    TextButton(
                        onClick = onNavigateBack,
                        modifier = Modifier.minTouchTarget(),
                    ) {
                        Text(stringResource(R.string.action_back))
                    }
                    Text(
                        text = stringResource(R.string.profile_title),
                        style = MaterialTheme.typography.titleLarge,
                    )
                }
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    FilterChip(
                        selected = state.form.unit == LengthUnit.CM,
                        onClick = { onSelectUnit(LengthUnit.CM) },
                        label = { Text(stringResource(R.string.unit_cm)) },
                        modifier = Modifier.minTouchTarget(),
                    )
                    FilterChip(
                        selected = state.form.unit == LengthUnit.INCH,
                        onClick = { onSelectUnit(LengthUnit.INCH) },
                        label = { Text(stringResource(R.string.unit_inch)) },
                        modifier = Modifier.minTouchTarget(),
                    )
                }
            }

            LinearProgressIndicator(
                progress = { (state.currentStep + 1).toFloat() / state.totalSteps.toFloat() },
                modifier = Modifier
                    .fillMaxWidth()
                    .semantics { contentDescription = stepProgressCd },
            )

            Text(
                text = stepTitles.getOrElse(state.currentStep) { "" },
                style = MaterialTheme.typography.titleMedium,
                color = MaterialTheme.colorScheme.primary,
            )

            MeasurementSilhouetteGuideCard(
                focusedPoint = state.focusedPoint,
            )

            when (state.currentStep) {
                0 -> {
                    MeasurementNumberField(
                        value = state.form.heightInput,
                        onValueChange = { v -> onUpdateForm { it.copy(heightInput = v) } },
                        label = stringResource(R.string.profile_field_height_required, unitLabel),
                        supportingHint = if (state.form.unit == LengthUnit.CM) {
                            stringResource(R.string.profile_hint_height_cm)
                        } else {
                            stringResource(R.string.profile_hint_height_inch)
                        },
                        errorText = state.fieldErrors["height"],
                        onFocused = { onFocusGuidePoint(MeasurementGuidePoint.HEIGHT) },
                    )
                    MeasurementNumberField(
                        value = state.form.weightKgInput,
                        onValueChange = { v -> onUpdateForm { it.copy(weightKgInput = v) } },
                        label = stringResource(R.string.profile_field_weight_required, weightUnitLabel),
                        supportingHint = stringResource(R.string.profile_hint_weight_kg),
                        errorText = state.fieldErrors["weight"],
                        onFocused = { onFocusGuidePoint(MeasurementGuidePoint.HEIGHT) },
                    )
                }

                1 -> {
                    MeasurementNumberField(
                        value = state.form.chestInput,
                        onValueChange = { v -> onUpdateForm { it.copy(chestInput = v) } },
                        label = stringResource(R.string.profile_field_chest_required, unitLabel),
                        supportingHint = stringResource(R.string.profile_hint_chest),
                        errorText = state.fieldErrors["chest"],
                        onFocused = { onFocusGuidePoint(MeasurementGuidePoint.CHEST) },
                    )
                    MeasurementNumberField(
                        value = state.form.waistInput,
                        onValueChange = { v -> onUpdateForm { it.copy(waistInput = v) } },
                        label = stringResource(R.string.profile_field_waist_required, unitLabel),
                        supportingHint = stringResource(R.string.profile_hint_waist),
                        errorText = state.fieldErrors["waist"],
                        onFocused = { onFocusGuidePoint(MeasurementGuidePoint.WAIST) },
                    )
                    MeasurementNumberField(
                        value = state.form.shoulderInput,
                        onValueChange = { v -> onUpdateForm { it.copy(shoulderInput = v) } },
                        label = stringResource(R.string.profile_field_shoulder_optional, unitLabel),
                        supportingHint = stringResource(R.string.profile_hint_shoulder),
                        errorText = state.fieldErrors["shoulder"],
                        onFocused = { onFocusGuidePoint(MeasurementGuidePoint.SHOULDER) },
                    )
                }

                else -> {
                    MeasurementNumberField(
                        value = state.form.hipInput,
                        onValueChange = { v -> onUpdateForm { it.copy(hipInput = v) } },
                        label = stringResource(R.string.profile_field_hip_required, unitLabel),
                        supportingHint = stringResource(R.string.profile_hint_hip),
                        errorText = state.fieldErrors["hip"],
                        onFocused = { onFocusGuidePoint(MeasurementGuidePoint.HIP) },
                    )
                    MeasurementNumberField(
                        value = state.form.inseamInput,
                        onValueChange = { v -> onUpdateForm { it.copy(inseamInput = v) } },
                        label = stringResource(R.string.profile_field_inseam_optional, unitLabel),
                        supportingHint = stringResource(R.string.profile_hint_inseam),
                        errorText = state.fieldErrors["inseam"],
                        onFocused = { onFocusGuidePoint(MeasurementGuidePoint.INSEAM) },
                    )
                }
            }

            state.errorMessage?.let { msg ->
                StyloErrorCard(
                    message = msg,
                    requestId = state.errorRequestId,
                    onRetry = onLoad,
                )
            }

            state.statusMessage?.let { msg ->
                Text(
                    text = msg,
                    color = MaterialTheme.colorScheme.primary,
                    style = MaterialTheme.typography.bodyMedium,
                )
            }

            state.savedProfile?.let { saved ->
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.secondaryContainer,
                    ),
                ) {
                    Column(modifier = Modifier.padding(14.dp)) {
                        Text(
                            text = stringResource(
                                R.string.profile_calculated_body_shape,
                                saved.bodyShapeLabelTr,
                            ),
                            style = MaterialTheme.typography.titleSmall,
                            color = MaterialTheme.colorScheme.onSecondaryContainer,
                        )
                        Spacer(modifier = Modifier.height(6.dp))
                        OutlinedButton(
                            onClick = onNavigateToPhoto,
                            modifier = Modifier.minTouchTarget(),
                        ) {
                            Text(stringResource(R.string.profile_btn_go_to_photo))
                        }
                    }
                }
            }

            FlowRow(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(12.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                if (state.currentStep > 0) {
                    OutlinedButton(
                        onClick = onPreviousStep,
                        modifier = Modifier
                            .weight(1f)
                            .minTouchTarget(),
                        enabled = !state.isLoading,
                    ) {
                        Text(stringResource(R.string.profile_btn_prev_step))
                    }
                }
                if (state.currentStep < state.totalSteps - 1) {
                    Button(
                        onClick = onNextStep,
                        modifier = Modifier
                            .weight(1f)
                            .minTouchTarget(),
                        enabled = !state.isLoading,
                    ) {
                        Text(stringResource(R.string.action_continue))
                    }
                } else {
                    Button(
                        onClick = onSubmit,
                        modifier = Modifier
                            .weight(1f)
                            .minTouchTarget(),
                        enabled = !state.isLoading,
                    ) {
                        Text(
                            if (state.isLoading) {
                                stringResource(R.string.action_saving)
                            } else {
                                stringResource(R.string.profile_btn_save_measurements)
                            },
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun MeasurementNumberField(
    value: String,
    onValueChange: (String) -> Unit,
    label: String,
    supportingHint: String,
    errorText: String?,
    onFocused: () -> Unit,
) {
    OutlinedTextField(
        value = value,
        onValueChange = onValueChange,
        label = { Text(label) },
        isError = errorText != null,
        supportingText = {
            Text(text = errorText ?: supportingHint)
        },
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
        singleLine = true,
        modifier = Modifier
            .fillMaxWidth()
            .onFocusChanged { focusState ->
                if (focusState.isFocused) {
                    onFocused()
                }
            },
    )
}

@Composable
private fun MeasurementSilhouetteGuideCard(
    focusedPoint: MeasurementGuidePoint,
) {
    val silhouetteStroke = MaterialTheme.colorScheme.outline
    val highlightColor = MaterialTheme.colorScheme.primary
    val guideMuted = MaterialTheme.colorScheme.outlineVariant

    val pointLabel = stringResource(focusedPoint.labelRes)
    val guideInstruction = when (focusedPoint) {
        MeasurementGuidePoint.HEIGHT -> stringResource(R.string.profile_guide_height_desc)
        MeasurementGuidePoint.SHOULDER -> stringResource(R.string.profile_guide_shoulder_desc)
        MeasurementGuidePoint.CHEST -> stringResource(R.string.profile_guide_chest_desc)
        MeasurementGuidePoint.WAIST -> stringResource(R.string.profile_guide_waist_desc)
        MeasurementGuidePoint.HIP -> stringResource(R.string.profile_guide_hip_desc)
        MeasurementGuidePoint.INSEAM -> stringResource(R.string.profile_guide_inseam_desc)
    }
    val silhouetteCd = stringResource(
        R.string.cd_profile_silhouette_guide,
        pointLabel,
        guideInstruction,
    )

    Card(
        modifier = Modifier
            .fillMaxWidth()
            .semantics(mergeDescendants = true) {
                contentDescription = silhouetteCd
            },
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.55f),
        ),
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(12.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Text(
                text = stringResource(R.string.profile_guide_header, pointLabel),
                style = MaterialTheme.typography.labelLarge,
                color = highlightColor,
            )
            Canvas(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(190.dp)
                    .padding(vertical = 6.dp),
            ) {
                val cx = size.width * 0.5f
                val topY = size.height * 0.06f
                val bottomY = size.height * 0.94f
                val h = bottomY - topY
                val dashed = PathEffect.dashPathEffect(floatArrayOf(10f, 8f), 0f)

                val headRadius = h * 0.075f
                drawCircle(
                    color = silhouetteStroke,
                    radius = headRadius,
                    center = Offset(cx, topY + headRadius),
                    style = Stroke(width = 3.5f),
                )
                val torsoTop = topY + headRadius * 2.3f
                val torsoWidth = h * 0.24f
                val torsoHeight = h * 0.36f
                drawRoundRect(
                    color = silhouetteStroke,
                    topLeft = Offset(cx - torsoWidth / 2f, torsoTop),
                    size = Size(torsoWidth, torsoHeight),
                    cornerRadius = CornerRadius(22f, 22f),
                    style = Stroke(width = 3.5f),
                )
                val legTop = torsoTop + torsoHeight
                val legHeight = bottomY - legTop
                val legWidth = torsoWidth * 0.36f
                drawRoundRect(
                    color = silhouetteStroke,
                    topLeft = Offset(cx - torsoWidth * 0.42f, legTop),
                    size = Size(legWidth, legHeight),
                    cornerRadius = CornerRadius(12f, 12f),
                    style = Stroke(width = 3f),
                )
                drawRoundRect(
                    color = silhouetteStroke,
                    topLeft = Offset(cx + torsoWidth * 0.06f, legTop),
                    size = Size(legWidth, legHeight),
                    cornerRadius = CornerRadius(12f, 12f),
                    style = Stroke(width = 3f),
                )

                fun drawHorizontalMarker(y: Float, active: Boolean) {
                    val col: Color = if (active) highlightColor else guideMuted
                    val strokeW = if (active) 5f else 2f
                    val halfSpan = torsoWidth * 0.72f
                    drawLine(
                        color = col,
                        start = Offset(cx - halfSpan, y),
                        end = Offset(cx + halfSpan, y),
                        strokeWidth = strokeW,
                        pathEffect = if (active) null else dashed,
                    )
                    if (active) {
                        drawCircle(col, radius = 7f, center = Offset(cx - halfSpan, y))
                        drawCircle(col, radius = 7f, center = Offset(cx + halfSpan, y))
                    }
                }

                val heightX = cx - torsoWidth * 0.95f
                val heightActive = focusedPoint == MeasurementGuidePoint.HEIGHT
                drawLine(
                    color = if (heightActive) highlightColor else guideMuted,
                    start = Offset(heightX, topY),
                    end = Offset(heightX, bottomY),
                    strokeWidth = if (heightActive) 5f else 2f,
                    pathEffect = if (heightActive) null else dashed,
                )
                if (heightActive) {
                    drawCircle(highlightColor, radius = 7f, center = Offset(heightX, topY))
                    drawCircle(highlightColor, radius = 7f, center = Offset(heightX, bottomY))
                }

                drawHorizontalMarker(torsoTop + torsoHeight * 0.08f, focusedPoint == MeasurementGuidePoint.SHOULDER)
                drawHorizontalMarker(torsoTop + torsoHeight * 0.32f, focusedPoint == MeasurementGuidePoint.CHEST)
                drawHorizontalMarker(torsoTop + torsoHeight * 0.62f, focusedPoint == MeasurementGuidePoint.WAIST)
                drawHorizontalMarker(torsoTop + torsoHeight * 0.92f, focusedPoint == MeasurementGuidePoint.HIP)

                val inseamActive = focusedPoint == MeasurementGuidePoint.INSEAM
                drawLine(
                    color = if (inseamActive) highlightColor else guideMuted,
                    start = Offset(cx, legTop + 4f),
                    end = Offset(cx, bottomY),
                    strokeWidth = if (inseamActive) 5f else 2f,
                    pathEffect = if (inseamActive) null else dashed,
                )
                if (inseamActive) {
                    drawCircle(highlightColor, radius = 7f, center = Offset(cx, legTop + 4f))
                    drawCircle(highlightColor, radius = 7f, center = Offset(cx, bottomY))
                }
            }
            Text(
                text = guideInstruction,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}
