import React, { useEffect, useState } from 'react';
import { Image, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { LockIcon, ShieldIcon, TrashIcon } from '../components/SvgIllustrations';
import { BackendHealthStatus, checkBackendHealth } from '../services/apiClient';
import { ThemeColors } from '../theme/colors';
import { BodyProfile, FitPreference, UserAccount } from '../types/stylo';
import { parseAndValidateMeasurements } from '../utils/validation';

interface ProfileScreenProps {
  colors: ThemeColors;
  user: UserAccount | null;
  profile: BodyProfile;
  onSaveProfile: (next: BodyProfile) => void;
  kvkkAiConsent: boolean;
  onToggleKvkkConsent: () => void;
  onOpenDeleteAccountModal: () => void;
  onLogout: () => void;
  onRestartOnboarding: () => void;
  userPhotoUri: string | null;
  onPickUserPhoto: () => void;
  onTakeUserPhoto: () => void;
  onClearUserPhoto: () => void;
  apiBaseUrl: string;
  onChangeApiBaseUrl: (url: string) => void;
  hfToken: string;
  onChangeHfToken: (token: string) => void;
  falApiKey: string;
  onChangeFalApiKey: (key: string) => void;
  onShowSnackbar: (msg: string) => void;
}

const FIT_PREFS: FitPreference[] = ['Dar', 'Normal', 'Rahat'];

export function ProfileScreen({
  colors,
  user,
  profile,
  onSaveProfile,
  kvkkAiConsent,
  onToggleKvkkConsent,
  onOpenDeleteAccountModal,
  onLogout,
  onRestartOnboarding,
  userPhotoUri,
  onPickUserPhoto,
  onTakeUserPhoto,
  onClearUserPhoto,
  apiBaseUrl,
  onChangeApiBaseUrl,
  hfToken,
  onChangeHfToken,
  falApiKey,
  onChangeFalApiKey,
  onShowSnackbar,
}: ProfileScreenProps) {
  const [height, setHeight] = useState(String(profile.height));
  const [chest, setChest] = useState(String(profile.chest));
  const [waist, setWaist] = useState(String(profile.waist));
  const [hip, setHip] = useState(String(profile.hip));
  const [shoulder, setShoulder] = useState(String(profile.shoulder));
  const [fitPref, setFitPref] = useState<FitPreference>(profile.fitPref);
  const [measurementError, setMeasurementError] = useState<string | null>(null);
  const [photoLoadFailed, setPhotoLoadFailed] = useState(false);
  const [healthStatus, setHealthStatus] = useState<BackendHealthStatus>({
    online: false,
    message: 'Çevrimdışı Deterministik Mod (Yerel Motor Aktif)',
  });

  useEffect(() => {
    setHeight(String(profile.height));
    setChest(String(profile.chest));
    setWaist(String(profile.waist));
    setHip(String(profile.hip));
    setShoulder(String(profile.shoulder));
    setFitPref(profile.fitPref);
  }, [profile]);

  useEffect(() => {
    setPhotoLoadFailed(false);
  }, [userPhotoUri]);

  const handleSave = () => {
    const result = parseAndValidateMeasurements(
      { height, chest, waist, hip, shoulder },
      fitPref
    );
    if (!result.valid || !result.profile) {
      setMeasurementError(result.error || 'Geçerli ölçüler girin.');
      onShowSnackbar(result.error || 'Ölçü doğrulama hatası.');
      return;
    }
    setMeasurementError(null);
    onSaveProfile(result.profile);
  };

  const handleTestBackend = async () => {
    const status = await checkBackendHealth(apiBaseUrl);
    setHealthStatus(status);
    onShowSnackbar(status.message);
  };

  const fields = [
    { key: 'height', label: 'Boy (cm)', val: height, setter: setHeight },
    { key: 'chest', label: 'Göğüs (cm)', val: chest, setter: setChest },
    { key: 'waist', label: 'Bel (cm)', val: waist, setter: setWaist },
    { key: 'hip', label: 'Basen (cm)', val: hip, setter: setHip },
    { key: 'shoulder', label: 'Omuz (cm)', val: shoulder, setter: setShoulder },
  ];

  return (
    <View style={styles.screenWrap}>
      {/* Account Summary Card */}
      {user && (
        <View
          style={[
            styles.card,
            {
              backgroundColor: colors.bgSurface,
              borderColor: colors.borderSubtle,
            },
          ]}
        >
          <View style={styles.headerRow}>
            <View style={styles.headerTextCol}>
              <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>
                {user.fullName}
              </Text>
              <Text style={[styles.sectionSub, { color: colors.textMuted }]}>
                {user.email}
              </Text>
            </View>
            <Pressable
              onPress={onLogout}
              style={[styles.encryptedBadge, { backgroundColor: colors.secondarySoft }]}
            >
              <Text style={[styles.encryptedText, { color: colors.secondaryOnSoft }]}>
                Çıkış Yap
              </Text>
            </Pressable>
          </View>
          <Pressable
            onPress={onRestartOnboarding}
            style={[
              styles.photoBtn,
              {
                backgroundColor: colors.bgSurfaceAlt,
                borderColor: colors.borderSubtle,
              },
            ]}
          >
            <Text style={[styles.photoBtnText, { color: colors.textPrimary }]}>
              Kurulum Sihirbazını Yeniden Aç (Ölçü → Fotoğraf)
            </Text>
          </Pressable>
        </View>
      )}

      {/* Measurements Form Card */}
      <View
        style={[
          styles.card,
          {
            backgroundColor: colors.bgSurface,
            borderColor: colors.borderSubtle,
          },
        ]}
      >
        <View style={styles.headerRow}>
          <View style={styles.headerTextCol}>
            <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>
              Vücut Ölçü Profilim
            </Text>
            <Text style={[styles.sectionSub, { color: colors.textMuted }]}>
              Deterministik beden eşleştirmesi için kullanılır
            </Text>
          </View>
          <View style={[styles.encryptedBadge, { backgroundColor: colors.primarySoft }]}>
            <Text style={[styles.encryptedText, { color: colors.primaryOnSoft }]}>Şifreli</Text>
          </View>
        </View>

        {measurementError && (
          <View style={{ backgroundColor: colors.dangerSoft, borderRadius: 12, padding: 10 }}>
            <Text style={{ color: colors.danger, fontSize: 12, fontWeight: '600' }}>
              {measurementError}
            </Text>
          </View>
        )}

        <View style={styles.fieldsGrid}>
          {fields.map((f) => (
            <View key={f.key} style={styles.fieldItem}>
              <Text style={[styles.inputLabel, { color: colors.textSecondary }]}>
                {f.label}
              </Text>
              <TextInput
                value={f.val}
                onChangeText={f.setter}
                keyboardType="numeric"
                style={[
                  styles.numberInput,
                  {
                    backgroundColor: colors.bgSurfaceAlt,
                    borderColor: colors.borderSubtle,
                    color: colors.textPrimary,
                  },
                ]}
              />
            </View>
          ))}

          {/* Fit Preference Selector */}
          <View style={styles.fieldItem}>
            <Text style={[styles.inputLabel, { color: colors.textSecondary }]}>
              Kalıp Tercihi
            </Text>
            <View
              style={[
                styles.fitPrefSegment,
                {
                  backgroundColor: colors.bgSurfaceAlt,
                  borderColor: colors.borderSubtle,
                },
              ]}
            >
              {FIT_PREFS.map((opt) => {
                const active = fitPref === opt;
                return (
                  <Pressable
                    key={opt}
                    onPress={() => setFitPref(opt)}
                    style={[
                      styles.fitPrefOption,
                      active && { backgroundColor: colors.primary },
                    ]}
                  >
                    <Text
                      style={[
                        styles.fitPrefText,
                        { color: active ? '#FFFFFF' : colors.textSecondary },
                      ]}
                    >
                      {opt}
                    </Text>
                  </Pressable>
                );
              })}
            </View>
          </View>
        </View>

        <Pressable
          onPress={handleSave}
          style={({ pressed }) => [
            styles.saveBtn,
            {
              backgroundColor: colors.primary,
              transform: [{ scale: pressed ? 0.98 : 1 }],
            },
          ]}
        >
          <Text style={styles.saveBtnText}>Ölçüleri Güncelle</Text>
        </Pressable>
      </View>

      {/* Full-Body Photo Private Storage Card */}
      <View
        style={[
          styles.photoCard,
          {
            backgroundColor: colors.bgSurface,
            borderColor: colors.borderSubtle,
          },
        ]}
      >
        <View style={styles.photoRow}>
          {userPhotoUri && !photoLoadFailed ? (
            <Image
              source={{ uri: userPhotoUri }}
              style={styles.photoThumb}
              onError={() => {
                setPhotoLoadFailed(true);
                onShowSnackbar('Önceki fotoğraf okunamadı, yeniden seçebilirsin.');
              }}
            />
          ) : (
            <View style={[styles.lockBox, { backgroundColor: colors.primarySoft }]}>
              <LockIcon size={26} color={colors.primaryOnSoft} />
            </View>
          )}
          <View style={styles.photoTextCol}>
            <Text style={[styles.cardSmallTitle, { color: colors.textPrimary }]}>
              Tam Boy Fotoğrafım
            </Text>
            <Text style={[styles.photoDesc, { color: colors.textSecondary }]}>
              Özel Depolama (Private Bucket — 15 dk İmzalı Erişim)
            </Text>
            <View style={[styles.noPublicPill, { backgroundColor: colors.bgSurfaceAlt }]}>
              <Text style={[styles.noPublicText, { color: colors.primary }]}>
                Public URL Üretilmez
              </Text>
            </View>
          </View>
        </View>

        <View style={styles.photoBtnRow}>
          <Pressable
            onPress={onPickUserPhoto}
            style={[
              styles.photoBtn,
              {
                backgroundColor: colors.primarySoft,
                borderColor: colors.primarySoft,
              },
            ]}
          >
            <Text style={[styles.photoBtnText, { color: colors.primaryOnSoft }]}>
              {userPhotoUri ? 'Galeriden Değiştir' : 'Galeriden Seç'}
            </Text>
          </Pressable>
          <Pressable
            onPress={onTakeUserPhoto}
            style={[
              styles.photoResetBtn,
              {
                backgroundColor: colors.secondarySoft,
              },
            ]}
          >
            <Text style={[styles.photoBtnText, { color: colors.secondaryOnSoft }]}>
              Kamera
            </Text>
          </Pressable>
          {userPhotoUri && (
            <Pressable
              onPress={onClearUserPhoto}
              style={[
                styles.photoResetBtn,
                {
                  backgroundColor: colors.bgSurfaceAlt,
                },
              ]}
            >
              <Text style={[styles.photoBtnText, { color: colors.textSecondary }]}>
                Stüdyo
              </Text>
            </Pressable>
          )}
        </View>
      </View>

      {/* Optional FastAPI Server Connection Card */}
      <View
        style={[
          styles.card,
          {
            backgroundColor: colors.bgSurface,
            borderColor: colors.borderSubtle,
          },
        ]}
      >
        <View style={styles.headerRow}>
          <View style={styles.headerTextCol}>
            <Text style={[styles.cardSmallTitle, { color: colors.textPrimary }]}>
              Sunucu & Çalışma Modu
            </Text>
            <Text style={[styles.sectionSub, { color: colors.textMuted }]}>
              {healthStatus.message}
            </Text>
          </View>
          <View
            style={[
              styles.encryptedBadge,
              {
                backgroundColor: healthStatus.online
                  ? colors.primarySoft
                  : colors.secondarySoft,
              },
            ]}
          >
            <Text
              style={[
                styles.encryptedText,
                {
                  color: healthStatus.online
                    ? colors.primaryOnSoft
                    : colors.secondaryOnSoft,
                },
              ]}
            >
              {healthStatus.online ? 'Canlı API' : 'Çevrimdışı Hazır'}
            </Text>
          </View>
        </View>

        <View style={styles.apiInputRow}>
          <TextInput
            value={apiBaseUrl}
            onChangeText={onChangeApiBaseUrl}
            placeholder="Opsiyonel FastAPI URL (ör. http://192.168.1.10:8000)"
            placeholderTextColor={colors.textMuted}
            autoCapitalize="none"
            autoCorrect={false}
            style={[
              styles.apiInput,
              {
                backgroundColor: colors.bgSurfaceAlt,
                borderColor: colors.borderSubtle,
                color: colors.textPrimary,
              },
            ]}
          />
          <Pressable
            onPress={handleTestBackend}
            style={[styles.apiTestBtn, { backgroundColor: colors.primarySoft }]}
          >
            <Text style={[styles.apiTestText, { color: colors.primaryOnSoft }]}>Kontrol</Text>
          </Pressable>
        </View>

        <View style={{ gap: 6 }}>
          <Text style={[styles.inputLabel, { color: colors.textSecondary }]}>
            İsteğe Bağlı Öncelikli AI VTON Anahtarları (Cihazda Gizli Tutulur)
          </Text>
          <TextInput
            value={hfToken}
            onChangeText={onChangeHfToken}
            placeholder="Ücretsiz Hugging Face Token (hf_... — GPU kotasını artırır)"
            placeholderTextColor={colors.textMuted}
            autoCapitalize="none"
            autoCorrect={false}
            secureTextEntry
            style={[
              styles.apiInput,
              {
                backgroundColor: colors.bgSurfaceAlt,
                borderColor: colors.borderSubtle,
                color: colors.textPrimary,
              },
            ]}
          />
          <TextInput
            value={falApiKey}
            onChangeText={onChangeFalApiKey}
            placeholder="Opsiyonel fal.ai Anahtarı (FASHN v1.5 ~10 sn profesyonel VTON)"
            placeholderTextColor={colors.textMuted}
            autoCapitalize="none"
            autoCorrect={false}
            secureTextEntry
            style={[
              styles.apiInput,
              {
                backgroundColor: colors.bgSurfaceAlt,
                borderColor: colors.borderSubtle,
                color: colors.textPrimary,
              },
            ]}
          />
        </View>
      </View>

      {/* KVKK & Privacy Center */}
      <View
        style={[
          styles.card,
          {
            backgroundColor: colors.bgSurface,
            borderColor: colors.borderSubtle,
          },
        ]}
      >
        <View style={styles.headerRow}>
          <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>
            KVKK & Gizlilik Merkezi
          </Text>
          <View style={[styles.encryptedBadge, { backgroundColor: colors.primarySoft }]}>
            <Text style={[styles.encryptedText, { color: colors.primaryOnSoft }]}>
              18+ Doğrulandı
            </Text>
          </View>
        </View>

        {/* Zero-PII Guarantee */}
        <View style={[styles.zeroPiiBox, { backgroundColor: colors.bgSurfaceAlt }]}>
          <ShieldIcon size={16} color={colors.primary} />
          <Text style={[styles.zeroPiiText, { color: colors.textSecondary }]}>
            Fotoğraflarım ve vücut ölçülerim asla loglanmaz, yalnızca sanal giydirme ve beden
            eşleştirme amacıyla işlenir.
          </Text>
        </View>

        {/* Cross-border AI Consent Material 3 Switch */}
        <View style={styles.switchRow}>
          <View style={styles.switchTextCol}>
            <Text style={[styles.cardSmallTitle, { color: colors.textPrimary }]}>
              Yurt Dışı AI İşleme Açık Rızası
            </Text>
            <Text style={[styles.sectionSub, { color: colors.textMuted }]}>
              Görsel analiz ve VTON servisleri için
            </Text>
          </View>

          <Pressable
            onPress={onToggleKvkkConsent}
            accessibilityRole="switch"
            accessibilityState={{ checked: kvkkAiConsent }}
            accessibilityLabel="Yurt Dışı AI İşleme Açık Rızası"
            style={[
              styles.m3SwitchTrack,
              {
                backgroundColor: kvkkAiConsent ? colors.primary : colors.bgSurfaceAlt,
                borderColor: kvkkAiConsent ? colors.primary : colors.textMuted,
              },
            ]}
          >
            <View
              style={[
                styles.m3SwitchThumb,
                kvkkAiConsent
                  ? styles.m3SwitchThumbOn
                  : [styles.m3SwitchThumbOff, { backgroundColor: colors.textMuted }],
              ]}
            />
          </Pressable>
        </View>

        {/* Permanent Account Deletion Button */}
        <Pressable
          onPress={onOpenDeleteAccountModal}
          style={({ pressed }) => [
            styles.deleteAccountBtn,
            {
              backgroundColor: colors.dangerSoft,
              transform: [{ scale: pressed ? 0.98 : 1 }],
            },
          ]}
        >
          <TrashIcon size={16} color={colors.danger} />
          <Text style={[styles.deleteAccountText, { color: colors.danger }]}>
            Hesabı ve Tüm Verileri Kalıcı Sil
          </Text>
        </Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  screenWrap: {
    gap: 16,
  },
  card: {
    borderRadius: 24,
    padding: 16,
    borderWidth: 1,
    gap: 14,
  },
  headerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 10,
  },
  headerTextCol: {
    flex: 1,
  },
  sectionTitle: {
    fontSize: 14,
    fontWeight: '700',
  },
  sectionSub: {
    fontSize: 11,
    marginTop: 2,
  },
  encryptedBadge: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
  },
  encryptedText: {
    fontSize: 10,
    fontWeight: '700',
  },
  fieldsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    rowGap: 10,
  },
  fieldItem: {
    width: '48.2%',
    gap: 4,
  },
  inputLabel: {
    fontSize: 11,
    fontWeight: '500',
  },
  numberInput: {
    minHeight: 44,
    borderRadius: 12,
    borderWidth: 1,
    paddingHorizontal: 12,
    fontSize: 12,
    fontWeight: '700',
  },
  fitPrefSegment: {
    minHeight: 44,
    borderRadius: 12,
    borderWidth: 1,
    flexDirection: 'row',
    padding: 3,
    gap: 3,
  },
  fitPrefOption: {
    flex: 1,
    borderRadius: 9,
    alignItems: 'center',
    justifyContent: 'center',
  },
  fitPrefText: {
    fontSize: 10,
    fontWeight: '700',
  },
  saveBtn: {
    minHeight: 48,
    borderRadius: 16,
    alignItems: 'center',
    justifyContent: 'center',
  },
  saveBtnText: {
    color: '#FFFFFF',
    fontSize: 12,
    fontWeight: '700',
  },
  photoCard: {
    borderRadius: 24,
    padding: 16,
    borderWidth: 1,
    gap: 12,
  },
  photoRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 14,
  },
  lockBox: {
    width: 56,
    height: 64,
    borderRadius: 16,
    alignItems: 'center',
    justifyContent: 'center',
  },
  photoThumb: {
    width: 56,
    height: 64,
    borderRadius: 16,
  },
  photoTextCol: {
    flex: 1,
  },
  cardSmallTitle: {
    fontSize: 12,
    fontWeight: '700',
  },
  photoDesc: {
    fontSize: 11,
    marginTop: 2,
    lineHeight: 16,
  },
  noPublicPill: {
    alignSelf: 'flex-start',
    marginTop: 6,
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
  },
  noPublicText: {
    fontSize: 10,
    fontWeight: '700',
  },
  photoBtnRow: {
    flexDirection: 'row',
    gap: 8,
  },
  photoBtn: {
    flex: 1,
    minHeight: 40,
    borderRadius: 12,
    borderWidth: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 10,
  },
  photoResetBtn: {
    minHeight: 40,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 12,
  },
  photoBtnText: {
    fontSize: 11,
    fontWeight: '700',
  },
  apiInputRow: {
    flexDirection: 'row',
    gap: 8,
  },
  apiInput: {
    flex: 1,
    minHeight: 44,
    borderRadius: 12,
    borderWidth: 1,
    paddingHorizontal: 12,
    fontSize: 11,
  },
  apiTestBtn: {
    minHeight: 44,
    paddingHorizontal: 14,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  apiTestText: {
    fontSize: 11,
    fontWeight: '700',
  },
  zeroPiiBox: {
    borderRadius: 16,
    padding: 12,
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 10,
  },
  zeroPiiText: {
    flex: 1,
    fontSize: 12,
    lineHeight: 18,
  },
  switchRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 12,
    paddingVertical: 4,
  },
  switchTextCol: {
    flex: 1,
  },
  m3SwitchTrack: {
    width: 52,
    height: 32,
    borderRadius: 16,
    borderWidth: 2,
    justifyContent: 'center',
  },
  m3SwitchThumb: {
    borderRadius: 99,
  },
  m3SwitchThumbOff: {
    width: 18,
    height: 18,
    marginLeft: 4,
  },
  m3SwitchThumbOn: {
    width: 22,
    height: 22,
    backgroundColor: '#FFFFFF',
    marginLeft: 23,
  },
  deleteAccountBtn: {
    minHeight: 48,
    borderRadius: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  deleteAccountText: {
    fontSize: 12,
    fontWeight: '700',
  },
});
