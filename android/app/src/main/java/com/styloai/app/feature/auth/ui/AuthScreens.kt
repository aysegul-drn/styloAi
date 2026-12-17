package com.styloai.app.feature.auth.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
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
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp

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
                .padding(24.dp),
            verticalArrangement = Arrangement.Center,
        ) {
            Text(text = "StyloAI Giriş", style = MaterialTheme.typography.headlineMedium)
            Spacer(modifier = Modifier.height(16.dp))

            OutlinedTextField(
                value = state.email,
                onValueChange = onEmailChange,
                label = { Text("E-posta") },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email),
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(12.dp))

            OutlinedTextField(
                value = state.password,
                onValueChange = onPasswordChange,
                label = { Text("Şifre") },
                visualTransformation = PasswordVisualTransformation(),
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )

            state.errorMessage?.let { msg ->
                Spacer(modifier = Modifier.height(8.dp))
                Text(text = msg, color = MaterialTheme.colorScheme.error)
            }

            Spacer(modifier = Modifier.height(16.dp))
            Button(
                onClick = onLoginClick,
                enabled = !state.isLoading,
                modifier = Modifier.fillMaxWidth(),
            ) {
                if (state.isLoading) {
                    CircularProgressIndicator()
                } else {
                    Text("Giriş Yap")
                }
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                TextButton(onClick = onNavigateToForgotPassword) {
                    Text("Şifremi Unuttum")
                }
                TextButton(onClick = onNavigateToOtp) {
                    Text("OTP Doğrula")
                }
            }
            OutlinedButton(
                onClick = onNavigateToRegister,
                modifier = Modifier.fillMaxWidth(),
            ) {
                Text("Hesap Oluştur")
            }
        }
    }
}

@Composable
fun RegisterScreen(
    state: RegisterUiState,
    onStateChange: ((RegisterUiState) -> RegisterUiState) -> Unit,
    onRegisterClick: () -> Unit,
    onNavigateBackToLogin: () -> Unit,
    onRegisteredNavigateOtp: () -> Unit,
) {
    var activeLegalDocTitle by remember { mutableStateOf<String?>(null) }
    var activeLegalDocBody by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(state.registeredSuccess) {
        if (state.registeredSuccess) onRegisteredNavigateOtp()
    }

    if (activeLegalDocTitle != null && activeLegalDocBody != null) {
        AlertDialog(
            onDismissRequest = {
                activeLegalDocTitle = null
                activeLegalDocBody = null
            },
            title = { Text(activeLegalDocTitle.orEmpty()) },
            text = { Text(activeLegalDocBody.orEmpty()) },
            confirmButton = {
                TextButton(
                    onClick = {
                        activeLegalDocTitle = null
                        activeLegalDocBody = null
                    },
                ) {
                    Text("Kapat")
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
            Text(text = "Kayıt ve KVKK Rızaları", style = MaterialTheme.typography.headlineSmall)
            Spacer(modifier = Modifier.height(12.dp))

            OutlinedTextField(
                value = state.firstName,
                onValueChange = { v -> onStateChange { it.copy(firstName = v) } },
                label = { Text("Ad") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedTextField(
                value = state.lastName,
                onValueChange = { v -> onStateChange { it.copy(lastName = v) } },
                label = { Text("Soyad") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedTextField(
                value = state.email,
                onValueChange = { v -> onStateChange { it.copy(email = v) } },
                label = { Text("E-posta") },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email),
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedTextField(
                value = state.phone,
                onValueChange = { v -> onStateChange { it.copy(phone = v) } },
                label = { Text("Telefon (+905...)") },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone),
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedTextField(
                value = state.birthYear,
                onValueChange = { v -> onStateChange { it.copy(birthYear = v) } },
                label = { Text("Doğum Yılı (İsteğe Bağlı)") },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedTextField(
                value = state.password,
                onValueChange = { v -> onStateChange { it.copy(password = v) } },
                label = { Text("Şifre (en az 8 karakter, büyük/küçük/rakam/sembol)") },
                visualTransformation = PasswordVisualTransformation(),
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(12.dp))

            ConsentCheckboxRow(
                checked = state.isAdultConfirmed,
                label = "18 yaşından büyüğüm (Zorunlu)",
                onCheckedChange = { v -> onStateChange { it.copy(isAdultConfirmed = v) } },
            )

            ConsentCheckboxRow(
                checked = state.kvkkAydinlatmaAccepted,
                label = "KVKK Aydınlatma Metni'ni okudum ve anladım (Zorunlu, v1.0)",
                onCheckedChange = { v -> onStateChange { it.copy(kvkkAydinlatmaAccepted = v) } },
                onReadMoreClick = {
                    activeLegalDocTitle = "KVKK Aydınlatma Metni (v1.0)"
                    activeLegalDocBody =
                        "6698 sayılı KVKK kapsamında kimlik, iletişim ve beden ölçüsü verileriniz " +
                        "yalnızca stil danışmanlığı hizmetinin sunulması amacıyla şifreli olarak işlenir."
                },
            )

            ConsentCheckboxRow(
                checked = state.photoExplicitConsent,
                label = "Tam boy fotoğrafımın sanal kabin için işlenmesine açık rıza veriyorum (İsteğe Bağlı)",
                onCheckedChange = { v -> onStateChange { it.copy(photoExplicitConsent = v) } },
                onReadMoreClick = {
                    activeLegalDocTitle = "Fotoğraf İşleme Açık Rıza Metni (v1.0)"
                    activeLegalDocBody =
                        "Yüklediğiniz fotoğraflar yalnızca private depolamada tutulur ve istediğiniz an " +
                        "Ayarlar > Verilerimi Sil veya Rıza Yönetimi ekranından geri alınabilir."
                },
            )

            ConsentCheckboxRow(
                checked = state.crossBorderAiConsent,
                label = "Yapay zeka analizi için yurt dışı sunucu aktarımına açık rıza veriyorum (İsteğe Bağlı)",
                onCheckedChange = { v -> onStateChange { it.copy(crossBorderAiConsent = v) } },
                onReadMoreClick = {
                    activeLegalDocTitle = "Yurt Dışı AI Aktarım Açık Rızası (v1.0)"
                    activeLegalDocBody =
                        "Sanal giydirme ve görsel analiz modelleri yurt dışı bulut altyapısında çalışabilir. " +
                        "Bu rızayı dilediğiniz zaman Ayarlar ekranından geri çekebilirsiniz."
                },
            )

            ConsentCheckboxRow(
                checked = state.marketingConsent,
                label = "Kampanya ve stil önerisi bildirimleri almak istiyorum (İsteğe Bağlı)",
                onCheckedChange = { v -> onStateChange { it.copy(marketingConsent = v) } },
            )

            state.errorMessage?.let { msg ->
                Spacer(modifier = Modifier.height(8.dp))
                Text(text = msg, color = MaterialTheme.colorScheme.error)
            }

            Spacer(modifier = Modifier.height(16.dp))
            Button(
                onClick = onRegisterClick,
                enabled = !state.isLoading,
                modifier = Modifier.fillMaxWidth(),
            ) {
                Text(if (state.isLoading) "Kaydediliyor..." else "Kayıt Ol")
            }

            TextButton(
                onClick = onNavigateBackToLogin,
                modifier = Modifier.fillMaxWidth(),
            ) {
                Text("Zaten hesabım var, giriş yap")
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
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Checkbox(checked = checked, onCheckedChange = onCheckedChange)
        Column(modifier = Modifier.weight(1f)) {
            Text(text = label, style = MaterialTheme.typography.bodyMedium)
            if (onReadMoreClick != null) {
                TextButton(onClick = onReadMoreClick) {
                    Text("Metni Oku")
                }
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
                .padding(24.dp),
            verticalArrangement = Arrangement.Center,
        ) {
            Text(text = "OTP Doğrulama", style = MaterialTheme.typography.headlineSmall)
            Spacer(modifier = Modifier.height(12.dp))

            OutlinedTextField(
                value = state.target,
                onValueChange = onTargetChange,
                label = { Text("Telefon veya E-posta") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedButton(
                onClick = onSendOtpClick,
                enabled = !state.isLoading,
                modifier = Modifier.fillMaxWidth(),
            ) {
                Text("6 Haneli Kod Gönder")
            }

            Spacer(modifier = Modifier.height(12.dp))
            OutlinedTextField(
                value = state.code,
                onValueChange = { if (it.length <= 6) onCodeChange(it) },
                label = { Text("6 Haneli Doğrulama Kodu") },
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
                Text(text = msg, color = MaterialTheme.colorScheme.error)
            }

            Spacer(modifier = Modifier.height(16.dp))
            Button(
                onClick = onVerifyOtpClick,
                enabled = !state.isLoading,
                modifier = Modifier.fillMaxWidth(),
            ) {
                Text("Kodu Doğrula")
            }
            TextButton(onClick = onSkipOrFinish, modifier = Modifier.fillMaxWidth()) {
                Text("Devam Et")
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
                .padding(24.dp),
            verticalArrangement = Arrangement.Center,
        ) {
            Text(text = "Şifremi Unuttum", style = MaterialTheme.typography.headlineSmall)
            Spacer(modifier = Modifier.height(12.dp))

            OutlinedTextField(
                value = state.email,
                onValueChange = onEmailChange,
                label = { Text("Kayıtlı E-posta") },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email),
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedButton(
                onClick = onRequestCodeClick,
                enabled = !state.isLoading,
                modifier = Modifier.fillMaxWidth(),
            ) {
                Text("Sıfırlama Kodu Gönder")
            }

            if (state.codeSent) {
                Spacer(modifier = Modifier.height(12.dp))
                OutlinedTextField(
                    value = state.code,
                    onValueChange = { if (it.length <= 6) onCodeChange(it) },
                    label = { Text("6 Haneli Kod") },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                )
                Spacer(modifier = Modifier.height(8.dp))
                OutlinedTextField(
                    value = state.newPassword,
                    onValueChange = onNewPasswordChange,
                    label = { Text("Yeni Şifre") },
                    visualTransformation = PasswordVisualTransformation(),
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                )
                Spacer(modifier = Modifier.height(12.dp))
                Button(
                    onClick = onConfirmResetClick,
                    enabled = !state.isLoading,
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text("Şifremi Güncelle")
                }
            }

            state.infoMessage?.let { msg ->
                Spacer(modifier = Modifier.height(8.dp))
                Text(text = msg, color = MaterialTheme.colorScheme.primary)
            }
            state.errorMessage?.let { msg ->
                Spacer(modifier = Modifier.height(8.dp))
                Text(text = msg, color = MaterialTheme.colorScheme.error)
            }

            TextButton(onClick = onBackToLogin, modifier = Modifier.fillMaxWidth()) {
                Text("Giriş ekranına dön")
            }
        }
    }
}
