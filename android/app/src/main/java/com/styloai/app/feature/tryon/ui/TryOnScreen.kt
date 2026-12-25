package com.styloai.app.feature.tryon.ui

import android.Manifest
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.pluralStringResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.styloai.app.R
import com.styloai.app.core.image.StyloImageCacheKeys
import com.styloai.app.feature.tryon.background.TryOnBackgroundWorker
import com.styloai.app.feature.tryon.background.TryOnNotificationHelper
import com.styloai.app.feature.tryon.data.TryOnReportReason
import com.styloai.app.feature.tryon.data.TryOnStates
import com.styloai.app.ui.components.StyloErrorCard
import com.styloai.app.ui.components.minTouchTarget
import com.styloai.app.ui.security.SecureScreenEffect
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import okhttp3.OkHttpClient

private val STYLE_AND_CARE_TIP_RES_IDS = listOf(
    R.string.tryon_tip_1,
    R.string.tryon_tip_2,
    R.string.tryon_tip_3,
    R.string.tryon_tip_4,
    R.string.tryon_tip_5,
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TryOnScreen(
    productId: String,
    existingJobId: String?,
    state: TryOnUiState,
    httpClient: OkHttpClient,
    onInitialize: (productId: String, existingJobId: String?) -> Unit,
    onRetry: () -> Unit,
    onCancel: () -> Unit,
    onGrantConsents: () -> Unit,
    onDismissConsentDialog: () -> Unit,
    onOpenReportSheet: () -> Unit,
    onDismissReportSheet: () -> Unit,
    onSubmitReport: (TryOnReportReason, String?) -> Unit,
    onAddToWardrobe: () -> Unit,
    onConsumeTransientMessages: () -> Unit,
    onNavigateToFitReport: (String) -> Unit,
    onNavigateBack: () -> Unit,
) {
    // F12-8: Prevent Recents thumbnail leak and unauthorized screen capture on biometric Magic Mirror screen
    SecureScreenEffect(enabled = true)

    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    val scope = rememberCoroutineScope()
    val snackbarHostState = remember { SnackbarHostState() }
    var overflowExpanded by remember { mutableStateOf(false) }
    var isSharingOrSaving by remember { mutableStateOf(false) }

    val msgNotifyEnabled = stringResource(R.string.tryon_snack_notify_enabled)
    val msgNotifyDenied = stringResource(R.string.tryon_snack_notify_denied)
    val msgSavedGallery = stringResource(R.string.tryon_snack_saved_gallery)
    val msgUnknownError = stringResource(R.string.err_unknown)

    val notificationPermissionLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.RequestPermission(),
    ) { granted ->
        val jobId = state.jobId
        if (!jobId.isNullOrBlank()) {
            TryOnBackgroundWorker.enqueue(context, jobId, state.productId.ifBlank { productId })
        }
        scope.launch {
            snackbarHostState.showSnackbar(if (granted) msgNotifyEnabled else msgNotifyDenied)
        }
    }

    LaunchedEffect(productId, existingJobId) {
        onInitialize(productId, existingJobId)
    }

    DisposableEffect(lifecycleOwner, state.jobId, state.phase, state.productId) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_STOP &&
                (state.phase == TryOnPhase.WAITING || state.phase == TryOnPhase.PREPARING)
            ) {
                state.jobId?.let { jobId ->
                    TryOnBackgroundWorker.enqueue(
                        context = context,
                        jobId = jobId,
                        productId = state.productId.ifBlank { productId },
                    )
                }
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
    }

    LaunchedEffect(state.reportFeedbackMessageTr, state.wardrobeMessageTr) {
        val msg = state.reportFeedbackMessageTr ?: state.wardrobeMessageTr
        if (!msg.isNullOrBlank()) {
            snackbarHostState.showSnackbar(msg)
            onConsumeTransientMessages()
        }
    }

    val moreMenuCd = stringResource(R.string.tryon_menu_more_cd)

    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text(
                            text = stringResource(R.string.tryon_title),
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.SemiBold,
                        )
                        Text(
                            text = pluralStringResource(
                                R.plurals.tryon_remaining_daily_quota,
                                state.remainingDailyQuota,
                                state.remainingDailyQuota,
                                state.dailyQuotaLimit,
                            ),
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }
                },
                navigationIcon = {
                    TextButton(
                        onClick = onNavigateBack,
                        modifier = Modifier.minTouchTarget(),
                    ) {
                        Text(stringResource(R.string.action_back))
                    }
                },
                actions = {
                    if (state.phase == TryOnPhase.DONE && !state.jobId.isNullOrBlank()) {
                        Box {
                            TextButton(
                                onClick = { overflowExpanded = true },
                                modifier = Modifier
                                    .minTouchTarget()
                                    .semantics { contentDescription = moreMenuCd },
                            ) {
                                Text("⋮", style = MaterialTheme.typography.titleLarge)
                            }
                            DropdownMenu(
                                expanded = overflowExpanded,
                                onDismissRequest = { overflowExpanded = false },
                            ) {
                                DropdownMenuItem(
                                    text = { Text(stringResource(R.string.tryon_menu_report_issue)) },
                                    onClick = {
                                        overflowExpanded = false
                                        onOpenReportSheet()
                                    },
                                    modifier = Modifier.minTouchTarget(),
                                )
                            }
                        }
                    }
                },
            )
        },
        snackbarHost = { SnackbarHost(hostState = snackbarHostState) },
    ) { innerPadding ->
        Box(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding),
        ) {
            when (state.phase) {
                TryOnPhase.IDLE,
                TryOnPhase.PREPARING,
                TryOnPhase.WAITING,
                -> TryOnWaitingContent(
                    state = state,
                    onCancel = onCancel,
                    onNotifyWhenReady = {
                        val jobId = state.jobId
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
                            !TryOnNotificationHelper.hasNotificationPermission(context)
                        ) {
                            notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
                        } else if (!jobId.isNullOrBlank()) {
                            TryOnBackgroundWorker.enqueue(
                                context = context,
                                jobId = jobId,
                                productId = state.productId.ifBlank { productId },
                            )
                            scope.launch {
                                snackbarHostState.showSnackbar(msgNotifyEnabled)
                            }
                        }
                    },
                )

                TryOnPhase.DONE -> TryOnResultContent(
                    state = state,
                    isBusy = isSharingOrSaving,
                    onOpenFitReport = {
                        onNavigateToFitReport(state.productId.ifBlank { productId })
                    },
                    onSaveClick = {
                        val url = state.resultImageUrl ?: return@TryOnResultContent
                        val jobId = state.jobId ?: return@TryOnResultContent
                        isSharingOrSaving = true
                        scope.launch {
                            val res = TryOnShareHelper.saveToGallery(context, httpClient, url, jobId)
                            isSharingOrSaving = false
                            val message = if (res.isSuccess) {
                                msgSavedGallery
                            } else {
                                context.getString(
                                    R.string.tryon_snack_save_failed,
                                    res.exceptionOrNull()?.localizedMessage ?: msgUnknownError,
                                )
                            }
                            snackbarHostState.showSnackbar(message)
                        }
                    },
                    onShareClick = {
                        val url = state.resultImageUrl ?: return@TryOnResultContent
                        val jobId = state.jobId ?: return@TryOnResultContent
                        isSharingOrSaving = true
                        scope.launch {
                            val res = TryOnShareHelper.downloadToShareCache(context, httpClient, url, jobId)
                            isSharingOrSaving = false
                            res.onSuccess { contentUri ->
                                TryOnShareHelper.launchImageShareSheet(context, contentUri)
                            }.onFailure { err ->
                                snackbarHostState.showSnackbar(
                                    context.getString(
                                        R.string.tryon_snack_share_failed,
                                        err.localizedMessage ?: msgUnknownError,
                                    ),
                                )
                            }
                        }
                    },
                    onAddToWardrobeClick = onAddToWardrobe,
                )

                TryOnPhase.FAILED,
                TryOnPhase.CANCELLED,
                -> TryOnStatusErrorContent(
                    isCancelled = state.phase == TryOnPhase.CANCELLED,
                    messageTr = state.errorMessageTr
                        ?: if (state.phase == TryOnPhase.CANCELLED) {
                            stringResource(R.string.tryon_err_cancelled_default)
                        } else {
                            stringResource(R.string.tryon_err_failed_default)
                        },
                    requestId = state.errorRequestId,
                    quotaRefunded = state.quotaRefunded,
                    onRetry = onRetry,
                    onBack = onNavigateBack,
                )
            }
        }
    }

    if (state.showConsentDialog) {
        AlertDialog(
            onDismissRequest = onDismissConsentDialog,
            title = { Text(stringResource(R.string.tryon_consent_dialog_title)) },
            text = { Text(stringResource(R.string.tryon_consent_dialog_body)) },
            confirmButton = {
                Button(
                    onClick = onGrantConsents,
                    enabled = !state.isConsentSubmitting,
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(
                        if (state.isConsentSubmitting) {
                            stringResource(R.string.action_saving)
                        } else {
                            stringResource(R.string.tryon_btn_approve_and_continue)
                        },
                    )
                }
            },
            dismissButton = {
                TextButton(
                    onClick = onDismissConsentDialog,
                    enabled = !state.isConsentSubmitting,
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(stringResource(R.string.action_cancel))
                }
            },
        )
    }

    if (state.showReportSheet) {
        ReportTryOnBottomSheet(
            isSubmitting = state.isSubmittingReport,
            onDismiss = onDismissReportSheet,
            onSubmit = onSubmitReport,
        )
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun TryOnWaitingContent(
    state: TryOnUiState,
    onCancel: () -> Unit,
    onNotifyWhenReady: () -> Unit,
) {
    var tipIndex by remember { mutableIntStateOf(0) }
    LaunchedEffect(Unit) {
        while (true) {
            delay(6_000L)
            tipIndex = (tipIndex + 1) % STYLE_AND_CARE_TIP_RES_IDS.size
        }
    }

    val totalSteps = (TryOnStates.ACTIVE_STEPS.size - 1).coerceAtLeast(1)
    val progress = ((state.stageStepIndex + 1).toFloat() / totalSteps.toFloat()).coerceIn(0.12f, 0.96f)
    val stageText = state.stageLabelTr.ifBlank {
        stringResource(TryOnStates.labelRes(state.stage))
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(20.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        ShimmerSilhouetteCard(
            modifier = Modifier
                .fillMaxWidth(0.76f)
                .aspectRatio(2f / 3f),
        )

        Spacer(modifier = Modifier.height(20.dp))

        Text(
            text = stageText,
            style = MaterialTheme.typography.titleMedium,
            fontWeight = FontWeight.SemiBold,
            textAlign = TextAlign.Center,
        )

        Spacer(modifier = Modifier.height(10.dp))

        LinearProgressIndicator(
            progress = { progress },
            modifier = Modifier
                .fillMaxWidth()
                .height(8.dp)
                .clip(RoundedCornerShape(4.dp)),
        )

        state.connectionNoticeTr?.let { notice ->
            Spacer(modifier = Modifier.height(8.dp))
            Text(
                text = notice,
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.secondary,
                textAlign = TextAlign.Center,
            )
        }

        Spacer(modifier = Modifier.height(20.dp))

        Surface(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(16.dp),
            tonalElevation = 2.dp,
        ) {
            Column(modifier = Modifier.padding(16.dp)) {
                Text(
                    text = stringResource(R.string.tryon_tip_header),
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.primary,
                    fontWeight = FontWeight.SemiBold,
                )
                Spacer(modifier = Modifier.height(6.dp))
                AnimatedContent(
                    targetState = STYLE_AND_CARE_TIP_RES_IDS[tipIndex],
                    label = "style_tip_rotation",
                ) { tipRes ->
                    Text(
                        text = stringResource(tipRes),
                        style = MaterialTheme.typography.bodyMedium,
                    )
                }
            }
        }

        Spacer(modifier = Modifier.height(24.dp))

        FlowRow(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            OutlinedButton(
                onClick = onCancel,
                enabled = !state.isCancelling,
                modifier = Modifier
                    .weight(1f)
                    .minTouchTarget(),
            ) {
                Text(
                    if (state.isCancelling) {
                        stringResource(R.string.tryon_btn_cancelling)
                    } else {
                        stringResource(R.string.tryon_btn_cancel_job)
                    },
                )
            }
            Button(
                onClick = onNotifyWhenReady,
                modifier = Modifier
                    .weight(1f)
                    .minTouchTarget(),
            ) {
                Text(stringResource(R.string.tryon_btn_notify_when_ready))
            }
        }
    }
}

@Composable
private fun ShimmerSilhouetteCard(modifier: Modifier = Modifier) {
    val transition = rememberInfiniteTransition(label = "shimmer")
    val shift by transition.animateFloat(
        initialValue = -300f,
        targetValue = 900f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 1_500, easing = LinearEasing),
            repeatMode = RepeatMode.Restart,
        ),
        label = "shimmer_shift",
    )
    val shimmerCd = stringResource(R.string.cd_tryon_shimmer_card)

    val shimmerBrush = Brush.linearGradient(
        colors = listOf(
            Color.White.copy(alpha = 0.08f),
            Color.White.copy(alpha = 0.28f),
            Color.White.copy(alpha = 0.08f),
        ),
        start = Offset(shift, 0f),
        end = Offset(shift + 300f, 500f),
    )

    Box(
        modifier = modifier
            .clip(RoundedCornerShape(24.dp))
            .background(Color(0xFF1F1D2B))
            .border(1.dp, Color.White.copy(alpha = 0.22f), RoundedCornerShape(24.dp))
            .semantics(mergeDescendants = true) { contentDescription = shimmerCd },
        contentAlignment = Alignment.Center,
    ) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .background(shimmerBrush),
        )
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            modifier = Modifier.padding(20.dp),
        ) {
            CircularProgressIndicator(color = Color.White.copy(alpha = 0.9f))
            Spacer(modifier = Modifier.height(14.dp))
            Text(
                text = stringResource(R.string.tryon_shimmer_title),
                color = Color.White,
                style = MaterialTheme.typography.bodyMedium,
                fontWeight = FontWeight.Medium,
                textAlign = TextAlign.Center,
            )
            Spacer(modifier = Modifier.height(4.dp))
            Text(
                text = stringResource(R.string.tryon_shimmer_eta),
                color = Color.White.copy(alpha = 0.8f),
                style = MaterialTheme.typography.labelSmall,
                textAlign = TextAlign.Center,
            )
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun TryOnResultContent(
    state: TryOnUiState,
    isBusy: Boolean,
    onOpenFitReport: () -> Unit,
    onSaveClick: () -> Unit,
    onShareClick: () -> Unit,
    onAddToWardrobeClick: () -> Unit,
) {
    val beforeStableKey = StyloImageCacheKeys.bodyPhotoCacheKey(
        objectKey = state.originalPhotoObjectKey,
        presignedUrl = state.originalPhotoUrl,
    )

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 16.dp, vertical = 12.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        state.fitBadge?.let { badge ->
            Surface(
                modifier = Modifier
                    .fillMaxWidth()
                    .minTouchTarget()
                    .clickable(role = Role.Button, onClick = onOpenFitReport),
                shape = RoundedCornerShape(14.dp),
                color = MaterialTheme.colorScheme.primaryContainer,
            ) {
                FlowRow(
                    modifier = Modifier.padding(horizontal = 14.dp, vertical = 12.dp),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalArrangement = Arrangement.spacedBy(4.dp),
                ) {
                    Text(
                        text = stringResource(
                            R.string.tryon_fit_badge_summary,
                            badge.recommendedSize,
                            badge.score,
                        ),
                        style = MaterialTheme.typography.labelLarge,
                        color = MaterialTheme.colorScheme.onPrimaryContainer,
                        fontWeight = FontWeight.SemiBold,
                    )
                    Text(
                        text = stringResource(R.string.tryon_fit_badge_detail_cta),
                        style = MaterialTheme.typography.labelMedium,
                        color = MaterialTheme.colorScheme.onPrimaryContainer,
                    )
                }
            }
            Spacer(modifier = Modifier.height(10.dp))
        }

        BeforeAfterSlider(
            beforeImageUrl = state.originalPhotoUrl,
            afterImageUrl = state.resultImageUrl,
            beforeStableCacheKey = beforeStableKey,
            tryOnJobId = state.jobId,
            modifier = Modifier
                .fillMaxWidth()
                .aspectRatio(2f / 3f),
        )

        Spacer(modifier = Modifier.height(10.dp))

        Surface(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(12.dp),
            color = MaterialTheme.colorScheme.surfaceVariant,
        ) {
            Text(
                text = state.disclaimerTr.ifBlank {
                    stringResource(R.string.tryon_default_disclaimer)
                },
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.padding(horizontal = 12.dp, vertical = 10.dp),
                textAlign = TextAlign.Center,
            )
        }

        Spacer(modifier = Modifier.height(14.dp))

        FlowRow(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(10.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            OutlinedButton(
                onClick = onSaveClick,
                enabled = !isBusy && !state.resultImageUrl.isNullOrBlank(),
                modifier = Modifier
                    .weight(1f)
                    .minTouchTarget(),
            ) {
                Text(stringResource(R.string.action_save))
            }
            Button(
                onClick = onShareClick,
                enabled = !isBusy && !state.resultImageUrl.isNullOrBlank(),
                modifier = Modifier
                    .weight(1f)
                    .minTouchTarget(),
            ) {
                Text(
                    if (isBusy) {
                        stringResource(R.string.action_preparing)
                    } else {
                        stringResource(R.string.action_share)
                    },
                )
            }
        }

        Spacer(modifier = Modifier.height(8.dp))

        OutlinedButton(
            onClick = onAddToWardrobeClick,
            modifier = Modifier
                .fillMaxWidth()
                .minTouchTarget(),
        ) {
            Text(stringResource(R.string.fit_btn_add_to_wardrobe))
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun TryOnStatusErrorContent(
    isCancelled: Boolean,
    messageTr: String,
    requestId: String?,
    quotaRefunded: Boolean,
    onRetry: () -> Unit,
    onBack: () -> Unit,
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(24.dp),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text(
            text = if (isCancelled) {
                stringResource(R.string.tryon_error_cancelled_title)
            } else {
                stringResource(R.string.tryon_error_failed_title)
            },
            style = MaterialTheme.typography.headlineSmall,
            fontWeight = FontWeight.SemiBold,
            textAlign = TextAlign.Center,
        )
        Spacer(modifier = Modifier.height(12.dp))

        StyloErrorCard(
            message = messageTr,
            requestId = requestId,
            onRetry = onRetry,
        )

        if (quotaRefunded) {
            Spacer(modifier = Modifier.height(10.dp))
            Surface(
                shape = RoundedCornerShape(50),
                color = MaterialTheme.colorScheme.secondaryContainer,
            ) {
                Text(
                    text = stringResource(R.string.tryon_quota_refunded_badge),
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.onSecondaryContainer,
                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp),
                )
            }
        }
        Spacer(modifier = Modifier.height(20.dp))
        FlowRow(
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            OutlinedButton(
                onClick = onBack,
                modifier = Modifier.minTouchTarget(),
            ) {
                Text(stringResource(R.string.tryon_btn_back_to_report))
            }
            Button(
                onClick = onRetry,
                modifier = Modifier.minTouchTarget(),
            ) {
                Text(stringResource(R.string.action_retry))
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun ReportTryOnBottomSheet(
    isSubmitting: Boolean,
    onDismiss: () -> Unit,
    onSubmit: (TryOnReportReason, String?) -> Unit,
) {
    var selectedReason by remember { mutableStateOf(TryOnReportReason.DISTORTED) }
    var note by remember { mutableStateOf("") }

    ModalBottomSheet(onDismissRequest = onDismiss) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp, vertical = 12.dp),
        ) {
            Text(
                text = stringResource(R.string.tryon_report_sheet_title),
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
            )
            Spacer(modifier = Modifier.height(6.dp))
            Text(
                text = stringResource(R.string.tryon_report_sheet_subtitle),
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Spacer(modifier = Modifier.height(12.dp))

            TryOnReportReason.entries.forEach { reason ->
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .minTouchTarget()
                        .selectable(
                            selected = selectedReason == reason,
                            role = Role.RadioButton,
                            onClick = { selectedReason = reason },
                        )
                        .padding(vertical = 6.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    RadioButton(
                        selected = selectedReason == reason,
                        onClick = null,
                    )
                    Spacer(modifier = Modifier.width(10.dp))
                    Text(
                        text = stringResource(reason.labelRes),
                        style = MaterialTheme.typography.bodyMedium,
                    )
                }
            }

            Spacer(modifier = Modifier.height(8.dp))

            OutlinedTextField(
                value = note,
                onValueChange = { if (it.length <= 300) note = it },
                label = { Text(stringResource(R.string.tryon_report_note_label)) },
                modifier = Modifier.fillMaxWidth(),
                maxLines = 3,
            )

            Spacer(modifier = Modifier.height(16.dp))

            Button(
                onClick = { onSubmit(selectedReason, note.ifBlank { null }) },
                enabled = !isSubmitting,
                modifier = Modifier
                    .fillMaxWidth()
                    .minTouchTarget(),
            ) {
                Text(
                    if (isSubmitting) {
                        stringResource(R.string.tryon_btn_submitting_report)
                    } else {
                        stringResource(R.string.tryon_btn_submit_report)
                    },
                )
            }

            Spacer(modifier = Modifier.height(20.dp))
        }
    }
}
