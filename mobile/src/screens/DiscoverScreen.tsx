import React from 'react';
import {
  Image,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { SAMPLE_LINKS } from '../data/products';
import {
  SelectableCategory,
  detectCategoryFromText,
  getAdjustedScore,
  getRecommendedSizeForProfile,
} from '../engine/fitEngine';
import { ThemeColors } from '../theme/colors';
import { BodyProfile, Product } from '../types/stylo';
import {
  GarmentIllustration,
  ImageIcon,
  LinkIcon,
  PulseIcon,
  ShareUploadIcon,
} from '../components/SvgIllustrations';

const CATEGORY_OPTIONS: { key: SelectableCategory; label: string }[] = [
  { key: 'Alt Giyim', label: 'Alt Giyim / Pantolon' },
  { key: 'Üst Giyim', label: 'Üst Giyim / Ceket' },
  { key: 'Elbise', label: 'Elbise / Tulum' },
  { key: 'Dış Giyim', label: 'Dış Giyim / Kaban' },
];

interface DiscoverScreenProps {
  colors: ThemeColors;
  products: Product[];
  selectedProductId: string;
  profile: BodyProfile;
  urlInput: string;
  onChangeUrlInput: (text: string) => void;
  selectedCategoryOverride: SelectableCategory | null;
  onChangeCategoryOverride: (cat: SelectableCategory | null) => void;
  customProductTitle: string;
  onChangeCustomProductTitle: (title: string) => void;
  analysisError: string | null;
  uploadedScreenshotName: string | null;
  uploadedScreenshotUri?: string;
  onPickScreenshot: (crop?: boolean) => void;
  onClearScreenshot: () => void;
  onPasteClipboard: () => void;
  onFillSampleLink: (productId: string, url: string) => void;
  onStartAnalysis: () => void;
  onSelectProductAndOpenReport: (productId: string) => void;
}

export function DiscoverScreen({
  colors,
  products,
  selectedProductId,
  profile,
  urlInput,
  onChangeUrlInput,
  selectedCategoryOverride,
  onChangeCategoryOverride,
  customProductTitle,
  onChangeCustomProductTitle,
  analysisError,
  uploadedScreenshotName,
  uploadedScreenshotUri,
  onPickScreenshot,
  onClearScreenshot,
  onPasteClipboard,
  onFillSampleLink,
  onStartAnalysis,
  onSelectProductAndOpenReport,
}: DiscoverScreenProps) {
  const autoDetected = urlInput.trim()
    ? detectCategoryFromText(`${customProductTitle} ${urlInput}`)
    : null;
  const effectiveCategory = selectedCategoryOverride || autoDetected;
  const hasInput = urlInput.trim().length > 0 || Boolean(uploadedScreenshotName);
  return (
    <View style={styles.screenWrap}>
      {/* Hero Welcome Banner */}
      <View style={[styles.heroBanner, { backgroundColor: colors.primary }]}>
        <View style={styles.heroTextCol}>
          <View style={styles.heroPill}>
            <Text style={styles.heroPillText}>PAYLAŞIM ÖNCELİKLİ ANALİZ</Text>
          </View>
          <Text style={styles.heroTitle}>Üzerinde nasıl durur, hangi beden tam uyar?</Text>
          <Text style={styles.heroSubtitle}>
            Ürün bağlantısını yapıştır veya ekran görüntüsü paylaş.
          </Text>
        </View>
        <View style={styles.heroIconBox}>
          <ShareUploadIcon size={28} color="#FFFFFF" />
        </View>
      </View>

      {/* Marketplace Product Resolver Card */}
      <View
        style={[
          styles.card,
          {
            backgroundColor: colors.bgSurface,
            borderColor: colors.borderSubtle,
          },
        ]}
      >
        <View style={styles.cardHeaderRow}>
          <Text style={[styles.cardTitle, { color: colors.textPrimary }]}>
            Pazaryeri Ürünü Çözümle
          </Text>
          <View style={[styles.shareIntentBadge, { backgroundColor: colors.secondarySoft }]}>
            <Text style={[styles.shareIntentText, { color: colors.secondaryOnSoft }]}>
              Share Intent
            </Text>
          </View>
        </View>

        {/* URL Input */}
        <View style={styles.fieldBlock}>
          <View style={styles.labelRow}>
            <Text style={[styles.fieldLabel, { color: colors.textSecondary }]}>
              Ürün Bağlantısı (Trendyol, Hepsiburada, Zara)
            </Text>
            <Pressable
              onPress={onPasteClipboard}
              hitSlop={8}
              style={({ pressed }) => [
                styles.pasteBtn,
                { backgroundColor: colors.primarySoft, opacity: pressed ? 0.8 : 1 },
              ]}
            >
              <Text style={[styles.pasteBtnText, { color: colors.primaryOnSoft }]}>Yapıştır</Text>
            </Pressable>
          </View>
          <View
            style={[
              styles.urlInputWrap,
              {
                backgroundColor: colors.bgSurfaceAlt,
                borderColor: colors.borderSubtle,
              },
            ]}
          >
            <LinkIcon size={16} color={colors.textMuted} />
            <TextInput
              value={urlInput}
              onChangeText={onChangeUrlInput}
              placeholder="https://www.trendyol.com/..."
              placeholderTextColor={colors.textMuted}
              autoCapitalize="none"
              autoCorrect={false}
              keyboardType="url"
              style={[styles.urlInput, { color: colors.textPrimary }]}
            />
            {urlInput.length > 0 && (
              <Pressable onPress={() => onChangeUrlInput('')} hitSlop={10}>
                <Text style={[styles.clearText, { color: colors.textMuted }]}>Temizle</Text>
              </Pressable>
            )}
          </View>
        </View>

        {/* Sample Link Chips */}
        <View style={styles.fieldBlock}>
          <Text style={[styles.smallLabel, { color: colors.textMuted }]}>
            Hızlı Örnek Bağlantılar:
          </Text>
          <View style={styles.chipsWrap}>
            {SAMPLE_LINKS.map((sample) => (
              <Pressable
                key={sample.productId}
                onPress={() => onFillSampleLink(sample.productId, sample.url)}
                style={({ pressed }) => [
                  styles.sampleChip,
                  {
                    backgroundColor: colors.bgSurfaceAlt,
                    borderColor: colors.borderSubtle,
                    transform: [{ scale: pressed ? 0.96 : 1 }],
                  },
                ]}
              >
                <Text style={[styles.sampleChipText, { color: colors.textPrimary }]}>
                  {sample.label}
                </Text>
              </Pressable>
            ))}
          </View>
        </View>

        {/* Product Image / Screenshot Upload Zone */}
        <View style={{ gap: 8 }}>
          <Pressable
            onPress={() => onPickScreenshot(false)}
            style={({ pressed }) => [
              styles.uploadZone,
              {
                backgroundColor: colors.bgSurfaceAlt,
                borderColor: uploadedScreenshotName ? colors.primary : colors.borderSubtle,
                transform: [{ scale: pressed ? 0.99 : 1 }],
              },
            ]}
          >
            {uploadedScreenshotUri ? (
              <Image
                source={{ uri: uploadedScreenshotUri }}
                style={{
                  width: 48,
                  height: 58,
                  borderRadius: 10,
                  backgroundColor: '#FFFFFF',
                }}
                resizeMode="contain"
              />
            ) : (
              <View style={[styles.uploadIconBox, { backgroundColor: colors.primarySoft }]}>
                <ImageIcon size={20} color={colors.primaryOnSoft} />
              </View>
            )}
            <View style={styles.uploadTextCol}>
              <Text
                numberOfLines={1}
                style={[styles.uploadTitle, { color: colors.textPrimary }]}
              >
                {uploadedScreenshotName || 'Ürün Fotoğrafı / Ekran Görüntüsü Yükle'}
              </Text>
              <Text style={[styles.uploadSub, { color: colors.textMuted }]}>
                Görsel değiştirilmeden aynen üzerinde gösterilir
              </Text>
            </View>
            {uploadedScreenshotName && (
              <Pressable
                onPress={(e) => {
                  e.stopPropagation();
                  onClearScreenshot();
                }}
                hitSlop={10}
              >
                <Text style={[styles.clearText, { color: colors.danger }]}>Kaldır</Text>
              </Pressable>
            )}
          </Pressable>

          <Pressable
            onPress={() => onPickScreenshot(true)}
            style={({ pressed }) => [
              {
                minHeight: 38,
                borderRadius: 12,
                borderWidth: 1,
                borderColor: colors.borderSubtle,
                backgroundColor: colors.bgSurfaceAlt,
                alignItems: 'center',
                justifyContent: 'center',
                opacity: pressed ? 0.85 : 1,
              },
            ]}
          >
            <Text style={{ fontSize: 11, fontWeight: '700', color: colors.primary }}>
              ✂ Ekran Görüntüsünden Sadece Kıyafeti Kırparak Seç
            </Text>
          </Pressable>
        </View>

        {/* Category Confirmation & Optional Name (shown when user provided URL or screenshot) */}
        {hasInput && (
          <View style={styles.fieldBlock}>
            <View style={styles.labelRow}>
              <Text style={[styles.fieldLabel, { color: colors.textSecondary }]}>
                Ürün Kategorisi
              </Text>
              <Text style={[styles.smallLabel, { color: colors.primary }]}>
                {selectedCategoryOverride
                  ? 'Seçiminiz aktif'
                  : autoDetected
                  ? `Otomatik algılandı: ${autoDetected}`
                  : 'Lütfen kategoriyi seçin'}
              </Text>
            </View>
            <View style={styles.chipsWrap}>
              {CATEGORY_OPTIONS.map((opt) => {
                const isSelected = effectiveCategory === opt.key;
                return (
                  <Pressable
                    key={opt.key}
                    onPress={() => onChangeCategoryOverride(opt.key)}
                    style={[
                      styles.sampleChip,
                      {
                        backgroundColor: isSelected
                          ? colors.primary
                          : colors.bgSurfaceAlt,
                        borderColor: isSelected ? colors.primary : colors.borderSubtle,
                      },
                    ]}
                  >
                    <Text
                      style={[
                        styles.sampleChipText,
                        { color: isSelected ? '#FFFFFF' : colors.textPrimary },
                      ]}
                    >
                      {opt.label}
                    </Text>
                  </Pressable>
                );
              })}
            </View>

            {(!urlInput.trim() || !autoDetected) && (
              <TextInput
                value={customProductTitle}
                onChangeText={onChangeCustomProductTitle}
                placeholder="Ürün adını isteğe bağlı yaz (ör. Siyah Kumaş Pantolon)"
                placeholderTextColor={colors.textMuted}
                style={[
                  styles.urlInputWrap,
                  {
                    marginTop: 6,
                    backgroundColor: colors.bgSurfaceAlt,
                    borderColor: colors.borderSubtle,
                    color: colors.textPrimary,
                    fontSize: 12,
                  },
                ]}
              />
            )}
          </View>
        )}

        {/* Inline Validation Error */}
        {analysisError && (
          <View
            style={{
              backgroundColor: colors.dangerSoft,
              borderRadius: 14,
              padding: 12,
            }}
          >
            <Text style={{ color: colors.danger, fontSize: 12, fontWeight: '600' }}>
              {analysisError}
            </Text>
          </View>
        )}

        {/* Primary CTA: Analiz Et */}
        <Pressable
          onPress={onStartAnalysis}
          style={({ pressed }) => [
            styles.primaryCta,
            {
              backgroundColor: hasInput ? colors.primary : colors.textMuted,
              opacity: hasInput ? 1 : 0.72,
              transform: [{ scale: pressed ? 0.98 : 1 }],
            },
          ]}
          accessibilityRole="button"
          accessibilityLabel="Ürünü Analiz Et"
        >
          <PulseIcon size={17} color="#FFFFFF" />
          <Text style={styles.primaryCtaText}>Analiz Et</Text>
        </Pressable>
      </View>

      {/* Recently Analyzed Products */}
      <View style={styles.recentSection}>
        <View style={styles.recentHeader}>
          <Text style={[styles.cardTitle, { color: colors.textPrimary }]}>
            Son İncelenen Ürünler
          </Text>
          <Text style={[styles.recentHint, { color: colors.textMuted }]}>
            Dokunarak rapora geç
          </Text>
        </View>

        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.recentScrollContent}
        >
          {products.map((p) => {
            const isSelected = p.id === selectedProductId;
            const recSize = getRecommendedSizeForProfile(p, profile);
            const score = getAdjustedScore(p, recSize, profile);
            return (
              <Pressable
                key={p.id}
                onPress={() => onSelectProductAndOpenReport(p.id)}
                style={({ pressed }) => [
                  styles.recentCard,
                  {
                    backgroundColor: colors.bgSurface,
                    borderColor: isSelected ? colors.primary : colors.borderSubtle,
                    borderWidth: isSelected ? 2 : 1,
                    transform: [{ scale: pressed ? 0.96 : 1 }],
                  },
                ]}
              >
                <View style={styles.recentGarmentWrap}>
                  <GarmentIllustration product={p} width={78} height={94} />
                </View>
                <View
                  style={[styles.marketplacePill, { backgroundColor: colors.secondarySoft }]}
                >
                  <Text
                    style={[styles.marketplacePillText, { color: colors.secondaryOnSoft }]}
                  >
                    {p.marketplace}
                  </Text>
                </View>
                <Text
                  numberOfLines={1}
                  style={[styles.recentName, { color: colors.textPrimary }]}
                >
                  {p.name}
                </Text>
                <View style={styles.recentFooterRow}>
                  <Text style={[styles.recentScore, { color: colors.primary }]}>
                    Uyum: %{score}
                  </Text>
                  <Text style={[styles.recentSize, { color: colors.textMuted }]}>
                    {recSize} Beden
                  </Text>
                </View>
              </Pressable>
            );
          })}
        </ScrollView>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  screenWrap: {
    gap: 16,
  },
  heroBanner: {
    borderRadius: 24,
    padding: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  heroTextCol: {
    flex: 1,
    paddingRight: 12,
  },
  heroPill: {
    alignSelf: 'flex-start',
    backgroundColor: 'rgba(255, 255, 255, 0.16)',
    paddingHorizontal: 9,
    paddingVertical: 3,
    borderRadius: 999,
    marginBottom: 6,
  },
  heroPillText: {
    color: '#FFFFFF',
    fontSize: 10,
    fontWeight: '700',
    letterSpacing: 0.5,
  },
  heroTitle: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: '700',
    lineHeight: 22,
  },
  heroSubtitle: {
    color: 'rgba(255, 255, 255, 0.82)',
    fontSize: 12,
    marginTop: 4,
    lineHeight: 17,
  },
  heroIconBox: {
    width: 56,
    height: 56,
    borderRadius: 16,
    backgroundColor: 'rgba(255, 255, 255, 0.15)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  card: {
    borderRadius: 24,
    padding: 16,
    borderWidth: 1,
    gap: 14,
  },
  cardHeaderRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  cardTitle: {
    fontSize: 14,
    fontWeight: '700',
  },
  shareIntentBadge: {
    paddingHorizontal: 9,
    paddingVertical: 3,
    borderRadius: 999,
  },
  shareIntentText: {
    fontSize: 11,
    fontWeight: '600',
  },
  fieldBlock: {
    gap: 6,
  },
  labelRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  fieldLabel: {
    fontSize: 12,
    fontWeight: '500',
  },
  pasteBtn: {
    paddingHorizontal: 9,
    paddingVertical: 3,
    borderRadius: 999,
  },
  pasteBtnText: {
    fontSize: 11,
    fontWeight: '700',
  },
  urlInputWrap: {
    flexDirection: 'row',
    alignItems: 'center',
    borderRadius: 16,
    borderWidth: 1,
    paddingHorizontal: 12,
    minHeight: 48,
    gap: 8,
  },
  urlInput: {
    flex: 1,
    fontSize: 12,
    paddingVertical: 10,
  },
  clearText: {
    fontSize: 11,
    fontWeight: '600',
  },
  smallLabel: {
    fontSize: 11,
    fontWeight: '500',
  },
  chipsWrap: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  sampleChip: {
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 999,
    borderWidth: 1,
  },
  sampleChipText: {
    fontSize: 12,
    fontWeight: '500',
  },
  uploadZone: {
    borderRadius: 16,
    borderWidth: 1.5,
    borderStyle: 'dashed',
    padding: 14,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    minHeight: 68,
  },
  uploadIconBox: {
    width: 40,
    height: 40,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  uploadTextCol: {
    flex: 1,
  },
  uploadTitle: {
    fontSize: 12,
    fontWeight: '600',
  },
  uploadSub: {
    fontSize: 11,
    marginTop: 2,
  },
  primaryCta: {
    minHeight: 50,
    borderRadius: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  primaryCtaText: {
    color: '#FFFFFF',
    fontSize: 14,
    fontWeight: '700',
  },
  recentSection: {
    gap: 10,
  },
  recentHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 4,
  },
  recentHint: {
    fontSize: 12,
    fontWeight: '500',
  },
  recentScrollContent: {
    gap: 12,
    paddingBottom: 4,
  },
  recentCard: {
    width: 158,
    borderRadius: 18,
    padding: 12,
  },
  recentGarmentWrap: {
    alignItems: 'center',
    marginBottom: 10,
  },
  marketplacePill: {
    alignSelf: 'flex-start',
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
  },
  marketplacePillText: {
    fontSize: 10,
    fontWeight: '700',
  },
  recentName: {
    fontSize: 12,
    fontWeight: '700',
    marginTop: 6,
  },
  recentFooterRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginTop: 6,
  },
  recentScore: {
    fontSize: 11,
    fontWeight: '700',
  },
  recentSize: {
    fontSize: 11,
    fontWeight: '500',
  },
});
