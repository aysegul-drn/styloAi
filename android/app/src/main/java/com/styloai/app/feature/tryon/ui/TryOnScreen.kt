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
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.styloai.app.feature.tryon.background.TryOnBackgroundWorker
import com.styloai.app.feature.tryon.background.TryOnNotificationHelper
import com.styloai.app.feature.tryon.data.TryOnReportReason
import com.styloai.app.feature.tryon.data.TryOnStates
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import okhttp3.OkHttpClient

private val STYLE_AND_CARE_TIPS_TR = listOf(
    "Doğal pamuklu ve keten kumaşlar ilk yıkamada hafif çekebilir; beden raporundaki çekme uyarısına göz atın.",
    "Katmanlı kombinlerde üst parça ile alt parça arasında doku kontrastı derinlik kazandırır.",
    "Üst bedeniniz ile alt bedeniniz farklıysa, elbise yerine ayrı parça kombinler daha rahat uyum sunar.",
    "Yünlü ve triko parçaları asmak yerine katlayarak saklamak omuz formunu uzun süre korur.",
    "Kumaşın esneme oranı (elastan) hareket özgürlüğünü artırır; dar kalıplarda bu detayı dikkate alın.",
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
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    val scope = rememberCoroutineScope()
    val snackbarHostState = remember { SnackbarHostState() }
    var overflowExpanded by remember { mutableStateOf(false) }
    var isSharingOrSaving by remember { mutableStateOf(false) }

    val notificationPermissionLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.RequestPermission(),
    ) { granted ->
        val jobId = state.jobId
        if (!jobId.isNullOrBlank()) {
            TryOnBackgroundWorker.enqueue(context, jobId, state.productId.ifBlank { productId })
        }
        scope.launch {
            snackbarHostState.showSnackbar(
                if (granted) {
                    "Hazır olduğunda bildirim alacaksınız."
                } else {
                    "Bildirim izni verilmedi; geri döndüğünüzde sonucu kontrol edeceğiz."
                },
            )
        }
    }

    LaunchedEffect(productId, existingJobId) {
        onInitialize(productId, existingJobId)
    }

    // Automatically enqueue background worker if user leaves the app while a job is active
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

    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text(
                            text = "Sihirli Kabin",
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.SemiBold,
                        )
                        Text(
                            text = "Günlük kalan hak: ${state.remainingDailyQuota}/${state.dailyQuotaLimit}",
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }
                },
                navigationIcon = {
                    TextButton(onClick = onNavigateBack) {
                        Text("Geri")
                    }
                },
                actions = {
                    if (state.phase == TryOnPhase.DONE && !state.jobId.isNullOrBlank()) {
                        Box {
                            TextButton(onClick = { overflowExpanded = true }) {
                                Text("⋮", style = MaterialTheme.typography.titleLarge)
                            }
                            DropdownMenu(
                                expanded = overflowExpanded,
                                onDismissRequest = { overflowExpanded = false },
                            ) {
                                DropdownMenuItem(
                                    text = { Text("Sonuç Hatalı / Uygunsuz Bildir") },
                                    onClick = {
                                        overflowExpanded = false
                                        onOpenReportSheet()
                                    },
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
                                snackbarHostState.showSnackbar("Hazır olduğunda bildirim alacaksınız.")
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
                            snackbarHostState.showSnackbar(
                                if (res.isSuccess) {
                                    "Filigranlı görünüm galeriye kaydedildi."
                                } else {
                                    "Kaydedilemedi: ${res.exceptionOrNull()?.localizedMessage ?: "Bilinmeyen hata"}"
                                },
                            )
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
                                    "Paylaşılamadı: ${err.localizedMessage ?: "Bilinmeyen hata"}",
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
                            "Sanal kabin denemesi iptal edildi."
                        } else {
                            "Sanal giydirme tamamlanamadı."
                        },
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
            title = { Text("KVKK Açık Rıza Onayı") },
            text = {
                Text(
                    "Sanal kabin özelliği için tam boy fotoğrafınızın işlenmesini ve " +
                        "yurt dışındaki güvenli yapay zekâ sunucularına geçici olarak aktarılmasını " +
                        "onaylamanız gerekiyor. Onayınızı istediğiniz an Ayarlar'dan geri alabilirsiniz.",
                )
            },
            confirmButton = {
                Button(
                    onClick = onGrantConsents,
                    enabled = !state.isConsentSubmitting,
                ) {
                    Text(if (state.isConsentSubmitting) "Kaydediliyor..." else "Onayla ve Devam Et")
                }
            },
            dismissButton = {
                TextButton(
                    onClick = onDismissConsentDialog,
                    enabled = !state.isConsentSubmitting,
                ) {
                    Text("Vazgeç")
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
            tipIndex = (tipIndex + 1) % STYLE_AND_CARE_TIPS_TR.size
        }
    }

    val totalSteps = (TryOnStates.ACTIVE_STEPS.size - 1).coerceAtLeast(1)
    val progress = ((state.stageStepIndex + 1).toFloat() / totalSteps.toFloat()).coerceIn(0.12f, 0.96f)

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
            text = state.stageLabelTr,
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
                    text = "Stil ve Bakım İpucu",
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.primary,
                    fontWeight = FontWeight.SemiBold,
                )
                Spacer(modifier = Modifier.height(6.dp))
                AnimatedContent(
                    targetState = STYLE_AND_CARE_TIPS_TR[tipIndex],
                    label = "style_tip_rotation",
                ) { tipText ->
                    Text(
                        text = tipText,
                        style = MaterialTheme.typography.bodyMedium,
                    )
                }
            }
        }

        Spacer(modifier = Modifier.height(24.dp))

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            OutlinedButton(
                onClick = onCancel,
                enabled = !state.isCancelling,
                modifier = Modifier.weight(1f),
            ) {
                Text(if (state.isCancelling) "İptal ediliyor..." else "İptal Et")
            }
            Button(
                onClick = onNotifyWhenReady,
                modifier = Modifier.weight(1f),
            ) {
                Text("Hazır Olunca Bildir")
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
            .border(1.dp, Color.White.copy(alpha = 0.22f), RoundedCornerShape(24.dp)),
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
                text = "Görünümünüz hazırlanıyor",
                color = Color.White,
                style = MaterialTheme.typography.bodyMedium,
                fontWeight = FontWeight.Medium,
            )
            Spacer(modifier = Modifier.height(4.dp))
            Text(
                text = "Bu işlem genellikle 10–25 saniye sürer",
                color = Color.White.copy(alpha = 0.7f),
                style = MaterialTheme.typography.labelSmall,
            )
        }
    }
}

@Composable
private fun TryOnResultContent(
    state: TryOnUiState,
    isBusy: Boolean,
    onOpenFitReport: () -> Unit,
    onSaveClick: () -> Unit,
    onShareClick: () -> Unit,
    onAddToWardrobeClick: () -> Unit,
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 16.dp, vertical = 12.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        // F8-6: Recommended size badge linking to Fit Report
        state.fitBadge?.let { badge ->
            Surface(
                modifier = Modifier
                    .fillMaxWidth()
                    .clickable(onClick = onOpenFitReport),
                shape = RoundedCornerShape(14.dp),
                color = MaterialTheme.colorScheme.primaryContainer,
            ) {
                Row(
                    modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween,
                ) {
                    Text(
                        text = "Önerilen Beden: ${badge.recommendedSize} • %${badge.score} Uyum",
                        style = MaterialTheme.typography.labelLarge,
                        color = MaterialTheme.colorScheme.onPrimaryContainer,
                        fontWeight = FontWeight.SemiBold,
                    )
                    Text(
                        text = "Rapor Detayı ›",
                        style = MaterialTheme.typography.labelMedium,
                        color = MaterialTheme.colorScheme.onPrimaryContainer,
                    )
                }
            }
            Spacer(modifier = Modifier.height(10.dp))
        }

        // F8-5: Magic Mirror Before/After slider
        BeforeAfterSlider(
            beforeImageUrl = state.originalPhotoUrl,
            afterImageUrl = state.resultImageUrl,
            modifier = Modifier
                .fillMaxWidth()
                .aspectRatio(2f / 3f),
        )

        Spacer(modifier = Modifier.height(10.dp))

        // F8-6: Honesty / AI disclaimer banner
        Surface(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(12.dp),
            color = MaterialTheme.colorScheme.surfaceVariant,
        ) {
            Text(
                text = state.disclaimerTr,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.padding(horizontal = 12.dp, vertical = 10.dp),
                textAlign = TextAlign.Center,
            )
        }

        Spacer(modifier = Modifier.height(14.dp))

        // F8-7: Save, Share (FileProvider, no URL leaks), and Wardrobe shortcut
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            OutlinedButton(
                onClick = onSaveClick,
                enabled = !isBusy && !state.resultImageUrl.isNullOrBlank(),
                modifier = Modifier.weight(1f),
            ) {
                Text("Kaydet")
            }
            Button(
                onClick = onShareClick,
                enabled = !isBusy && !state.resultImageUrl.isNullOrBlank(),
                modifier = Modifier.weight(1f),
            ) {
                Text(if (isBusy) "Hazırlanıyor..." else "Paylaş")
            }
        }

        Spacer(modifier = Modifier.height(8.dp))

        OutlinedButton(
            onClick = onAddToWardrobeClick,
            modifier = Modifier.fillMaxWidth(),
        ) {
            Text("Gardıroba Ekle")
        }
    }
}

@Composable
private fun TryOnStatusErrorContent(
    isCancelled: Boolean,
    messageTr: String,
    quotaRefunded: Boolean,
    onRetry: () -> Unit,
    onBack: () -> Unit,
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(24.dp),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text(
            text = if (isCancelled) "Deneme İptal Edildi" else "Bir Sorun Oluştu",
            style = MaterialTheme.typography.headlineSmall,
            fontWeight = FontWeight.SemiBold,
        )
        Spacer(modifier = Modifier.height(10.dp))
        Text(
            text = messageTr,
            style = MaterialTheme.typography.bodyMedium,
            textAlign = TextAlign.Center,
        )
        if (quotaRefunded) {
            Spacer(modifier = Modifier.height(8.dp))
            Surface(
                shape = RoundedCornerShape(50),
                color = MaterialTheme.colorScheme.secondaryContainer,
            ) {
                Text(
                    text = "Günlük hakkınız hesabınıza iade edildi",
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.onSecondaryContainer,
                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp),
                )
            }
        }
        Spacer(modifier = Modifier.height(20.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            OutlinedButton(onClick = onBack) {
                Text("Rapora Dön")
            }
            Button(onClick = onRetry) {
                Text("Tekrar Dene")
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
                .padding(horizontal = 20.dp, vertical = 12.dp),
        ) {
            Text(
                text = "Yapay Zekâ Sonucunu Bildir",
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
            )
            Spacer(modifier = Modifier.height(6.dp))
            Text(
                text = "Bildiriminiz kişisel veri içermez; kalite ve güvenlik kontrolü için kullanılır.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Spacer(modifier = Modifier.height(12.dp))

            TryOnReportReason.entries.forEach { reason ->
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clickable { selectedReason = reason }
                        .padding(vertical = 6.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    RadioButton(
                        selected = selectedReason == reason,
                        onClick = { selectedReason = reason },
                    )
                    Spacer(modifier = Modifier.width(8.dp))
                    Text(
                        text = reason.labelTr,
                        style = MaterialTheme.typography.bodyMedium,
                    )
                }
            }

            Spacer(modifier = Modifier.height(8.dp))

            OutlinedTextField(
                value = note,
                onValueChange = { if (it.length <= 300) note = it },
                label = { Text("Ek açıklama (isteğe bağlı)") },
                modifier = Modifier.fillMaxWidth(),
                maxLines = 3,
            )

            Spacer(modifier = Modifier.height(16.dp))

            Button(
                onClick = { onSubmit(selectedReason, note.ifBlank { null }) },
                enabled = !isSubmitting,
                modifier = Modifier.fillMaxWidth(),
            ) {
                Text(if (isSubmitting) "Gönderiliyor..." else "Bildirimi Gönder")
            }

            Spacer(modifier = Modifier.height(20.dp))
        }
    }
}
