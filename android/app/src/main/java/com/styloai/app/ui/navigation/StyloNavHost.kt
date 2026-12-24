package com.styloai.app.ui.navigation

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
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
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.styloai.app.R
import com.styloai.app.core.network.ConnectivityObserver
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
import com.styloai.app.feature.wardrobe.ui.CompareScreen
import com.styloai.app.feature.wardrobe.ui.CompareViewModel
import com.styloai.app.feature.wardrobe.ui.WardrobeScreen
import com.styloai.app.feature.wardrobe.ui.WardrobeViewModel
import com.styloai.app.ui.components.StyloOfflineBanner
import com.styloai.app.ui.components.minTouchTarget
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
    fun connectivityObserver(): ConnectivityObserver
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
    const val WARDROBE = "wardrobe"
    const val COMPARE = "wardrobe_compare?leftId={leftId}&rightId={rightId}"
    const val SETTINGS = "settings"

    fun fitReportRoute(productId: String): String = "fit_report/$productId"
    fun virtualTryOnRoute(productId: String, jobId: String? = null): String =
        if (jobId.isNullOrBlank()) {
            "virtual_try_on/$productId"
        } else {
            "virtual_try_on/$productId?jobId=$jobId"
        }

    fun compareRoute(leftId: String? = null, rightId: String? = null): String =
        if (leftId.isNullOrBlank() || rightId.isNullOrBlank()) {
            "wardrobe_compare"
        } else {
            "wardrobe_compare?leftId=$leftId&rightId=$rightId"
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
    val context = LocalContext.current
    val entryPoint = remember(context) {
        EntryPointAccessors.fromApplication(
            context.applicationContext,
            StyloNavEntryPoint::class.java,
        )
    }
    val isOnline by entryPoint.connectivityObserver().isOnline
        .collectAsStateWithLifecycle(initialValue = true)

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

    Column(modifier = Modifier.fillMaxSize()) {
        StyloOfflineBanner(isOffline = !isOnline)

        NavHost(
            navController = navController,
            startDestination = startDestination,
            modifier = Modifier.weight(1f),
        ) {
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
                    onOpenWardrobe = { navController.navigate(StyloRoutes.WARDROBE) },
                    onOpenCompare = { navController.navigate(StyloRoutes.compareRoute()) },
                    onOpenSettings = { navController.navigate(StyloRoutes.SETTINGS) },
                )
            }

            composable(StyloRoutes.PRODUCT_PARSE) {
                val productViewModel: ProductParseViewModel = hiltViewModel()
                val state by productViewModel.uiState.collectAsStateWithLifecycle()
                val localContext = LocalContext.current

                LaunchedEffect(pendingSharedInput) {
                    when (val input = pendingSharedInput) {
                        is SharedProductInput.Link -> {
                            productViewModel.parseLink(input.url)
                            onConsumeSharedInput()
                        }
                        is SharedProductInput.Screenshot -> {
                            val mimeType = localContext.contentResolver.getType(input.uri) ?: "image/jpeg"
                            val bytes = localContext.contentResolver.openInputStream(input.uri)?.use {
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
                val wardrobeViewModel: WardrobeViewModel = hiltViewModel()
                val state by fitViewModel.uiState.collectAsStateWithLifecycle()
                val outfitState by outfitViewModel.uiState.collectAsStateWithLifecycle()
                val localContext = LocalContext.current
                val occasionDisplay = stringResource(outfitState.selectedOccasion.labelRes)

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
                    onAddToWardrobe = { report ->
                        wardrobeViewModel.upsertProductToWardrobe(
                            productId = report.productId,
                            productHash = report.productHash,
                            fitReportId = report.reportId,
                        )
                    },
                    onSaveOutfit = { report, occasion, cards ->
                        wardrobeViewModel.saveOutfitWithProduct(
                            productId = report.productId,
                            productHash = report.productHash,
                            fitReportId = report.reportId,
                            occasion = occasion,
                            title = localContext.getString(
                                R.string.outfit_default_saved_title,
                                occasionDisplay,
                            ),
                            suggestions = cards,
                        )
                    },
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
                val wardrobeViewModel: WardrobeViewModel = hiltViewModel()
                val state by tryOnViewModel.uiState.collectAsStateWithLifecycle()
                val okHttpClient = remember(entryPoint) { entryPoint.okHttpClient() }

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
                    onAddToWardrobe = {
                        wardrobeViewModel.upsertProductToWardrobe(
                            productId = productId,
                            latestTryOnJobId = state.jobId,
                        )
                        tryOnViewModel.onAddToWardrobeClicked()
                    },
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

            composable(StyloRoutes.WARDROBE) {
                val wardrobeViewModel: WardrobeViewModel = hiltViewModel()
                val state by wardrobeViewModel.uiState.collectAsStateWithLifecycle()
                WardrobeScreen(
                    state = state,
                    onSync = wardrobeViewModel::syncFromServer,
                    onSelectTab = wardrobeViewModel::selectTab,
                    onSelectFilter = wardrobeViewModel::selectFilter,
                    onToggleFavorite = wardrobeViewModel::toggleFavorite,
                    onToggleCompare = wardrobeViewModel::toggleCompareSelection,
                    onClearCompare = wardrobeViewModel::clearCompareSelection,
                    onOpenCompare = { leftId, rightId ->
                        navController.navigate(StyloRoutes.compareRoute(leftId, rightId))
                    },
                    onOpenNoteEditor = wardrobeViewModel::openNoteEditor,
                    onUpdateNoteDraft = wardrobeViewModel::updateNoteDraft,
                    onUpdateSeasonDraft = wardrobeViewModel::updateSeasonDraft,
                    onSaveNote = wardrobeViewModel::savePersonalNote,
                    onDismissNoteEditor = wardrobeViewModel::dismissNoteEditor,
                    onOpenItemDetail = wardrobeViewModel::openItemDetail,
                    onDismissItemDetail = wardrobeViewModel::dismissItemDetail,
                    onStageDeleteItem = wardrobeViewModel::stageDeleteItem,
                    onUndoDeleteItem = wardrobeViewModel::undoDeleteItem,
                    onCommitPendingDelete = wardrobeViewModel::commitPendingDelete,
                    onDeleteSavedOutfit = wardrobeViewModel::deleteSavedOutfit,
                    onOpenFitReport = { id ->
                        navController.navigate(StyloRoutes.fitReportRoute(id))
                    },
                    onConsumeMessages = wardrobeViewModel::consumeTransientMessages,
                    onNavigateBack = { navController.popBackStack() },
                )
            }

            composable(
                route = StyloRoutes.COMPARE,
                arguments = listOf(
                    navArgument("leftId") {
                        type = NavType.StringType
                        nullable = true
                        defaultValue = null
                    },
                    navArgument("rightId") {
                        type = NavType.StringType
                        nullable = true
                        defaultValue = null
                    },
                ),
            ) { backStackEntry ->
                val leftId = backStackEntry.arguments?.getString("leftId")
                val rightId = backStackEntry.arguments?.getString("rightId")
                val compareViewModel: CompareViewModel = hiltViewModel()
                val state by compareViewModel.uiState.collectAsStateWithLifecycle()
                CompareScreen(
                    initialLeftId = leftId,
                    initialRightId = rightId,
                    state = state,
                    onInitializePair = compareViewModel::initializePair,
                    onToggleCandidate = compareViewModel::toggleCandidate,
                    onSwapSides = compareViewModel::swapSides,
                    onRetry = compareViewModel::compareSelected,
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
                    onSelectThemeMode = settingsViewModel::selectThemeMode,
                )
            }
        }
    }
}

@Composable
private fun StyloAuthenticatedHome(
    onOpenBodyProfile: () -> Unit,
    onOpenBodyPhoto: () -> Unit,
    onOpenProductParse: () -> Unit,
    onOpenWardrobe: () -> Unit,
    onOpenCompare: () -> Unit,
    onOpenSettings: () -> Unit,
) {
    Scaffold(modifier = Modifier.fillMaxSize()) { innerPadding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding)
                .padding(24.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.Center,
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Text(
                text = stringResource(R.string.app_name),
                style = MaterialTheme.typography.headlineMedium,
                color = MaterialTheme.colorScheme.primary,
            )
            Text(
                text = stringResource(R.string.home_subtitle),
                style = MaterialTheme.typography.bodyLarge,
                textAlign = TextAlign.Center,
                modifier = Modifier.padding(top = 8.dp),
            )
            Spacer(modifier = Modifier.height(24.dp))
            val actions = listOf(
                R.string.home_btn_body_profile to onOpenBodyProfile,
                R.string.home_btn_body_photo to onOpenBodyPhoto,
                R.string.home_btn_product_parse to onOpenProductParse,
                R.string.home_btn_wardrobe to onOpenWardrobe,
                R.string.home_btn_compare to onOpenCompare,
                R.string.home_btn_settings to onOpenSettings,
            )
            actions.forEachIndexed { index, (labelRes, action) ->
                if (index > 0) Spacer(modifier = Modifier.height(12.dp))
                Button(
                    onClick = action,
                    modifier = Modifier
                        .fillMaxWidth()
                        .minTouchTarget(),
                ) {
                    Text(
                        text = stringResource(labelRes),
                        textAlign = TextAlign.Center,
                    )
                }
            }
        }
    }
}
