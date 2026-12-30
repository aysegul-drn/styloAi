import React, { useState } from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import {
  CheckIcon,
  LockIcon,
  MoonIcon,
  ShieldIcon,
  StyloLogoIcon,
  SunIcon,
} from '../components/SvgIllustrations';
import { ThemeColors } from '../theme/colors';
import { AuthMode, UserAccount } from '../types/stylo';
import {
  isValidEmail,
  localHashPassword,
  validatePassword,
} from '../utils/validation';

interface AuthScreenProps {
  colors: ThemeColors;
  darkMode: boolean;
  onToggleDarkMode: () => void;
  accounts: UserAccount[];
  onLoginSuccess: (account: UserAccount) => void;
  onRegisterSuccess: (account: UserAccount) => void;
  onResetPassword: (email: string, newPasswordHash: string) => boolean;
  onShowSnackbar: (msg: string) => void;
}

const DEMO_RESET_CODE = '123456';

export function AuthScreen({
  colors,
  darkMode,
  onToggleDarkMode,
  accounts,
  onLoginSuccess,
  onRegisterSuccess,
  onResetPassword,
  onShowSnackbar,
}: AuthScreenProps) {
  const [mode, setMode] = useState<AuthMode>('login');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [ageConfirmed, setAgeConfirmed] = useState(false);
  const [kvkkAccepted, setKvkkAccepted] = useState(false);

  // Forgot password flow state
  const [resetStep, setResetStep] = useState<1 | 2>(1);
  const [resetCode, setResetCode] = useState('');
  const [newPassword, setNewPassword] = useState('');

  const [errorText, setErrorText] = useState<string | null>(null);

  const switchMode = (next: AuthMode) => {
    setMode(next);
    setErrorText(null);
    setResetStep(1);
    setResetCode('');
    setNewPassword('');
    setConfirmPassword('');
  };

  const handleLogin = () => {
    const cleanEmail = email.trim().toLowerCase();
    if (!isValidEmail(cleanEmail)) {
      setErrorText('Lütfen geçerli bir e-posta adresi girin.');
      return;
    }
    const pwdErr = validatePassword(password);
    if (pwdErr) {
      setErrorText(pwdErr);
      return;
    }

    const existing = accounts.find((a) => a.email.toLowerCase() === cleanEmail);
    if (!existing) {
      setErrorText('Bu e-posta ile kayıtlı bir hesap bulunamadı. Önce hesap oluşturabilirsin.');
      return;
    }

    const hash = localHashPassword(password);
    if (existing.passwordHash !== hash) {
      setErrorText('E-posta veya şifre hatalı. Şifreni unuttuysan aşağıdan sıfırlayabilirsin.');
      return;
    }

    setErrorText(null);
    onLoginSuccess(existing);
  };

  const handleRegister = () => {
    const cleanName = fullName.trim();
    const cleanEmail = email.trim().toLowerCase();

    if (cleanName.length < 2) {
      setErrorText('Lütfen ad soyad bilginizi girin.');
      return;
    }
    if (!isValidEmail(cleanEmail)) {
      setErrorText('Lütfen geçerli bir e-posta adresi girin.');
      return;
    }
    const pwdErr = validatePassword(password);
    if (pwdErr) {
      setErrorText(pwdErr);
      return;
    }
    if (password !== confirmPassword) {
      setErrorText('Şifreler birbiriyle eşleşmiyor.');
      return;
    }
    if (!ageConfirmed) {
      setErrorText('Devam etmek için 18 yaş ve üzeri olduğunuzu onaylayın.');
      return;
    }
    if (!kvkkAccepted) {
      setErrorText('Devam etmek için KVKK aydınlatma ve açık rıza metnini onaylayın.');
      return;
    }
    if (accounts.some((a) => a.email.toLowerCase() === cleanEmail)) {
      setErrorText('Bu e-posta adresi zaten kayıtlı. Giriş Yap sekmesini kullanabilirsin.');
      return;
    }

    const newAccount: UserAccount = {
      id: `usr_${Date.now()}`,
      fullName: cleanName,
      email: cleanEmail,
      passwordHash: localHashPassword(password),
      ageConfirmed: true,
      kvkkAccepted: true,
      createdAt: new Date().toISOString(),
    };

    setErrorText(null);
    onRegisterSuccess(newAccount);
  };

  const handleSendResetCode = () => {
    const cleanEmail = email.trim().toLowerCase();
    if (!isValidEmail(cleanEmail)) {
      setErrorText('Lütfen kayıtlı e-posta adresinizi girin.');
      return;
    }
    setErrorText(null);
    setResetStep(2);
    onShowSnackbar('Doğrulama kodu gönderildi (Demo kodu: 123456).');
  };

  const handleConfirmReset = () => {
    const cleanEmail = email.trim().toLowerCase();
    if (resetCode.trim() !== DEMO_RESET_CODE) {
      setErrorText('Doğrulama kodu hatalı. (Demo için 123456 kullanabilirsiniz.)');
      return;
    }
    const pwdErr = validatePassword(newPassword);
    if (pwdErr) {
      setErrorText(pwdErr);
      return;
    }
    const updated = onResetPassword(cleanEmail, localHashPassword(newPassword));
    if (!updated) {
      setErrorText('Bu e-posta adresiyle kayıtlı bir hesap bulunamadı.');
      return;
    }
    setErrorText(null);
    setPassword('');
    setMode('login');
    setResetStep(1);
    onShowSnackbar('Şifren güncellendi! Yeni şifrenle giriş yapabilirsin.');
  };

  return (
    <KeyboardAvoidingView
      style={styles.flex}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
    >
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        {/* Top Theme Toggle */}
        <View style={styles.topRow}>
          <View style={styles.brandInline}>
            <View style={[styles.logoBox, { backgroundColor: colors.primary }]}>
              <StyloLogoIcon size={20} color="#FFFFFF" />
            </View>
            <View>
              <Text style={[styles.brandName, { color: colors.textPrimary }]}>StyloAI</Text>
              <Text style={[styles.brandTag, { color: colors.textMuted }]}>
                Stil & Beden Asistanı
              </Text>
            </View>
          </View>

          <Pressable
            onPress={onToggleDarkMode}
            style={[styles.themeBtn, { backgroundColor: colors.bgSurfaceAlt }]}
            accessibilityRole="button"
            accessibilityLabel="Karanlık Temayı Aç veya Kapat"
          >
            {darkMode ? (
              <SunIcon size={19} color={colors.textPrimary} />
            ) : (
              <MoonIcon size={19} color={colors.textPrimary} />
            )}
          </Pressable>
        </View>

        {/* Hero Banner */}
        <View style={[styles.heroCard, { backgroundColor: colors.primary }]}>
          <Text style={styles.heroTitle}>
            {mode === 'login'
              ? 'Tekrar hoş geldin!'
              : mode === 'register'
              ? 'Kişisel stil profilini oluştur'
              : 'Şifreni güvenle yenile'}
          </Text>
          <Text style={styles.heroSub}>
            {mode === 'login'
              ? 'Giriş yaptıktan sonra ölçülerin ve tam boy fotoğrafınla sana özel beden raporu hazırlayacağız.'
              : mode === 'register'
              ? 'Hesabını oluştur, ardından 2 kısa adımda vücut ölçülerini ve fotoğrafını ekle.'
              : 'E-posta adresine gönderilen 6 haneli doğrulama koduyla yeni şifreni belirle.'}
          </Text>
        </View>

        {/* Auth Card */}
        <View
          style={[
            styles.card,
            {
              backgroundColor: colors.bgSurface,
              borderColor: colors.borderSubtle,
            },
          ]}
        >
          {/* Mode Tabs (Login / Register) */}
          {mode !== 'forgot' && (
            <View style={[styles.tabBar, { backgroundColor: colors.bgSurfaceAlt }]}>
              <Pressable
                onPress={() => switchMode('login')}
                style={[
                  styles.tabBtn,
                  mode === 'login' && { backgroundColor: colors.primary },
                ]}
              >
                <Text
                  style={[
                    styles.tabText,
                    { color: mode === 'login' ? '#FFFFFF' : colors.textSecondary },
                  ]}
                >
                  Giriş Yap
                </Text>
              </Pressable>
              <Pressable
                onPress={() => switchMode('register')}
                style={[
                  styles.tabBtn,
                  mode === 'register' && { backgroundColor: colors.primary },
                ]}
              >
                <Text
                  style={[
                    styles.tabText,
                    { color: mode === 'register' ? '#FFFFFF' : colors.textSecondary },
                  ]}
                >
                  Hesap Oluştur
                </Text>
              </Pressable>
            </View>
          )}

          {/* Error Banner */}
          {errorText && (
            <View style={[styles.errorBox, { backgroundColor: colors.dangerSoft }]}>
              <Text style={[styles.errorText, { color: colors.danger }]}>{errorText}</Text>
            </View>
          )}

          {/* REGISTER: Full Name */}
          {mode === 'register' && (
            <View style={styles.field}>
              <Text style={[styles.label, { color: colors.textSecondary }]}>Ad Soyad</Text>
              <TextInput
                value={fullName}
                onChangeText={setFullName}
                placeholder="Adınız Soyadınız"
                placeholderTextColor={colors.textMuted}
                autoCapitalize="words"
                style={[
                  styles.input,
                  {
                    backgroundColor: colors.bgSurfaceAlt,
                    borderColor: colors.borderSubtle,
                    color: colors.textPrimary,
                  },
                ]}
              />
            </View>
          )}

          {/* Email */}
          <View style={styles.field}>
            <Text style={[styles.label, { color: colors.textSecondary }]}>E-posta Adresi</Text>
            <TextInput
              value={email}
              onChangeText={setEmail}
              placeholder="ornek@eposta.com"
              placeholderTextColor={colors.textMuted}
              autoCapitalize="none"
              autoCorrect={false}
              keyboardType="email-address"
              style={[
                styles.input,
                {
                  backgroundColor: colors.bgSurfaceAlt,
                  borderColor: colors.borderSubtle,
                  color: colors.textPrimary,
                },
              ]}
            />
          </View>

          {/* LOGIN / REGISTER: Password */}
          {mode !== 'forgot' && (
            <View style={styles.field}>
              <View style={styles.labelRow}>
                <Text style={[styles.label, { color: colors.textSecondary }]}>Şifre</Text>
                <Pressable onPress={() => setShowPassword((prev) => !prev)} hitSlop={8}>
                  <Text style={[styles.inlineLink, { color: colors.primary }]}>
                    {showPassword ? 'Gizle' : 'Göster'}
                  </Text>
                </Pressable>
              </View>
              <TextInput
                value={password}
                onChangeText={setPassword}
                placeholder="En az 6 karakter"
                placeholderTextColor={colors.textMuted}
                secureTextEntry={!showPassword}
                autoCapitalize="none"
                style={[
                  styles.input,
                  {
                    backgroundColor: colors.bgSurfaceAlt,
                    borderColor: colors.borderSubtle,
                    color: colors.textPrimary,
                  },
                ]}
              />
            </View>
          )}

          {/* REGISTER: Confirm Password & Checkboxes */}
          {mode === 'register' && (
            <>
              <View style={styles.field}>
                <Text style={[styles.label, { color: colors.textSecondary }]}>
                  Şifre (Tekrar)
                </Text>
                <TextInput
                  value={confirmPassword}
                  onChangeText={setConfirmPassword}
                  placeholder="Şifrenizi tekrar girin"
                  placeholderTextColor={colors.textMuted}
                  secureTextEntry={!showPassword}
                  autoCapitalize="none"
                  style={[
                    styles.input,
                    {
                      backgroundColor: colors.bgSurfaceAlt,
                      borderColor: colors.borderSubtle,
                      color: colors.textPrimary,
                    },
                  ]}
                />
              </View>

              <Pressable
                onPress={() => setAgeConfirmed((prev) => !prev)}
                style={styles.checkboxRow}
              >
                <View
                  style={[
                    styles.checkbox,
                    {
                      borderColor: ageConfirmed ? colors.primary : colors.textMuted,
                      backgroundColor: ageConfirmed ? colors.primary : 'transparent',
                    },
                  ]}
                >
                  {ageConfirmed && <CheckIcon size={12} color="#FFFFFF" />}
                </View>
                <Text style={[styles.checkboxLabel, { color: colors.textSecondary }]}>
                  18 yaş ve üzeri olduğumu onaylıyorum.
                </Text>
              </Pressable>

              <Pressable
                onPress={() => setKvkkAccepted((prev) => !prev)}
                style={styles.checkboxRow}
              >
                <View
                  style={[
                    styles.checkbox,
                    {
                      borderColor: kvkkAccepted ? colors.primary : colors.textMuted,
                      backgroundColor: kvkkAccepted ? colors.primary : 'transparent',
                    },
                  ]}
                >
                  {kvkkAccepted && <CheckIcon size={12} color="#FFFFFF" />}
                </View>
                <Text style={[styles.checkboxLabel, { color: colors.textSecondary }]}>
                  KVKK aydınlatma metnini okudum ve vücut ölçüsü/fotoğraf işleme açık
                  rızasını kabul ediyorum.
                </Text>
              </Pressable>
            </>
          )}

          {/* FORGOT PASSWORD: Step 2 */}
          {mode === 'forgot' && resetStep === 2 && (
            <>
              <View style={[styles.infoBox, { backgroundColor: colors.primarySoft }]}>
                <LockIcon size={15} color={colors.primaryOnSoft} />
                <Text style={[styles.infoText, { color: colors.primaryOnSoft }]}>
                  Demo doğrulama kodu: <Text style={styles.bold}>123456</Text>
                </Text>
              </View>

              <View style={styles.field}>
                <Text style={[styles.label, { color: colors.textSecondary }]}>
                  6 Haneli Doğrulama Kodu
                </Text>
                <TextInput
                  value={resetCode}
                  onChangeText={setResetCode}
                  placeholder="123456"
                  placeholderTextColor={colors.textMuted}
                  keyboardType="numeric"
                  maxLength={6}
                  style={[
                    styles.input,
                    {
                      backgroundColor: colors.bgSurfaceAlt,
                      borderColor: colors.borderSubtle,
                      color: colors.textPrimary,
                    },
                  ]}
                />
              </View>

              <View style={styles.field}>
                <Text style={[styles.label, { color: colors.textSecondary }]}>Yeni Şifre</Text>
                <TextInput
                  value={newPassword}
                  onChangeText={setNewPassword}
                  placeholder="En az 6 karakter"
                  placeholderTextColor={colors.textMuted}
                  secureTextEntry={!showPassword}
                  autoCapitalize="none"
                  style={[
                    styles.input,
                    {
                      backgroundColor: colors.bgSurfaceAlt,
                      borderColor: colors.borderSubtle,
                      color: colors.textPrimary,
                    },
                  ]}
                />
              </View>
            </>
          )}

          {/* Primary Action Button */}
          {mode === 'login' && (
            <Pressable
              onPress={handleLogin}
              style={({ pressed }) => [
                styles.primaryBtn,
                {
                  backgroundColor: colors.primary,
                  transform: [{ scale: pressed ? 0.98 : 1 }],
                },
              ]}
            >
              <Text style={styles.primaryBtnText}>E-posta ile Giriş Yap</Text>
            </Pressable>
          )}

          {mode === 'register' && (
            <Pressable
              onPress={handleRegister}
              style={({ pressed }) => [
                styles.primaryBtn,
                {
                  backgroundColor: colors.primary,
                  transform: [{ scale: pressed ? 0.98 : 1 }],
                },
              ]}
            >
              <Text style={styles.primaryBtnText}>Hesap Oluştur ve Devam Et</Text>
            </Pressable>
          )}

          {mode === 'forgot' && (
            <Pressable
              onPress={resetStep === 1 ? handleSendResetCode : handleConfirmReset}
              style={({ pressed }) => [
                styles.primaryBtn,
                {
                  backgroundColor: colors.primary,
                  transform: [{ scale: pressed ? 0.98 : 1 }],
                },
              ]}
            >
              <Text style={styles.primaryBtnText}>
                {resetStep === 1 ? 'Doğrulama Kodu Gönder' : 'Şifremi Güncelle'}
              </Text>
            </Pressable>
          )}

          {/* Bottom Mode Links */}
          <View style={styles.linksArea}>
            {mode === 'login' && (
              <>
                <Pressable onPress={() => switchMode('forgot')} hitSlop={8}>
                  <Text style={[styles.footerLink, { color: colors.secondary }]}>
                    Şifremi Unuttum
                  </Text>
                </Pressable>
                <Pressable onPress={() => switchMode('register')} hitSlop={8}>
                  <Text style={[styles.footerLink, { color: colors.primary }]}>
                    Hesabın yok mu? Hesap Oluştur
                  </Text>
                </Pressable>
              </>
            )}

            {mode === 'register' && (
              <Pressable onPress={() => switchMode('login')} hitSlop={8}>
                <Text style={[styles.footerLink, { color: colors.primary }]}>
                  Zaten hesabın var mı? Giriş Yap
                </Text>
              </Pressable>
            )}

            {mode === 'forgot' && (
              <Pressable onPress={() => switchMode('login')} hitSlop={8}>
                <Text style={[styles.footerLink, { color: colors.primary }]}>
                  ← Giriş ekranına dön
                </Text>
              </Pressable>
            )}
          </View>
        </View>

        {/* Privacy Footer */}
        <View style={[styles.privacyBadge, { backgroundColor: colors.bgSurfaceAlt }]}>
          <ShieldIcon size={15} color={colors.primary} />
          <Text style={[styles.privacyText, { color: colors.textMuted }]}>
            Fotoğrafların ve vücut ölçülerin cihazında güvenle saklanır; hiçbir zaman
            herkese açık URL üretilmez.
          </Text>
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  scrollContent: {
    paddingHorizontal: 18,
    paddingTop: 14,
    paddingBottom: 32,
    gap: 16,
  },
  topRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  brandInline: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  logoBox: {
    width: 40,
    height: 40,
    borderRadius: 13,
    alignItems: 'center',
    justifyContent: 'center',
  },
  brandName: {
    fontSize: 18,
    fontWeight: '800',
    letterSpacing: -0.3,
  },
  brandTag: {
    fontSize: 11,
    fontWeight: '500',
  },
  themeBtn: {
    width: 44,
    height: 44,
    borderRadius: 22,
    alignItems: 'center',
    justifyContent: 'center',
  },
  heroCard: {
    borderRadius: 24,
    padding: 18,
    gap: 6,
  },
  heroTitle: {
    color: '#FFFFFF',
    fontSize: 20,
    fontWeight: '800',
    lineHeight: 26,
  },
  heroSub: {
    color: 'rgba(255,255,255,0.86)',
    fontSize: 12,
    lineHeight: 18,
  },
  card: {
    borderRadius: 24,
    padding: 18,
    borderWidth: 1,
    gap: 14,
  },
  tabBar: {
    flexDirection: 'row',
    padding: 4,
    borderRadius: 16,
    gap: 6,
  },
  tabBtn: {
    flex: 1,
    minHeight: 44,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  tabText: {
    fontSize: 12,
    fontWeight: '700',
  },
  errorBox: {
    borderRadius: 14,
    padding: 12,
  },
  errorText: {
    fontSize: 12,
    fontWeight: '600',
    lineHeight: 17,
  },
  infoBox: {
    borderRadius: 14,
    padding: 12,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  infoText: {
    fontSize: 12,
    fontWeight: '500',
  },
  bold: {
    fontWeight: '800',
  },
  field: {
    gap: 5,
  },
  labelRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  label: {
    fontSize: 12,
    fontWeight: '600',
  },
  inlineLink: {
    fontSize: 11,
    fontWeight: '700',
  },
  input: {
    minHeight: 48,
    borderRadius: 14,
    borderWidth: 1,
    paddingHorizontal: 14,
    fontSize: 13,
  },
  checkboxRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 10,
    paddingVertical: 2,
  },
  checkbox: {
    width: 22,
    height: 22,
    borderRadius: 7,
    borderWidth: 2,
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 1,
  },
  checkboxLabel: {
    flex: 1,
    fontSize: 12,
    lineHeight: 17,
  },
  primaryBtn: {
    minHeight: 50,
    borderRadius: 16,
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 4,
  },
  primaryBtnText: {
    color: '#FFFFFF',
    fontSize: 14,
    fontWeight: '700',
  },
  linksArea: {
    alignItems: 'center',
    gap: 10,
    paddingTop: 4,
  },
  footerLink: {
    fontSize: 12,
    fontWeight: '700',
  },
  privacyBadge: {
    borderRadius: 16,
    padding: 12,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  privacyText: {
    flex: 1,
    fontSize: 11,
    lineHeight: 16,
  },
});
