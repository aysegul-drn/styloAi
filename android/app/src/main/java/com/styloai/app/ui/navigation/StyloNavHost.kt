package com.styloai.app.ui.navigation

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.styloai.app.feature.auth.ui.AuthViewModel
import com.styloai.app.feature.auth.ui.ForgotPasswordScreen
import com.styloai.app.feature.auth.ui.LoginScreen
import com.styloai.app.feature.auth.ui.OtpScreen
import com.styloai.app.feature.auth.ui.RegisterScreen
import com.styloai.app.feature.fit.ui.FitReportScreen
import com.styloai.app.feature.fit.ui.FitReportViewModel
import com.styloai.app.feature.outfits.ui.OutfitRecommendViewModel
import com.styloai.app.feature.product.domain.SharedProductInput
import com.styloai.app.feature.product.ui.ProductConfirmScreen
import com.styloai.app.feature.product.ui.ProductParseViewModel
import com.styloai.app.feature.profile.ui.BodyPhotoScreen
import com.styloai.app.feature.profile.ui.BodyProfileViewModel
import com.styloai.app.feature.profile.ui.MeasurementStepperScreen
import com.styloai.app.feature.settings.ui.SettingsScreen
import com.styloai.app.feature.settings.ui.SettingsViewModel
import com.styloai.app.feature.tryon.ui.TryOnScreen
import com.styloai.app.feature.tryon.ui.TryOnViewModel
import dagger.hilt.EntryPoint
import dagger.hilt.InstallIn
import dagger.hilt.android.EntryPointAccessors
import dagger.hilt.components.SingletonComponent
import okhttp3.OkHttpClient

data class TryOnDeepLink(
    val productId: String,
    val jobId: String,
)

@EntryPoint
@InstallIn(SingletonComponent::class)
interface StyloNavEntryPoint {
    fun okHttpClient(): OkHttpClient
}

object StyloRoutes {
    const val LOGIN = "login"
    const val REGISTER = "register"
    const val OTP = "otp"
    const val FORGOT_PASSWORD = "forgot_password"
    const val HOME = "home"
    const val BODY_PROFILE = "body_profile"
    const val BODY_PHOTO = "body_photo"
    const val PRODUCT_PARSE = "product_parse"
    const val FIT_REPORT = "fit_report/{productId}"
    const val VIRTUAL_TRY_ON = "virtual_try_on/{productId}?jobId={jobId}"
    const val SETTINGS = "settings"

    fun fitReportRoute(productId: String): String = "fit_report/$productId"
    fun virtualTryOnRoute(productId: String, jobId: String? = null): String =
        if (jobId.isNullOrBlank()) {
            "virtual_try_on/$productId"
        } else {
            "virtual_try_on/$productId?jobId=$jobId"
        }
}

@Composable
fun StyloNavHost(
    pendingSharedInput: SharedProductInput? = null,
    onConsumeSharedInput: () -> Unit = {},
    pendingTryOnDeepLink: TryOnDeepLink? = null,
    onConsumeTryOnDeepLink: () -> Unit = {},
) {
    val navController = rememberNavController()
    val authViewModel: AuthViewModel = hiltViewModel()
    val isLoggedIn = authViewModel.hasActiveSession()
    val startDestination = when {
        !isLoggedIn -> StyloRoutes.LOGIN
        pendingTryOnDeepLink != null -> StyloRoutes.virtualTryOnRoute(
            productId = pendingTryOnDeepLink.productId.ifBlank { "unknown" },
            jobId = pendingTryOnDeepLink.jobId,
        )
        pendingSharedInput != null -> StyloRoutes.PRODUCT_PARSE
        else -> StyloRoutes.HOME
    }

    LaunchedEffect(pendingSharedInput, isLoggedIn) {
        if (pendingSharedInput != null && authViewModel.hasActiveSession()) {
            navController.navigate(StyloRoutes.PRODUCT_PARSE) {
                launchSingleTop = true
            }
        }
    }

    LaunchedEffect(pendingTryOnDeepLink, isLoggedIn) {
        if (pendingTryOnDeepLink != null && authViewModel.hasActiveSession()) {
            navController.navigate(
                StyloRoutes.virtualTryOnRoute(
                    productId = pendingTryOnDeepLink.productId.ifBlank { "unknown" },
                    jobId = pendingTryOnDeepLink.jobId,
                ),
            ) {
                launchSingleTop = true
            }
            onConsumeTryOnDeepLink()
        }
    }

    NavHost(navController = navController, startDestination = startDestination) {
        composable(StyloRoutes.LOGIN) {
            val state by authViewModel.loginState.collectAsStateWithLifecycle()
            LoginScreen(
                state = state,
                onEmailChange = { v -> authViewModel.updateLoginForm { it.copy(email = v) } },
                onPasswordChange = { v -> authViewModel.updateLoginForm { it.copy(password = v) } },
                onLoginClick = authViewModel::submitLogin,
                onNavigateToRegister = { navController.navigate(StyloRoutes.REGISTER) },
                onNavigateToForgotPassword = { navController.navigate(StyloRoutes.FORGOT_PASSWORD) },
                onNavigateToOtp = { navController.navigate(StyloRoutes.OTP) },
                onLoginSuccess = {
                    val nextRoute = if (pendingSharedInput != null) {
                        StyloRoutes.PRODUCT_PARSE
                    } else {
                        StyloRoutes.HOME
                    }
                    navController.navigate(nextRoute) {
                        popUpTo(StyloRoutes.LOGIN) { inclusive = true }
                    }
                },
            )
        }

        composable(StyloRoutes.REGISTER) {
            val state by authViewModel.registerState.collectAsStateWithLifecycle()
            RegisterScreen(
                state = state,
                onStateChange = authViewModel::updateRegisterForm,
                onRegisterClick = authViewModel::submitRegister,
                onNavigateBackToLogin = { navController.popBackStack() },
                onRegisteredNavigateOtp = {
                    navController.navigate(StyloRoutes.OTP) {
                        popUpTo(StyloRoutes.REGISTER) { inclusive = true }
                    }
                },
            )
        }

        composable(StyloRoutes.OTP) {
            val state by authViewModel.otpState.collectAsStateWithLifecycle()
            OtpScreen(
                state = state,
                onTargetChange = { v -> authViewModel.updateOtpForm { it.copy(target = v) } },
                onCodeChange = { v -> authViewModel.updateOtpForm { it.copy(code = v) } },
                onSendOtpClick = authViewModel::sendOtpCode,
                onVerifyOtpClick = authViewModel::verifyOtpCode,
                onSkipOrFinish = {
                    val destination =
                        if (authViewModel.hasActiveSession()) StyloRoutes.HOME else StyloRoutes.LOGIN
                    navController.navigate(destination) {
                        popUpTo(0) { inclusive = true }
                    }
                },
            )
        }

        composable(StyloRoutes.FORGOT_PASSWORD) {
            val state by authViewModel.forgotState.collectAsStateWithLifecycle()
            ForgotPasswordScreen(
                state = state,
                onEmailChange = { v -> authViewModel.updateForgotForm { it.copy(email = v) } },
                onCodeChange = { v -> authViewModel.updateForgotForm { it.copy(code = v) } },
                onNewPasswordChange = { v ->
                    authViewModel.updateForgotForm { it.copy(newPassword = v) }
                },
                onRequestCodeClick = authViewModel::requestPasswordReset,
                onConfirmResetClick = authViewModel::confirmPasswordReset,
                onBackToLogin = { navController.popBackStack() },
            )
        }

        composable(StyloRoutes.HOME) {
            StyloAuthenticatedHome(
                onOpenBodyProfile = { navController.navigate(StyloRoutes.BODY_PROFILE) },
                onOpenBodyPhoto = { navController.navigate(StyloRoutes.BODY_PHOTO) },
                onOpenProductParse = { navController.navigate(StyloRoutes.PRODUCT_PARSE) },
                onOpenSettings = { navController.navigate(StyloRoutes.SETTINGS) },
            )
        }

        composable(StyloRoutes.PRODUCT_PARSE) {
            val productViewModel: ProductParseViewModel = hiltViewModel()
            val state by productViewModel.uiState.collectAsStateWithLifecycle()
            val context = LocalContext.current

            LaunchedEffect(pendingSharedInput) {
                when (val input = pendingSharedInput) {
                    is SharedProductInput.Link -> {
                        productViewModel.parseLink(input.url)
                        onConsumeSharedInput()
                    }
                    is SharedProductInput.Screenshot -> {
                        val mimeType = context.contentResolver.getType(input.uri) ?: "image/jpeg"
                        val bytes = context.contentResolver.openInputStream(input.uri)?.use {
                            it.readBytes()
                        }
                        if (bytes != null) {
                            productViewModel.parseScreenshot(bytes, "shared_screenshot.jpg", mimeType)
                        }
                        onConsumeSharedInput()
                    }
                    null -> Unit
                }
            }

            ProductConfirmScreen(
                state = state,
                onLinkChange = productViewModel::updateLinkInput,
                onParseLink = { productViewModel.parseLink() },
                onPickScreenshotBytes = productViewModel::parseScreenshot,
                onUpdateForm = productViewModel::updateForm,
                onConfirmSave = productViewModel::confirmAndSave,
                onOpenFitReport = { productId ->
                    navController.navigate(StyloRoutes.fitReportRoute(productId))
                },
                onNavigateBack = {
                    if (!navController.popBackStack()) {
                        navController.navigate(StyloRoutes.HOME) {
                            popUpTo(0) { inclusive = true }
                        }
                    }
                },
            )
        }

        composable(
            route = StyloRoutes.FIT_REPORT,
            arguments = listOf(navArgument("productId") { type = NavType.StringType }),
        ) { backStackEntry ->
            val productId = backStackEntry.arguments?.getString("productId").orEmpty()
            val fitViewModel: FitReportViewModel = hiltViewModel()
            val outfitViewModel: OutfitRecommendViewModel = hiltViewModel()
            val state by fitViewModel.uiState.collectAsStateWithLifecycle()
            val outfitState by outfitViewModel.uiState.collectAsStateWithLifecycle()
            FitReportScreen(
                productId = productId,
                state = state,
                onLoadReport = fitViewModel::loadReportForProduct,
                onSelectSize = fitViewModel::selectSize,
                onFeedbackNoteChange = fitViewModel::updateFeedbackNote,
                onSubmitFeedback = fitViewModel::submitFeedback,
                onNavigateToMissingMeasurements = {
                    fitViewModel.consumeMissingMeasurementsNavigation()
                    navController.navigate(StyloRoutes.BODY_PROFILE)
                },
                onNavigateToVirtualTryOn = { id ->
                    navController.navigate(StyloRoutes.virtualTryOnRoute(id))
                },
                onNavigateBack = { navController.popBackStack() },
                outfitState = outfitState,
                onLoadOutfits = outfitViewModel::loadForProduct,
                onSelectOutfitOccasion = outfitViewModel::selectOccasion,
            )
        }

        composable(
            route = StyloRoutes.VIRTUAL_TRY_ON,
            arguments = listOf(
                navArgument("productId") { type = NavType.StringType },
                navArgument("jobId") {
                    type = NavType.StringType
                    nullable = true
                    defaultValue = null
                },
            ),
        ) { backStackEntry ->
            val rawProductId = backStackEntry.arguments?.getString("productId").orEmpty()
            val productId = if (rawProductId == "unknown") "" else rawProductId
            val existingJobId = backStackEntry.arguments?.getString("jobId")
            val tryOnViewModel: TryOnViewModel = hiltViewModel()
            val state by tryOnViewModel.uiState.collectAsStateWithLifecycle()
            val context = LocalContext.current
            val okHttpClient = remember(context) {
                EntryPointAccessors.fromApplication(
                    context.applicationContext,
                    StyloNavEntryPoint::class.java,
                ).okHttpClient()
            }

            TryOnScreen(
                productId = productId,
                existingJobId = existingJobId,
                state = state,
                httpClient = okHttpClient,
                onInitialize = tryOnViewModel::initialize,
                onRetry = { tryOnViewModel.startTryOn(productId, forceNewIdempotencyKey = true) },
                onCancel = tryOnViewModel::cancelActiveJob,
                onGrantConsents = tryOnViewModel::grantRequiredConsentsAndRetry,
                onDismissConsentDialog = tryOnViewModel::dismissConsentDialog,
                onOpenReportSheet = tryOnViewModel::openReportSheet,
                onDismissReportSheet = tryOnViewModel::dismissReportSheet,
                onSubmitReport = tryOnViewModel::submitReport,
                onAddToWardrobe = tryOnViewModel::onAddToWardrobeClicked,
                onConsumeTransientMessages = tryOnViewModel::consumeTransientMessages,
                onNavigateToFitReport = { id ->
                    if (id.isNotBlank()) {
                        navController.navigate(StyloRoutes.fitReportRoute(id))
                    } else {
                        navController.popBackStack()
                    }
                },
                onNavigateBack = {
                    if (!navController.popBackStack()) {
                        navController.navigate(StyloRoutes.HOME) {
                            popUpTo(0) { inclusive = true }
                        }
                    }
                },
            )
        }

        composable(StyloRoutes.BODY_PROFILE) {
            val profileViewModel: BodyProfileViewModel = hiltViewModel()
            val state by profileViewModel.uiState.collectAsStateWithLifecycle()
            MeasurementStepperScreen(
                state = state,
                onLoad = profileViewModel::loadInitialData,
                onSelectUnit = profileViewModel::selectUnit,
                onFocusGuidePoint = profileViewModel::focusGuidePoint,
                onUpdateForm = profileViewModel::updateForm,
                onNextStep = profileViewModel::nextStep,
                onPreviousStep = profileViewModel::previousStep,
                onSubmit = profileViewModel::submitMeasurements,
                onNavigateToPhoto = { navController.navigate(StyloRoutes.BODY_PHOTO) },
                onNavigateBack = { navController.popBackStack() },
            )
        }

        composable(StyloRoutes.BODY_PHOTO) {
            val profileViewModel: BodyProfileViewModel = hiltViewModel()
            val state by profileViewModel.uiState.collectAsStateWithLifecycle()
            BodyPhotoScreen(
                state = state,
                onLoad = profileViewModel::loadInitialData,
                onOpenCameraGuide = profileViewModel::setCameraGuideOpen,
                onStagePhoto = profileViewModel::stagePhotoForPreview,
                onCancelPendingPhoto = profileViewModel::cancelPendingPhoto,
                onConfirmUploadPhoto = profileViewModel::confirmAndUploadPendingPhoto,
                onDeletePhoto = profileViewModel::deleteCurrentPhoto,
                onOpenSettingsForConsent = { navController.navigate(StyloRoutes.SETTINGS) },
                onNavigateBack = { navController.popBackStack() },
            )
        }

        composable(StyloRoutes.SETTINGS) {
            val settingsViewModel: SettingsViewModel = hiltViewModel()
            val state by settingsViewModel.uiState.collectAsStateWithLifecycle()
            SettingsScreen(
                state = state,
                onLoad = settingsViewModel::loadProfileAndConsents,
                onToggleConsent = settingsViewModel::toggleConsent,
                onDeletePersonalData = settingsViewModel::deletePersonalData,
                onDeleteAccount = settingsViewModel::deleteAccount,
                onLogout = settingsViewModel::logout,
                onNavigateBack = { navController.popBackStack() },
                onSessionEnded = {
                    navController.navigate(StyloRoutes.LOGIN) {
                        popUpTo(0) { inclusive = true }
                    }
                },
            )
        }
    }
}

@Composable
private fun StyloAuthenticatedHome(
    onOpenBodyProfile: () -> Unit,
    onOpenBodyPhoto: () -> Unit,
    onOpenProductParse: () -> Unit,
    onOpenSettings: () -> Unit,
) {
    Scaffold(modifier = Modifier.fillMaxSize()) { innerPadding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding)
                .padding(24.dp),
            verticalArrangement = Arrangement.Center,
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Text(
                text = "StyloAI",
                style = MaterialTheme.typography.headlineMedium,
                color = MaterialTheme.colorScheme.primary,
            )
            Text(
                text = "Kişisel stil ve beden uyumu asistanınız hazır.",
                style = MaterialTheme.typography.bodyLarge,
                modifier = Modifier.padding(top = 8.dp),
            )
            Spacer(modifier = Modifier.height(24.dp))
            Button(onClick = onOpenBodyProfile) {
                Text("Ölçü Profili ve Vücut Analizi")
            }
            Spacer(modifier = Modifier.height(12.dp))
            Button(onClick = onOpenBodyPhoto) {
                Text("Tam Boy Fotoğraf Yönetimi")
            }
            Spacer(modifier = Modifier.height(12.dp))
            Button(onClick = onOpenProductParse) {
                Text("Ürün Çözümle (Link / Ekran Görüntüsü)")
            }
            Spacer(modifier = Modifier.height(12.dp))
            Button(onClick = onOpenSettings) {
                Text("Ayarlar ve KVKK Rıza Yönetimi")
            }
        }
    }
}
