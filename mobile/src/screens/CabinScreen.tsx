import React, { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  Linking,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { BeforeAfterSlider } from '../components/BeforeAfterSlider';
import { FlagIcon, PlayIcon, ShoppingBagIcon } from '../components/SvgIllustrations';
import { getOutfitLookForProduct } from '../data/outfitCatalog';
import { ThemeColors } from '../theme/colors';
import { ComplementItem, Product, QuotaState, SizeKey } from '../types/stylo';

interface CabinScreenProps {
  colors: ThemeColors;
  product: Product;
  products: Product[];
  selectedSize: SizeKey;
  quota: QuotaState;
  sliderPct: number;
  onChangeSliderPct: (pct: number) => void;
  vtonQueueMessage: string | null;
  isGeneratingVton: boolean;
  onStartVton: () => void;
  onOpenReportAiModal: () => void;
  onSelectCabinProduct: (productId: string) => void;
  onShowSnackbar: (msg: string) => void;
  userPhotoUri?: string | null;
}

export function CabinScreen({
  colors,
  product,
  products,
  selectedSize,
  quota,
  sliderPct,
  onChangeSliderPct,
  vtonQueueMessage,
  isGeneratingVton,
  onStartVton,
  onOpenReportAiModal,
  onSelectCabinProduct,
  onShowSnackbar,
  userPhotoUri,
}: CabinScreenProps) {
  const [lookIndex, setLookIndex] = useState(0);
  useEffect(() => {
    setLookIndex(0);
  }, [product.id]);

  const activeLook = getOutfitLookForProduct(product, lookIndex);
  const dailyPct = (quota.dailyRemaining / quota.dailyTotal) * 100;
  const monthlyPct = (quota.monthlyRemaining / quota.monthlyTotal) * 100;

  const handleOpenMarketplace = async (c: ComplementItem) => {
    const targetUrl =
      c.url && /^https?:\/\//i.test(c.url)
        ? c.url
        : `https://www.trendyol.com/sr?q=${encodeURIComponent(c.name)}`;

    try {
      await Linking.openURL(targetUrl);
      onShowSnackbar(`${c.store} pazaryerinde açılıyor...`);
    } catch (error) {
      const detail =
        error instanceof Error && error.message
          ? error.message
          : JSON.stringify(error);
      Alert.alert(
        'Bağlantı Açılamadı',
        `${targetUrl}\n\nHata: ${detail}`
      );
      onShowSnackbar(`${c.store} bağlantısı açılamadı.`);
    }
  };

  return (
    <View style={styles.screenWrap}>
      {/* Quick Garment Switcher inside Magic Cabin */}
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.switcherRow}
      >
        {products.map((item) => {
          const active = item.id === product.id;
          return (
            <Pressable
              key={item.id}
              onPress={() => onSelectCabinProduct(item.id)}
              style={[
                styles.switcherChip,
                {
                  backgroundColor: active ? colors.primarySoft : colors.bgSurface,
                  borderColor: active ? colors.primary : colors.borderSubtle,
                },
              ]}
            >
              <View style={[styles.colorDot, { backgroundColor: item.colorHex }]} />
              <Text
                style={[
                  styles.switcherText,
                  { color: active ? colors.primaryOnSoft : colors.textSecondary },
                ]}
              >
                {item.name}
              </Text>
            </Pressable>
          );
        })}
      </ScrollView>

      {/* Interactive Before / After VTON Viewer */}
      <View
        style={[
          styles.viewerCard,
          {
            backgroundColor: colors.bgSurface,
            borderColor: colors.borderSubtle,
          },
        ]}
      >
        <View style={[styles.viewerHeader, { borderBottomColor: colors.borderSubtle }]}>
          <View style={styles.viewerTitleCol}>
            <Text numberOfLines={1} style={[styles.viewerTitle, { color: colors.textPrimary }]}>
              {product.name} ({selectedSize})
            </Text>
            <Text style={[styles.viewerSubtitle, { color: colors.textMuted }]}>
              Kaydırıcıyı sürükleyerek karşılaştır
            </Text>
          </View>
          <Pressable
            onPress={onOpenReportAiModal}
            style={({ pressed }) => [
              styles.reportBtn,
              {
                backgroundColor: colors.bgSurfaceAlt,
                opacity: pressed ? 0.8 : 1,
              },
            ]}
          >
            <FlagIcon size={13} color={colors.textSecondary} />
            <Text style={[styles.reportBtnText, { color: colors.textSecondary }]}>
              İçerik Bildir
            </Text>
          </Pressable>
        </View>

        <BeforeAfterSlider
          product={product}
          colors={colors}
          sliderPct={sliderPct}
          onChangePct={onChangeSliderPct}
          userPhotoUri={userPhotoUri}
        />
      </View>

      {/* VTON Quota & Queue Action Card */}
      <View
        style={[
          styles.card,
          {
            backgroundColor: colors.bgSurface,
            borderColor: colors.borderSubtle,
          },
        ]}
      >
        <View style={styles.quotaHeader}>
          <Text style={[styles.cardTitleSmall, { color: colors.textPrimary }]}>
            Sanal Giydirme (VTON) Kotası
          </Text>
          <Text style={[styles.sseBadgeText, { color: colors.primary }]}>
            Asenkron Kuyruk (SSE)
          </Text>
        </View>

        <View style={styles.quotaGrid}>
          <View style={styles.quotaCol}>
            <View style={styles.quotaLabelRow}>
              <Text style={[styles.quotaLabel, { color: colors.textMuted }]}>Günlük Hak</Text>
              <Text style={[styles.quotaVal, { color: colors.textPrimary }]}>
                {quota.dailyRemaining} / {quota.dailyTotal}
              </Text>
            </View>
            <View style={[styles.quotaTrack, { backgroundColor: colors.bgSurfaceAlt }]}>
              <View
                style={[
                  styles.quotaFill,
                  { width: `${dailyPct}%`, backgroundColor: colors.primary },
                ]}
              />
            </View>
          </View>

          <View style={styles.quotaCol}>
            <View style={styles.quotaLabelRow}>
              <Text style={[styles.quotaLabel, { color: colors.textMuted }]}>Aylık Hak</Text>
              <Text style={[styles.quotaVal, { color: colors.textPrimary }]}>
                {quota.monthlyRemaining} / {quota.monthlyTotal}
              </Text>
            </View>
            <View style={[styles.quotaTrack, { backgroundColor: colors.bgSurfaceAlt }]}>
              <View
                style={[
                  styles.quotaFill,
                  { width: `${monthlyPct}%`, backgroundColor: colors.secondary },
                ]}
              />
            </View>
          </View>
        </View>

        {vtonQueueMessage && (
          <View style={[styles.queueStatusBox, { backgroundColor: colors.primarySoft }]}>
            <ActivityIndicator size="small" color={colors.primaryOnSoft} />
            <Text style={[styles.queueStatusText, { color: colors.primaryOnSoft }]}>
              {vtonQueueMessage}
            </Text>
          </View>
        )}

        <Pressable
          onPress={onStartVton}
          disabled={isGeneratingVton}
          style={({ pressed }) => [
            styles.vtonCta,
            {
              backgroundColor: colors.primary,
              opacity: isGeneratingVton ? 0.6 : 1,
              transform: [{ scale: pressed && !isGeneratingVton ? 0.98 : 1 }],
            },
          ]}
        >
          <PlayIcon size={15} color="#FFFFFF" />
          <Text style={styles.vtonCtaText}>Yeni Sanal Giydirme Başlat</Text>
        </Pressable>
      </View>

      {/* Curated Dynamic Outfit Suggestions */}
      <View style={styles.complementsSection}>
        <View style={styles.complementsHeader}>
          <View>
            <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>
              Bu Parçayla Uyumlu Kombinler
            </Text>
            <Text style={[styles.hslEngineLabel, { color: colors.primary }]}>
              {activeLook.styleName} · {activeLook.moodTag}
            </Text>
          </View>
          <Pressable
            onPress={() => {
              setLookIndex((prev) => prev + 1);
              onShowSnackbar('Yeni stil kombini önerildi.');
            }}
            style={({ pressed }) => [
              styles.reportBtn,
              {
                backgroundColor: colors.primarySoft,
                opacity: pressed ? 0.8 : 1,
              },
            ]}
          >
            <Text style={[styles.reportBtnText, { color: colors.primaryOnSoft }]}>
              ↻ Farklı Kombin
            </Text>
          </Pressable>
        </View>

        <View style={styles.complementsList}>
          {activeLook.items.map((c, idx) => (
            <View
              key={`${c.name}-${idx}`}
              style={[
                styles.complementCard,
                {
                  backgroundColor: colors.bgSurface,
                  borderColor: colors.borderSubtle,
                },
              ]}
            >
              <View
                style={[
                  styles.swatchBox,
                  {
                    backgroundColor: c.swatch,
                    borderColor: colors.borderSubtle,
                  },
                ]}
              >
                <ShoppingBagIcon
                  size={18}
                  color={c.swatch.toUpperCase() === '#FAF9F6' || c.swatch.toUpperCase() === '#F5EFE6' ? '#17211C' : '#FFFFFF'}
                />
              </View>

              <View style={styles.complementInfo}>
                <View style={[styles.hslPill, { backgroundColor: colors.primarySoft }]}>
                  <Text style={[styles.hslPillText, { color: colors.primaryOnSoft }]}>
                    {c.hsl}
                  </Text>
                </View>
                <Text
                  numberOfLines={1}
                  style={[styles.complementName, { color: colors.textPrimary }]}
                >
                  {c.name}
                </Text>
                <Text style={[styles.complementMeta, { color: colors.textMuted }]}>
                  {c.store} · {c.price}
                </Text>
              </View>

              <Pressable
                onPress={() => handleOpenMarketplace(c)}
                style={({ pressed }) => [
                  styles.affiliateBtn,
                  {
                    backgroundColor: colors.bgSurfaceAlt,
                    borderColor: colors.borderSubtle,
                    transform: [{ scale: pressed ? 0.96 : 1 }],
                  },
                ]}
              >
                <Text style={[styles.affiliateBtnTitle, { color: colors.textPrimary }]}>
                  Pazaryerinde Gör
                </Text>
                <Text style={[styles.affiliateBtnSub, { color: colors.textMuted }]}>
                  (Sponsorlu)
                </Text>
              </Pressable>
            </View>
          ))}
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  screenWrap: {
    gap: 16,
  },
  switcherRow: {
    gap: 8,
  },
  switcherChip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 999,
    borderWidth: 1,
  },
  colorDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  switcherText: {
    fontSize: 12,
    fontWeight: '600',
  },
  viewerCard: {
    borderRadius: 24,
    borderWidth: 1,
    overflow: 'hidden',
  },
  viewerHeader: {
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderBottomWidth: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 10,
  },
  viewerTitleCol: {
    flex: 1,
  },
  viewerTitle: {
    fontSize: 12,
    fontWeight: '700',
  },
  viewerSubtitle: {
    fontSize: 11,
    marginTop: 1,
  },
  reportBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    paddingHorizontal: 10,
    paddingVertical: 7,
    borderRadius: 12,
  },
  reportBtnText: {
    fontSize: 11,
    fontWeight: '600',
  },
  card: {
    borderRadius: 24,
    padding: 16,
    borderWidth: 1,
    gap: 12,
  },
  quotaHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  cardTitleSmall: {
    fontSize: 12,
    fontWeight: '700',
  },
  sseBadgeText: {
    fontSize: 11,
    fontWeight: '700',
  },
  quotaGrid: {
    flexDirection: 'row',
    gap: 12,
  },
  quotaCol: {
    flex: 1,
    gap: 5,
  },
  quotaLabelRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  quotaLabel: {
    fontSize: 11,
  },
  quotaVal: {
    fontSize: 11,
    fontWeight: '700',
  },
  quotaTrack: {
    height: 8,
    borderRadius: 999,
    overflow: 'hidden',
  },
  quotaFill: {
    height: '100%',
    borderRadius: 999,
  },
  queueStatusBox: {
    borderRadius: 16,
    padding: 12,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  queueStatusText: {
    flex: 1,
    fontSize: 12,
    fontWeight: '600',
  },
  vtonCta: {
    minHeight: 48,
    borderRadius: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  vtonCtaText: {
    color: '#FFFFFF',
    fontSize: 12,
    fontWeight: '700',
  },
  complementsSection: {
    gap: 10,
  },
  complementsHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 4,
  },
  sectionTitle: {
    fontSize: 14,
    fontWeight: '700',
  },
  hslEngineLabel: {
    fontSize: 11,
    fontWeight: '500',
  },
  complementsList: {
    gap: 10,
  },
  complementCard: {
    borderRadius: 18,
    padding: 12,
    borderWidth: 1,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  swatchBox: {
    width: 48,
    height: 48,
    borderRadius: 12,
    borderWidth: 1,
    alignItems: 'center',
    justifyContent: 'center',
  },
  complementInfo: {
    flex: 1,
  },
  hslPill: {
    alignSelf: 'flex-start',
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
  },
  hslPillText: {
    fontSize: 10,
    fontWeight: '700',
  },
  complementName: {
    fontSize: 12,
    fontWeight: '700',
    marginTop: 4,
  },
  complementMeta: {
    fontSize: 11,
    marginTop: 1,
  },
  affiliateBtn: {
    paddingHorizontal: 10,
    paddingVertical: 8,
    borderRadius: 12,
    borderWidth: 1,
    alignItems: 'center',
    justifyContent: 'center',
  },
  affiliateBtnTitle: {
    fontSize: 10,
    fontWeight: '700',
  },
  affiliateBtnSub: {
    fontSize: 9,
    marginTop: 1,
  },
});
