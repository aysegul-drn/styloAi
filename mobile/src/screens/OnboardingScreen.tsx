import React, { useState } from 'react';
import {
  Image,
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
  ImageIcon,
  LockIcon,
  ShieldIcon,
  StyloLogoIcon,
} from '../components/SvgIllustrations';
import { ThemeColors } from '../theme/colors';
import { BodyProfile, FitPreference, OnboardingStep } from '../types/stylo';
import { pickImageFromGallery, takePhotoWithCamera } from '../utils/photoPicker';
import { parseAndValidateMeasurements } from '../utils/validation';

interface OnboardingScreenProps {
  colors: ThemeColors;
  userName: string;
  initialProfile: BodyProfile;
  initialPhotoUri: string | null;
  onComplete: (profile: BodyProfile, photoUri: string | null) => void;
  onLogout: () => void;
  onShowSnackbar: (msg: string) => void;
}

const FIT_PREFS: FitPreference[] = ['Dar', 'Normal', 'Rahat'];

export function OnboardingScreen({
  colors,
  userName,
  initialProfile,
  initialPhotoUri,
  onComplete,
  onLogout,
  onShowSnackbar,
}: OnboardingScreenProps) {
  const [step, setStep] = useState<OnboardingStep>(1);

  // Step 1: Measurements
  const [height, setHeight] = useState(String(initialProfile.height));
  const [chest, setChest] = useState(String(initialProfile.chest));
  const [waist, setWaist] = useState(String(initialProfile.waist));
  const [hip, setHip] = useState(String(initialProfile.hip));
  const [shoulder, setShoulder] = useState(String(initialProfile.shoulder));
  const [fitPref, setFitPref] = useState<FitPreference>(initialProfile.fitPref);
  const [validatedProfile, setValidatedProfile] = useState<BodyProfile>(initialProfile);
  const [errorText, setErrorText] = useState<string | null>(null);

  // Step 2: Full-body photo
  const [photoUri, setPhotoUri] = useState<string | null>(initialPhotoUri);
  const [photoError, setPhotoError] = useState<string | null>(null);
  const [imageLoadFailed, setImageLoadFailed] = useState(false);

  const handleNextFromMeasurements = () => {
    const result = parseAndValidateMeasurements(
      { height, chest, waist, hip, shoulder },
      fitPref
    );
    if (!result.valid || !result.profile) {
      setErrorText(result.error || 'Lütfen ölçülerinizi kontrol edin.');
      return;
    }
    setErrorText(null);
    setValidatedProfile(result.profile);
    setStep(2);
    onShowSnackbar('Ölçülerin kaydedildi! Şimdi tam boy fotoğrafını ekleyebilirsin.');
  };

  const handlePickGallery = async () => {
    setPhotoError(null);
    const res = await pickImageFromGallery();
    if (res.cancelled) return;
    if (res.errorMessage || !res.uri) {
      setPhotoError(res.errorMessage || 'Fotoğraf seçilemedi.');
      return;
    }
    setImageLoadFailed(false);
    setPhotoUri(res.uri);
    onShowSnackbar('Tam boy fotoğrafın seçildi.');
  };

  const handleTakeCamera = async () => {
    setPhotoError(null);
    const res = await takePhotoWithCamera();
    if (res.cancelled) return;
    if (res.errorMessage || !res.uri) {
      setPhotoError(res.errorMessage || 'Kamera açılamadı.');
      return;
    }
    setImageLoadFailed(false);
    setPhotoUri(res.uri);
    onShowSnackbar('Fotoğraf başarıyla çekildi.');
  };

  const handleFinish = (useStudioModel: boolean) => {
    const finalUri = useStudioModel || imageLoadFailed ? null : photoUri;
    onComplete(validatedProfile, finalUri);
  };

  const fields = [
    { key: 'height', label: 'Boy (cm)', hint: '120–230', val: height, setter: setHeight },
    { key: 'chest', label: 'Göğüs (cm)', hint: '55–180', val: chest, setter: setChest },
    { key: 'waist', label: 'Bel (cm)', hint: '45–170', val: waist, setter: setWaist },
    { key: 'hip', label: 'Basen (cm)', hint: '60–190', val: hip, setter: setHip },
    { key: 'shoulder', label: 'Omuz (cm)', hint: '28–70', val: shoulder, setter: setShoulder },
  ];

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
        {/* Header */}
        <View style={styles.headerRow}>
          <View style={styles.brandRow}>
            <View style={[styles.logoBox, { backgroundColor: colors.primary }]}>
              <StyloLogoIcon size={18} color="#FFFFFF" />
            </View>
            <View>
              <Text style={[styles.brandTitle, { color: colors.textPrimary }]}>
                Merhaba, {userName.split(' ')[0]}
              </Text>
              <Text style={[styles.brandSub, { color: colors.textMuted }]}>
                Adım {step} / 2 ·{' '}
                {step === 1 ? 'Vücut Ölçülerin' : 'Tam Boy Fotoğrafın'}
              </Text>
            </View>
          </View>
          <Pressable onPress={onLogout} hitSlop={8}>
            <Text style={[styles.logoutLink, { color: colors.textMuted }]}>Çıkış</Text>
          </Pressable>
        </View>

        {/* Step Progress Bar */}
        <View style={styles.progressRow}>
          <View style={[styles.progressTrack, { backgroundColor: colors.bgSurfaceAlt }]}>
            <View
              style={[
                styles.progressFill,
                {
                  width: step === 1 ? '50%' : '100%',
                  backgroundColor: colors.primary,
                },
              ]}
            />
          </View>
          <View style={styles.stepDotsRow}>
            <View style={styles.stepDotItem}>
              <View
                style={[
                  styles.stepBadge,
                  { backgroundColor: colors.primary },
                ]}
              >
                {step === 2 ? (
                  <CheckIcon size={11} color="#FFFFFF" />
                ) : (
                  <Text style={styles.stepBadgeText}>1</Text>
                )}
              </View>
              <Text
                style={[
                  styles.stepLabel,
                  { color: colors.textPrimary, fontWeight: '700' },
                ]}
              >
                Ölçüler
              </Text>
            </View>

            <View style={styles.stepDotItem}>
              <View
                style={[
                  styles.stepBadge,
                  {
                    backgroundColor: step === 2 ? colors.primary : colors.bgSurfaceAlt,
                  },
                ]}
              >
                <Text
                  style={[
                    styles.stepBadgeText,
                    { color: step === 2 ? '#FFFFFF' : colors.textMuted },
                  ]}
                >
                  2
                </Text>
              </View>
              <Text
                style={[
                  styles.stepLabel,
                  {
                    color: step === 2 ? colors.textPrimary : colors.textMuted,
                    fontWeight: step === 2 ? '700' : '500',
                  },
                ]}
              >
                Tam Boy Fotoğraf
              </Text>
            </View>
          </View>
        </View>

        {/* STEP 1: BODY MEASUREMENTS */}
        {step === 1 && (
          <View
            style={[
              styles.card,
              {
                backgroundColor: colors.bgSurface,
                borderColor: colors.borderSubtle,
              },
            ]}
          >
            <View>
              <Text style={[styles.cardTitle, { color: colors.textPrimary }]}>
                1. Vücut Ölçülerini Gir
              </Text>
              <Text style={[styles.cardDesc, { color: colors.textSecondary }]}>
                Deterministik beden eşleştirme motoru tüm raporları bu ölçülere göre
                kişiselleştirir. Daha sonra Profil sekmesinden değiştirebilirsin.
              </Text>
            </View>

            {errorText && (
              <View style={[styles.errorBox, { backgroundColor: colors.dangerSoft }]}>
                <Text style={[styles.errorText, { color: colors.danger }]}>{errorText}</Text>
              </View>
            )}

            <View style={styles.fieldsGrid}>
              {fields.map((f) => (
                <View key={f.key} style={styles.fieldItem}>
                  <Text style={[styles.label, { color: colors.textSecondary }]}>
                    {f.label}
                  </Text>
                  <TextInput
                    value={f.val}
                    onChangeText={f.setter}
                    keyboardType="numeric"
                    placeholder={f.hint}
                    placeholderTextColor={colors.textMuted}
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
              ))}

              <View style={styles.fieldItem}>
                <Text style={[styles.label, { color: colors.textSecondary }]}>
                  Kalıp Tercihi
                </Text>
                <View
                  style={[
                    styles.fitSegment,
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
                          styles.fitOption,
                          active && { backgroundColor: colors.primary },
                        ]}
                      >
                        <Text
                          style={[
                            styles.fitText,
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
              onPress={handleNextFromMeasurements}
              style={({ pressed }) => [
                styles.primaryBtn,
                {
                  backgroundColor: colors.primary,
                  transform: [{ scale: pressed ? 0.98 : 1 }],
                },
              ]}
            >
              <Text style={styles.primaryBtnText}>Devam Et → Fotoğraf Yükle</Text>
            </Pressable>
          </View>
        )}

        {/* STEP 2: FULL-BODY PHOTO UPLOAD */}
        {step === 2 && (
          <View
            style={[
              styles.card,
              {
                backgroundColor: colors.bgSurface,
                borderColor: colors.borderSubtle,
              },
            ]}
          >
            <View>
              <Text style={[styles.cardTitle, { color: colors.textPrimary }]}>
                2. Tam Boy Fotoğrafını Yükle
              </Text>
              <Text style={[styles.cardDesc, { color: colors.textSecondary }]}>
                Sihirli Kabin&apos;de kıyafetleri üzerinde görmek için aydınlık bir tam boy
                fotoğraf seç veya istersen varsayılan stüdyo modeliyle hemen başla.
              </Text>
            </View>

            {photoError && (
              <View style={[styles.errorBox, { backgroundColor: colors.dangerSoft }]}>
                <Text style={[styles.errorText, { color: colors.danger }]}>{photoError}</Text>
              </View>
            )}

            {/* Preview Box */}
            <View
              style={[
                styles.photoPreviewBox,
                {
                  backgroundColor: colors.bgSurfaceAlt,
                  borderColor: photoUri && !imageLoadFailed ? colors.primary : colors.borderSubtle,
                },
              ]}
            >
              {photoUri && !imageLoadFailed ? (
                <Image
                  source={{ uri: photoUri }}
                  style={styles.photoPreview}
                  resizeMode="cover"
                  onError={() => {
                    setImageLoadFailed(true);
                    setPhotoUri(null);
                    setPhotoError(
                      'Seçilen görsel yüklenemedi. Lütfen galeriden başka bir fotoğraf seçin.'
                    );
                  }}
                />
              ) : (
                <View style={styles.photoEmptyInner}>
                  <View
                    style={[styles.emptyIconBox, { backgroundColor: colors.primarySoft }]}
                  >
                    <ImageIcon size={28} color={colors.primaryOnSoft} />
                  </View>
                  <Text style={[styles.emptyTitle, { color: colors.textPrimary }]}>
                    Henüz fotoğraf seçilmedi
                  </Text>
                  <Text style={[styles.emptySub, { color: colors.textMuted }]}>
                    Ölçülerin hazır! Fotoğraf ekleyebilir ya da stüdyo modeliyle devam
                    edebilirsin.
                  </Text>
                </View>
              )}
            </View>

            {/* Upload Buttons */}
            <View style={styles.uploadActionsRow}>
              <Pressable
                onPress={handlePickGallery}
                style={({ pressed }) => [
                  styles.uploadBtn,
                  {
                    backgroundColor: colors.primarySoft,
                    transform: [{ scale: pressed ? 0.97 : 1 }],
                  },
                ]}
              >
                <Text style={[styles.uploadBtnText, { color: colors.primaryOnSoft }]}>
                  Galeriden Seç
                </Text>
              </Pressable>

              <Pressable
                onPress={handleTakeCamera}
                style={({ pressed }) => [
                  styles.uploadBtn,
                  {
                    backgroundColor: colors.secondarySoft,
                    transform: [{ scale: pressed ? 0.97 : 1 }],
                  },
                ]}
              >
                <Text style={[styles.uploadBtnText, { color: colors.secondaryOnSoft }]}>
                  Kamera ile Çek
                </Text>
              </Pressable>
            </View>

            {/* Tips */}
            <View style={[styles.tipsBox, { backgroundColor: colors.bgSurfaceAlt }]}>
              <LockIcon size={15} color={colors.primary} />
              <Text style={[styles.tipsText, { color: colors.textSecondary }]}>
                Fotoğrafın yalnızca cihazında özel alanda tutulur; asla loglanmaz ve public
                URL üretilmez.
              </Text>
            </View>

            {/* Navigation Buttons */}
            <Pressable
              onPress={() => handleFinish(false)}
              style={({ pressed }) => [
                styles.primaryBtn,
                {
                  backgroundColor: colors.primary,
                  transform: [{ scale: pressed ? 0.98 : 1 }],
                },
              ]}
            >
              <Text style={styles.primaryBtnText}>
                {photoUri && !imageLoadFailed
                  ? 'Fotoğrafımla Uygulamaya Başla'
                  : 'Stüdyo Modeliyle Uygulamaya Başla'}
              </Text>
            </Pressable>

            <View style={styles.stepFooterRow}>
              <Pressable onPress={() => setStep(1)} hitSlop={8}>
                <Text style={[styles.footerLink, { color: colors.textSecondary }]}>
                  ← Ölçülere Dön
                </Text>
              </Pressable>
              {photoUri && !imageLoadFailed && (
                <Pressable onPress={() => handleFinish(true)} hitSlop={8}>
                  <Text style={[styles.footerLink, { color: colors.secondary }]}>
                    Stüdyo modeli kullan
                  </Text>
                </Pressable>
              )}
            </View>
          </View>
        )}

        {/* Security Assurance */}
        <View style={styles.assuranceRow}>
          <ShieldIcon size={14} color={colors.primary} />
          <Text style={[styles.assuranceText, { color: colors.textMuted }]}>
            KVKK uyumlu · Sıfır PII loglama · İstediğin zaman tüm verilerini silebilirsin.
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
  headerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  brandRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  logoBox: {
    width: 38,
    height: 38,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  brandTitle: {
    fontSize: 16,
    fontWeight: '800',
  },
  brandSub: {
    fontSize: 11,
    fontWeight: '600',
  },
  logoutLink: {
    fontSize: 12,
    fontWeight: '700',
  },
  progressRow: {
    gap: 10,
  },
  progressTrack: {
    height: 8,
    borderRadius: 999,
    overflow: 'hidden',
  },
  progressFill: {
    height: '100%',
    borderRadius: 999,
  },
  stepDotsRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  stepDotItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  stepBadge: {
    width: 22,
    height: 22,
    borderRadius: 11,
    alignItems: 'center',
    justifyContent: 'center',
  },
  stepBadgeText: {
    color: '#FFFFFF',
    fontSize: 11,
    fontWeight: '800',
  },
  stepLabel: {
    fontSize: 12,
  },
  card: {
    borderRadius: 24,
    padding: 18,
    borderWidth: 1,
    gap: 14,
  },
  cardTitle: {
    fontSize: 17,
    fontWeight: '800',
    marginBottom: 4,
  },
  cardDesc: {
    fontSize: 12,
    lineHeight: 18,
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
  fieldsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    rowGap: 12,
  },
  fieldItem: {
    width: '48.2%',
    gap: 5,
  },
  label: {
    fontSize: 12,
    fontWeight: '600',
  },
  input: {
    minHeight: 46,
    borderRadius: 13,
    borderWidth: 1,
    paddingHorizontal: 12,
    fontSize: 13,
    fontWeight: '700',
  },
  fitSegment: {
    minHeight: 46,
    borderRadius: 13,
    borderWidth: 1,
    flexDirection: 'row',
    padding: 3,
    gap: 3,
  },
  fitOption: {
    flex: 1,
    borderRadius: 9,
    alignItems: 'center',
    justifyContent: 'center',
  },
  fitText: {
    fontSize: 10,
    fontWeight: '700',
  },
  primaryBtn: {
    minHeight: 50,
    borderRadius: 16,
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 2,
  },
  primaryBtnText: {
    color: '#FFFFFF',
    fontSize: 13,
    fontWeight: '700',
  },
  photoPreviewBox: {
    height: 220,
    borderRadius: 20,
    borderWidth: 1.5,
    borderStyle: 'dashed',
    overflow: 'hidden',
    alignItems: 'center',
    justifyContent: 'center',
  },
  photoPreview: {
    width: '100%',
    height: '100%',
  },
  photoEmptyInner: {
    alignItems: 'center',
    paddingHorizontal: 24,
    gap: 8,
  },
  emptyIconBox: {
    width: 56,
    height: 56,
    borderRadius: 16,
    alignItems: 'center',
    justifyContent: 'center',
  },
  emptyTitle: {
    fontSize: 13,
    fontWeight: '700',
  },
  emptySub: {
    fontSize: 11,
    textAlign: 'center',
    lineHeight: 16,
  },
  uploadActionsRow: {
    flexDirection: 'row',
    gap: 10,
  },
  uploadBtn: {
    flex: 1,
    minHeight: 46,
    borderRadius: 14,
    alignItems: 'center',
    justifyContent: 'center',
  },
  uploadBtnText: {
    fontSize: 12,
    fontWeight: '700',
  },
  tipsBox: {
    borderRadius: 14,
    padding: 12,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  tipsText: {
    flex: 1,
    fontSize: 11,
    lineHeight: 16,
  },
  stepFooterRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingTop: 2,
  },
  footerLink: {
    fontSize: 12,
    fontWeight: '700',
  },
  assuranceRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
  },
  assuranceText: {
    fontSize: 11,
  },
});
