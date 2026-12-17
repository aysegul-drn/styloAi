package com.styloai.app.feature.profile.ui

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.graphics.BitmapFactory
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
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
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LocalLifecycleOwner
import coil.compose.AsyncImage
import com.styloai.app.feature.profile.data.BodyProfileRepository
import java.io.ByteArrayOutputStream
import java.io.File

@Composable
fun BodyPhotoScreen(
    state: BodyProfileUiState,
    onLoad: () -> Unit,
    onOpenCameraGuide: (Boolean) -> Unit,
    onStagePhoto: (bytes: ByteArray, mimeType: String, fileName: String) -> Unit,
    onCancelPendingPhoto: () -> Unit,
    onConfirmUploadPhoto: () -> Unit,
    onDeletePhoto: () -> Unit,
    onOpenSettingsForConsent: () -> Unit,
    onNavigateBack: () -> Unit,
) {
    val context = LocalContext.current
    var showDeleteConfirm by remember { mutableStateOf(false) }
    var localPickerError by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(Unit) {
        onLoad()
    }

    // Permission-free Android Photo Picker (requires zero storage permissions)
    val photoPickerLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.PickVisualMedia(),
    ) { uri: Uri? ->
        if (uri != null) {
            val readResult = readUriBoundedBytes(context, uri)
            if (readResult != null) {
                localPickerError = null
                onStagePhoto(readResult.first, readResult.second, "gallery_selection.jpg")
            } else {
                localPickerError = "Seçilen fotoğraf okunamadı veya 10 MB sınırını aşıyor."
            }
        }
    }

    val cameraPermissionLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.RequestPermission(),
    ) { granted: Boolean ->
        if (granted) {
            localPickerError = null
            onOpenCameraGuide(true)
        } else {
            localPickerError = "Kamera rehberini kullanmak için kamera izni gereklidir; dilerseniz galeriden seçebilirsiniz."
        }
    }

    if (showDeleteConfirm) {
        AlertDialog(
            onDismissRequest = { showDeleteConfirm = false },
            title = { Text("Fotoğrafı Kalıcı Olarak Sil") },
            text = {
                Text(
                    "Tam boy fotoğrafınız, önbellek kayıtları ve üretilmiş tüm sanal giydirme " +
                        "(VTON) sonuçları özel depolamadan kalıcı olarak silinecektir.",
                )
            },
            confirmButton = {
                Button(
                    onClick = {
                        showDeleteConfirm = false
                        onDeletePhoto()
                    },
                    colors = ButtonDefaults.buttonColors(
                        containerColor = MaterialTheme.colorScheme.error,
                    ),
                ) {
                    Text("Evet, Sil")
                }
            },
            dismissButton = {
                TextButton(onClick = { showDeleteConfirm = false }) {
                    Text("Vazgeç")
                }
            },
        )
    }

    Scaffold(modifier = Modifier.fillMaxSize()) { innerPadding ->
        if (state.isCameraGuideOpen) {
            CameraXPostureGuideCaptureView(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(innerPadding),
                onPhotoCaptured = { bytes ->
                    onStagePhoto(bytes, "image/jpeg", "camerax_capture.jpg")
                },
                onCaptureError = { msg ->
                    localPickerError = msg
                    onOpenCameraGuide(false)
                },
                onCancel = { onOpenCameraGuide(false) },
            )
        } else {
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(innerPadding)
                    .padding(20.dp)
                    .verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(14.dp),
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    TextButton(onClick = onNavigateBack) {
                        Text("Geri")
                    }
                    Text(
                        text = "Tam Boy Fotoğraf",
                        style = MaterialTheme.typography.titleLarge,
                    )
                    Spacer(modifier = Modifier.padding(8.dp))
                }

                // F2-9: Status indicator
                AssistChip(
                    onClick = {},
                    label = { Text("Durum: ${state.photoBadge.labelTr}") },
                )

                if (state.photoBadge == PhotoLifecycleBadge.CONSENT_REQUIRED) {
                    Card(
                        colors = CardDefaults.cardColors(
                            containerColor = MaterialTheme.colorScheme.errorContainer,
                        ),
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Column(modifier = Modifier.padding(14.dp)) {
                            Text(
                                text = "Fotoğraf yükleyebilmek için KVKK Açık Rıza (Fotoğraf İşleme) onayınız gereklidir.",
                                color = MaterialTheme.colorScheme.onErrorContainer,
                            )
                            Spacer(modifier = Modifier.height(8.dp))
                            Button(onClick = onOpenSettingsForConsent) {
                                Text("Ayarlar'dan Rıza Ver")
                            }
                        }
                    }
                }

                // F2-8: Pre-upload preview + explicit purpose disclosure text
                val pending = state.pendingPhoto
                if (pending != null) {
                    PendingPhotoPreviewCard(
                        pending = pending,
                        isUploading = state.isLoading,
                        onConfirmUpload = onConfirmUploadPhoto,
                        onCancel = onCancelPendingPhoto,
                    )
                } else if (state.photoStatus?.hasPhoto == true) {
                    // F2-9: Current photo management (view, replace, delete)
                    Card(modifier = Modifier.fillMaxWidth()) {
                        Column(
                            modifier = Modifier.padding(14.dp),
                            verticalArrangement = Arrangement.spacedBy(10.dp),
                        ) {
                            state.photoStatus.presignedUrl?.let { signedUrl ->
                                AsyncImage(
                                    model = signedUrl,
                                    contentDescription = "Kayıtlı tam boy fotoğraf",
                                    contentScale = ContentScale.Fit,
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .height(300.dp),
                                )
                            }
                            Text(
                                text = "Çözünürlük: ${state.photoStatus.width ?: "-"} x ${state.photoStatus.height ?: "-"} px · EXIF temizlenmiş & şifreli",
                                style = MaterialTheme.typography.bodySmall,
                            )
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.spacedBy(10.dp),
                            ) {
                                OutlinedButton(
                                    onClick = {
                                        photoPickerLauncher.launch(
                                            PickVisualMediaRequest(
                                                ActivityResultContracts.PickVisualMedia.ImageOnly,
                                            ),
                                        )
                                    },
                                    modifier = Modifier.weight(1f),
                                    enabled = !state.isLoading,
                                ) {
                                    Text("Değiştir (Galeri)")
                                }
                                OutlinedButton(
                                    onClick = {
                                        val granted = ContextCompat.checkSelfPermission(
                                            context,
                                            Manifest.permission.CAMERA,
                                        ) == PackageManager.PERMISSION_GRANTED
                                        if (granted) {
                                            onOpenCameraGuide(true)
                                        } else {
                                            cameraPermissionLauncher.launch(Manifest.permission.CAMERA)
                                        }
                                    },
                                    modifier = Modifier.weight(1f),
                                    enabled = !state.isLoading,
                                ) {
                                    Text("Değiştir (Kamera)")
                                }
                            }
                            Button(
                                onClick = { showDeleteConfirm = true },
                                enabled = !state.isLoading,
                                colors = ButtonDefaults.buttonColors(
                                    containerColor = MaterialTheme.colorScheme.error,
                                ),
                                modifier = Modifier.fillMaxWidth(),
                            ) {
                                Text("Fotoğrafı ve Türevlerini Sil")
                            }
                        }
                    }
                } else if (state.photoBadge != PhotoLifecycleBadge.CONSENT_REQUIRED) {
                    // Empty state: choose CameraX with posture guide or permission-free Photo Picker
                    Card(modifier = Modifier.fillMaxWidth()) {
                        Column(
                            modifier = Modifier.padding(16.dp),
                            verticalArrangement = Arrangement.spacedBy(10.dp),
                        ) {
                            Text(
                                text = "Duruş İpuçları",
                                style = MaterialTheme.typography.titleMedium,
                            )
                            Text(
                                text = "• Tek başınıza, aydınlık bir ortamda ve düz arka plan önünde durun.\n" +
                                    "• Başınızdan ayak bileklerinize kadar tam boy kadrajda olun.\n" +
                                    "• Kollarınızı vücudunuzun iki yanında doğal biçimde serbest bırakın.",
                                style = MaterialTheme.typography.bodyMedium,
                            )
                            Button(
                                onClick = {
                                    val granted = ContextCompat.checkSelfPermission(
                                        context,
                                        Manifest.permission.CAMERA,
                                    ) == PackageManager.PERMISSION_GRANTED
                                    if (granted) {
                                        onOpenCameraGuide(true)
                                    } else {
                                        cameraPermissionLauncher.launch(Manifest.permission.CAMERA)
                                    }
                                },
                                modifier = Modifier.fillMaxWidth(),
                            ) {
                                Text("Kamera ve Duruş Rehberi ile Çek")
                            }
                            OutlinedButton(
                                onClick = {
                                    photoPickerLauncher.launch(
                                        PickVisualMediaRequest(
                                            ActivityResultContracts.PickVisualMedia.ImageOnly,
                                        ),
                                    )
                                },
                                modifier = Modifier.fillMaxWidth(),
                            ) {
                                Text("Galeriden Seç (Photo Picker)")
                            }
                        }
                    }
                }

                (localPickerError ?: state.errorMessage)?.let { err ->
                    Text(
                        text = err,
                        color = MaterialTheme.colorScheme.error,
                        style = MaterialTheme.typography.bodyMedium,
                    )
                }

                state.statusMessage?.let { msg ->
                    Text(
                        text = msg,
                        color = MaterialTheme.colorScheme.primary,
                        style = MaterialTheme.typography.bodyMedium,
                    )
                }
            }
        }
    }
}

@Composable
private fun PendingPhotoPreviewCard(
    pending: PendingPhotoSelection,
    isUploading: Boolean,
    onConfirmUpload: () -> Unit,
    onCancel: () -> Unit,
) {
    val previewBitmap = remember(pending) {
        BitmapFactory.decodeByteArray(pending.bytes, 0, pending.bytes.size)?.asImageBitmap()
    }

    Card(
        modifier = Modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.surfaceVariant,
        ),
    ) {
        Column(
            modifier = Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Text(
                text = "Yükleme Öncesi Önizleme",
                style = MaterialTheme.typography.titleMedium,
            )
            if (previewBitmap != null) {
                Image(
                    bitmap = previewBitmap,
                    contentDescription = "Yüklenecek fotoğraf önizlemesi",
                    contentScale = ContentScale.Fit,
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(280.dp),
                )
            }
            Text(
                text = "Bu fotoğraf yalnızca tam boy duruş kontrolü, beden/kalıp analizi ve " +
                    "sanal giydirme (VTON) amacıyla işlenecektir. EXIF/konum bilgileri otomatik " +
                    "temizlenir, özel depolamada şifrelenir ve istediğiniz an silebilirsiniz.",
                style = MaterialTheme.typography.bodySmall,
            )
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                OutlinedButton(
                    onClick = onCancel,
                    enabled = !isUploading,
                    modifier = Modifier.weight(1f),
                ) {
                    Text("Vazgeç")
                }
                Button(
                    onClick = onConfirmUpload,
                    enabled = !isUploading,
                    modifier = Modifier.weight(1f),
                ) {
                    Text(if (isUploading) "Yükleniyor..." else "Onayla ve Yükle")
                }
            }
        }
    }
}

@Composable
private fun CameraXPostureGuideCaptureView(
    modifier: Modifier = Modifier,
    onPhotoCaptured: (ByteArray) -> Unit,
    onCaptureError: (String) -> Unit,
    onCancel: () -> Unit,
) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    val previewView = remember { PreviewView(context) }
    val imageCapture = remember {
        ImageCapture.Builder()
            .setCaptureMode(ImageCapture.CAPTURE_MODE_MINIMIZE_LATENCY)
            .build()
    }

    DisposableEffect(lifecycleOwner) {
        val cameraProviderFuture = ProcessCameraProvider.getInstance(context)
        val executor = ContextCompat.getMainExecutor(context)
        cameraProviderFuture.addListener(
            {
                runCatching {
                    val provider = cameraProviderFuture.get()
                    val preview = Preview.Builder().build().also {
                        it.surfaceProvider = previewView.surfaceProvider
                    }
                    provider.unbindAll()
                    provider.bindToLifecycle(
                        lifecycleOwner,
                        CameraSelector.DEFAULT_BACK_CAMERA,
                        preview,
                        imageCapture,
                    )
                }.onFailure {
                    onCaptureError("Kamera başlatılamadı. Lütfen galeriden fotoğraf seçin.")
                }
            },
            executor,
        )
        onDispose {
            runCatching { cameraProviderFuture.get().unbindAll() }
        }
    }

    Box(modifier = modifier) {
        AndroidView(
            factory = { previewView },
            modifier = Modifier.fillMaxSize(),
        )

        // Full-body posture silhouette overlay guide
        Canvas(modifier = Modifier.fillMaxSize()) {
            val cx = size.width * 0.5f
            val topY = size.height * 0.10f
            val bottomY = size.height * 0.84f
            val spanH = bottomY - topY
            val guideColor = Color.White.copy(alpha = 0.85f)
            val dash = PathEffect.dashPathEffect(floatArrayOf(18f, 12f), 0f)

            // Frame boundary
            drawRoundRect(
                color = guideColor.copy(alpha = 0.45f),
                topLeft = Offset(size.width * 0.16f, topY - 16f),
                size = Size(size.width * 0.68f, spanH + 32f),
                cornerRadius = CornerRadius(28f, 28f),
                style = Stroke(width = 3f, pathEffect = dash),
            )
            // Head guide circle
            val headR = spanH * 0.07f
            drawCircle(
                color = guideColor,
                radius = headR,
                center = Offset(cx, topY + headR),
                style = Stroke(width = 4f),
            )
            // Torso & shoulder guide
            val torsoTop = topY + headR * 2.3f
            val torsoW = spanH * 0.24f
            val torsoH = spanH * 0.36f
            drawRoundRect(
                color = guideColor,
                topLeft = Offset(cx - torsoW / 2f, torsoTop),
                size = Size(torsoW, torsoH),
                cornerRadius = CornerRadius(26f, 26f),
                style = Stroke(width = 4f, pathEffect = dash),
            )
            // Leg guide lines to ankle baseline
            val legTop = torsoTop + torsoH
            drawLine(
                color = guideColor,
                start = Offset(cx - torsoW * 0.24f, legTop),
                end = Offset(cx - torsoW * 0.22f, bottomY),
                strokeWidth = 4f,
                pathEffect = dash,
            )
            drawLine(
                color = guideColor,
                start = Offset(cx + torsoW * 0.24f, legTop),
                end = Offset(cx + torsoW * 0.22f, bottomY),
                strokeWidth = 4f,
                pathEffect = dash,
            )
        }

        Column(
            modifier = Modifier
                .align(Alignment.BottomCenter)
                .fillMaxWidth()
                .padding(20.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Text(
                text = "Başınızı üst halkaya, ayak bileklerinizi alt çizgiye hizalayın",
                color = Color.White,
                style = MaterialTheme.typography.bodyMedium,
            )
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                OutlinedButton(
                    onClick = onCancel,
                    modifier = Modifier.weight(1f),
                ) {
                    Text("Kapat")
                }
                Button(
                    onClick = {
                        val tempFile = File.createTempFile("stylo_capture_", ".jpg", context.cacheDir)
                        val outputOptions = ImageCapture.OutputFileOptions.Builder(tempFile).build()
                        imageCapture.takePicture(
                            outputOptions,
                            ContextCompat.getMainExecutor(context),
                            object : ImageCapture.OnImageSavedCallback {
                                override fun onImageSaved(output: ImageCapture.OutputFileResults) {
                                    val bytes = runCatching { tempFile.readBytes() }.getOrNull()
                                    tempFile.delete()
                                    if (bytes != null && bytes.isNotEmpty()) {
                                        onPhotoCaptured(bytes)
                                    } else {
                                        onCaptureError("Çekilen fotoğraf okunamadı.")
                                    }
                                }

                                override fun onError(exc: ImageCaptureException) {
                                    tempFile.delete()
                                    onCaptureError("Fotoğraf çekilemedi, lütfen tekrar deneyin.")
                                }
                            },
                        )
                    },
                    modifier = Modifier.weight(1f),
                ) {
                    Text("Fotoğraf Çek")
                }
            }
        }
    }
}

private fun readUriBoundedBytes(context: Context, uri: Uri): Pair<ByteArray, String>? {
    val mime = context.contentResolver.getType(uri) ?: "image/jpeg"
    val maxBytes = BodyProfileRepository.MAX_UPLOAD_BYTES
    return runCatching {
        context.contentResolver.openInputStream(uri)?.use { input ->
            val out = ByteArrayOutputStream()
            val buffer = ByteArray(16 * 1024)
            var total = 0
            while (true) {
                val read = input.read(buffer)
                if (read < 0) break
                total += read
                if (total > maxBytes) {
                    return null
                }
                out.write(buffer, 0, read)
            }
            Pair(out.toByteArray(), mime)
        }
    }.getOrNull()
}
