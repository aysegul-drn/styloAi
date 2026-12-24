package com.styloai.app.feature.auth.ui

import androidx.annotation.StringRes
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
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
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
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import com.styloai.app.R
import com.styloai.app.ui.components.StyloErrorCard
import com.styloai.app.ui.components.minTouchTarget

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun LoginScreen(
    state: LoginUiState,
    onEmailChange: (String) -> Unit,
    onPasswordChange: (String) -> Unit,
    onLoginClick: () -> Unit,
    onNavigateToRegister: () -> Unit,
    onNavigateToForgotPassword: () -> Unit,
    onNavigateToOtp: () -> Unit,
    onLoginSuccess: () -> Unit,
) {
    LaunchedEffect(state.loggedInSuccess) {
        if (state.loggedInSuccess) onLoginSuccess()
    }

    Scaffold { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(24.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.Center,
        ) {
            Text(
                text = stringResource(R.string.auth_login_title),
                style = MaterialTheme.typography.headlineMedium,
            )
            Spacer(modifier = Modifier.height(16.dp))

            OutlinedTextField(
                value = state.email,
                onValueChange = onEmailChange,
                label = { Text(stringResource(R.string.auth_label_email)) },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email),
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(12.dp))

            OutlinedTextField(
                value = state.password,
                onValueChange = onPasswordChange,
                label = { Text(stringResource(R.string.auth_label_password)) },
                visualTransformation = PasswordVisualTransformation(),
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )

            state.errorMessage?.let { msg ->
                Spacer(modifier = Modifier.height(10.dp))
                StyloErrorCard(
                    message = msg,
                    requestId = state.errorRequestId,
                )
            }

            Spacer(modifier = Modifier.height(16.dp))
            Button(
                onClick = onLoginClick,
                enabled = !state.isLoading,
                modifier = Modifier
                    .fillMaxWidth()
                    .minTouchTarget(),
            ) {
                if (state.isLoading) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(20.dp),
                        strokeWidth = 2.dp,
                        color = MaterialTheme.colorScheme.onPrimary,
                    )
                } else {
                    Text(stringResource(R.string.auth_btn_login))
                }
            }

            FlowRow(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                TextButton(
                    onClick = onNavigateToForgotPassword,
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(stringResource(R.string.auth_btn_forgot_password))
                }
                TextButton(
                    onClick = onNavigateToOtp,
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(stringResource(R.string.auth_btn_verify_otp))
                }
            }
            OutlinedButton(
                onClick = onNavigateToRegister,
                modifier = Modifier
                    .fillMaxWidth()
                    .minTouchTarget(),
            ) {
                Text(stringResource(R.string.auth_btn_create_account))
            }
        }
    }
}

private data class LegalDocSpec(
    @StringRes val titleRes: Int,
    @StringRes val bodyRes: Int,
)

@Composable
fun RegisterScreen(
    state: RegisterUiState,
    onStateChange: ((RegisterUiState) -> RegisterUiState) -> Unit,
    onRegisterClick: () -> Unit,
    onNavigateBackToLogin: () -> Unit,
    onRegisteredNavigateOtp: () -> Unit,
) {
    var activeLegalDoc by remember { mutableStateOf<LegalDocSpec?>(null) }

    LaunchedEffect(state.registeredSuccess) {
        if (state.registeredSuccess) onRegisteredNavigateOtp()
    }

    activeLegalDoc?.let { spec ->
        AlertDialog(
            onDismissRequest = { activeLegalDoc = null },
            title = { Text(stringResource(spec.titleRes)) },
            text = { Text(stringResource(spec.bodyRes)) },
            confirmButton = {
                TextButton(
                    onClick = { activeLegalDoc = null },
                    modifier = Modifier.minTouchTarget(),
                ) {
                    Text(stringResource(R.string.action_close))
                }
            },
        )
    }

    Scaffold { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(horizontal = 24.dp, vertical = 16.dp)
                .verticalScroll(rememberScrollState()),
        ) {
            Text(
                text = stringResource(R.string.auth_register_title),
                style = MaterialTheme.typography.headlineSmall,
            )
            Spacer(modifier = Modifier.height(12.dp))

            OutlinedTextField(
                value = state.firstName,
                onValueChange = { v -> onStateChange { it.copy(firstName = v) } },
                label = { Text(stringResource(R.string.auth_label_first_name)) },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedTextField(
                value = state.lastName,
                onValueChange = { v -> onStateChange { it.copy(lastName = v) } },
                label = { Text(stringResource(R.string.auth_label_last_name)) },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedTextField(
                value = state.email,
                onValueChange = { v -> onStateChange { it.copy(email = v) } },
                label = { Text(stringResource(R.string.auth_label_email)) },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email),
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedTextField(
                value = state.phone,
                onValueChange = { v -> onStateChange { it.copy(phone = v) } },
                label = { Text(stringResource(R.string.auth_label_phone)) },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone),
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedTextField(
                value = state.birthYear,
                onValueChange = { v -> onStateChange { it.copy(birthYear = v) } },
                label = { Text(stringResource(R.string.auth_label_birth_year_optional)) },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedTextField(
                value = state.password,
                onValueChange = { v -> onStateChange { it.copy(password = v) } },
                label = { Text(stringResource(R.string.auth_label_password_rules)) },
                visualTransformation = PasswordVisualTransformation(),
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(12.dp))

            ConsentCheckboxRow(
                checked = state.isAdultConfirmed,
                label = stringResource(R.string.auth_consent_adult_required),
                onCheckedChange = { v -> onStateChange { it.copy(isAdultConfirmed = v) } },
            )

            ConsentCheckboxRow(
                checked = state.kvkkAydinlatmaAccepted,
                label = stringResource(R.string.auth_consent_kvkk_required),
                onCheckedChange = { v -> onStateChange { it.copy(kvkkAydinlatmaAccepted = v) } },
                onReadMoreClick = {
                    activeLegalDoc = LegalDocSpec(
                        titleRes = R.string.auth_legal_kvkk_title,
                        bodyRes = R.string.auth_legal_kvkk_body,
                    )
                },
            )

            ConsentCheckboxRow(
                checked = state.photoExplicitConsent,
                label = stringResource(R.string.auth_consent_photo_optional),
                onCheckedChange = { v -> onStateChange { it.copy(photoExplicitConsent = v) } },
                onReadMoreClick = {
                    activeLegalDoc = LegalDocSpec(
                        titleRes = R.string.auth_legal_photo_title,
                        bodyRes = R.string.auth_legal_photo_body,
                    )
                },
            )

            ConsentCheckboxRow(
                checked = state.crossBorderAiConsent,
                label = stringResource(R.string.auth_consent_cross_border_optional),
                onCheckedChange = { v -> onStateChange { it.copy(crossBorderAiConsent = v) } },
                onReadMoreClick = {
                    activeLegalDoc = LegalDocSpec(
                        titleRes = R.string.auth_legal_cross_border_title,
                        bodyRes = R.string.auth_legal_cross_border_body,
                    )
                },
            )

            ConsentCheckboxRow(
                checked = state.marketingConsent,
                label = stringResource(R.string.auth_consent_marketing_optional),
                onCheckedChange = { v -> onStateChange { it.copy(marketingConsent = v) } },
            )

            state.errorMessage?.let { msg ->
                Spacer(modifier = Modifier.height(8.dp))
                StyloErrorCard(
                    message = msg,
                    requestId = state.errorRequestId,
                )
            }

            Spacer(modifier = Modifier.height(16.dp))
            Button(
                onClick = onRegisterClick,
                enabled = !state.isLoading,
                modifier = Modifier
                    .fillMaxWidth()
                    .minTouchTarget(),
            ) {
                Text(
                    if (state.isLoading) {
                        stringResource(R.string.action_saving)
                    } else {
                        stringResource(R.string.auth_btn_register)
                    },
                )
            }

            TextButton(
                onClick = onNavigateBackToLogin,
                modifier = Modifier
                    .fillMaxWidth()
                    .minTouchTarget(),
            ) {
                Text(stringResource(R.string.auth_btn_already_have_account))
            }
        }
    }
}

@Composable
private fun ConsentCheckboxRow(
    checked: Boolean,
    label: String,
    onCheckedChange: (Boolean) -> Unit,
    onReadMoreClick: (() -> Unit)? = null,
) {
    Column(modifier = Modifier.fillMaxWidth()) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .minTouchTarget()
                .toggleable(
                    value = checked,
                    role = Role.Checkbox,
                    onValueChange = onCheckedChange,
                )
                .padding(vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Checkbox(checked = checked, onCheckedChange = null)
            Text(
                text = label,
                style = MaterialTheme.typography.bodyMedium,
                modifier = Modifier
                    .weight(1f)
                    .padding(start = 10.dp),
            )
        }
        if (onReadMoreClick != null) {
            TextButton(
                onClick = onReadMoreClick,
                modifier = Modifier
                    .padding(start = 34.dp)
                    .minTouchTarget(),
            ) {
                Text(stringResource(R.string.auth_btn_read_legal_text))
            }
        }
    }
}

@Composable
fun OtpScreen(
    state: OtpUiState,
    onTargetChange: (String) -> Unit,
    onCodeChange: (String) -> Unit,
    onSendOtpClick: () -> Unit,
    onVerifyOtpClick: () -> Unit,
    onSkipOrFinish: () -> Unit,
) {
    LaunchedEffect(state.verifiedSuccess) {
        if (state.verifiedSuccess) onSkipOrFinish()
    }

    Scaffold { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(24.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.Center,
        ) {
            Text(
                text = stringResource(R.string.auth_otp_title),
                style = MaterialTheme.typography.headlineSmall,
            )
            Spacer(modifier = Modifier.height(12.dp))

            OutlinedTextField(
                value = state.target,
                onValueChange = onTargetChange,
                label = { Text(stringResource(R.string.auth_label_phone_or_email)) },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedButton(
                onClick = onSendOtpClick,
                enabled = !state.isLoading,
                modifier = Modifier
                    .fillMaxWidth()
                    .minTouchTarget(),
            ) {
                Text(stringResource(R.string.auth_btn_send_6digit_code))
            }

            Spacer(modifier = Modifier.height(12.dp))
            OutlinedTextField(
                value = state.code,
                onValueChange = { if (it.length <= 6) onCodeChange(it) },
                label = { Text(stringResource(R.string.auth_label_6digit_verification_code)) },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )

            state.infoMessage?.let { msg ->
                Spacer(modifier = Modifier.height(8.dp))
                Text(text = msg, color = MaterialTheme.colorScheme.primary)
            }
            state.errorMessage?.let { msg ->
                Spacer(modifier = Modifier.height(8.dp))
                StyloErrorCard(
                    message = msg,
                    requestId = state.errorRequestId,
                )
            }

            Spacer(modifier = Modifier.height(16.dp))
            Button(
                onClick = onVerifyOtpClick,
                enabled = !state.isLoading,
                modifier = Modifier
                    .fillMaxWidth()
                    .minTouchTarget(),
            ) {
                Text(stringResource(R.string.auth_btn_verify_code))
            }
            TextButton(
                onClick = onSkipOrFinish,
                modifier = Modifier
                    .fillMaxWidth()
                    .minTouchTarget(),
            ) {
                Text(stringResource(R.string.action_continue))
            }
        }
    }
}

@Composable
fun ForgotPasswordScreen(
    state: ForgotPasswordUiState,
    onEmailChange: (String) -> Unit,
    onCodeChange: (String) -> Unit,
    onNewPasswordChange: (String) -> Unit,
    onRequestCodeClick: () -> Unit,
    onConfirmResetClick: () -> Unit,
    onBackToLogin: () -> Unit,
) {
    LaunchedEffect(state.resetCompleted) {
        if (state.resetCompleted) onBackToLogin()
    }

    Scaffold { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(24.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.Center,
        ) {
            Text(
                text = stringResource(R.string.auth_forgot_title),
                style = MaterialTheme.typography.headlineSmall,
            )
            Spacer(modifier = Modifier.height(12.dp))

            OutlinedTextField(
                value = state.email,
                onValueChange = onEmailChange,
                label = { Text(stringResource(R.string.auth_label_registered_email)) },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email),
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedButton(
                onClick = onRequestCodeClick,
                enabled = !state.isLoading,
                modifier = Modifier
                    .fillMaxWidth()
                    .minTouchTarget(),
            ) {
                Text(stringResource(R.string.auth_btn_send_reset_code))
            }

            if (state.codeSent) {
                Spacer(modifier = Modifier.height(12.dp))
                OutlinedTextField(
                    value = state.code,
                    onValueChange = { if (it.length <= 6) onCodeChange(it) },
                    label = { Text(stringResource(R.string.auth_label_6digit_code)) },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                )
                Spacer(modifier = Modifier.height(8.dp))
                OutlinedTextField(
                    value = state.newPassword,
                    onValueChange = onNewPasswordChange,
                    label = { Text(stringResource(R.string.auth_label_new_password)) },
                    visualTransformation = PasswordVisualTransformation(),
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                )
                Spacer(modifier = Modifier.height(12.dp))
                Button(
                    onClick = onConfirmResetClick,
                    enabled = !state.isLoading,
                    modifier = Modifier
                        .fillMaxWidth()
                        .minTouchTarget(),
                ) {
                    Text(stringResource(R.string.auth_btn_update_password))
                }
            }

            state.infoMessage?.let { msg ->
                Spacer(modifier = Modifier.height(8.dp))
                Text(text = msg, color = MaterialTheme.colorScheme.primary)
            }
            state.errorMessage?.let { msg ->
                Spacer(modifier = Modifier.height(8.dp))
                StyloErrorCard(
                    message = msg,
                    requestId = state.errorRequestId,
                )
            }

            TextButton(
                onClick = onBackToLogin,
                modifier = Modifier
                    .fillMaxWidth()
                    .minTouchTarget(),
            ) {
                Text(stringResource(R.string.auth_btn_back_to_login))
            }
        }
    }
}
