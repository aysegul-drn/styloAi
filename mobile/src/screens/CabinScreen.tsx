import React, { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  Linking,
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { BeforeAfterSlider, CabinInteractionMode } from '../components/BeforeAfterSlider';
import { GarmentCropModal } from '../components/GarmentCropModal';
import {
  FlagIcon,
  ImageIcon,
  PlayIcon,
  ShoppingBagIcon,
  VtonStudioFigure,
} from '../components/SvgIllustrations';
import { getOutfitLookForProduct } from '../data/outfitCatalog';
import { ThemeColors } from '../theme/colors';
import {
  ComplementItem,
  GarmentMaskStyle,
  GarmentPlacement,
  Product,
  QuotaState,
  SizeKey,
} from '../types/stylo';

interface CabinScreenProps {
  colors: ThemeColors;
  product: Product;
  products: Product[];
  selectedSize: SizeKey;
  quota: QuotaState;
  sliderPct: number;
  onChangeSliderPct: (pct: number) => void;
  placement: GarmentPlacement;
  onChangePlacement: (next: GarmentPlacement) => void;
  onResetPlacement: () => void;
  onAttachProductImage: (productId: string, crop: boolean) => void;
  onPickUserPhoto: () => void;
  onDragActiveChange?: (active: boolean) => void;
  aiResultUri?: string | null;
  aiProviderName?: string | null;
  onClearAiResult?: () => void;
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
  placement,
  onChangePlacement,
  onResetPlacement,
  onAttachProductImage,
  onPickUserPhoto,
  onDragActiveChange,
  aiResultUri,
  aiProviderName,
  onClearAiResult,
  vtonQueueMessage,
  isGeneratingVton,
  onStartVton,
  onOpenReportAiModal,
  onSelectCabinProduct,
  onShowSnackbar,
  userPhotoUri,
}: CabinScreenProps) {
  const [lookIndex, setLookIndex] = useState(0);
  const [interactionMode, setInteractionMode] = useState<CabinInteractionMode>('compare');
  const [fullScreenOpen, setFullScreenOpen] = useState(false);
  const [cropModalOpen, setCropModalOpen] = useState(false);

  useEffect(() => {
    setLookIndex(0);
  }, [product.id]);

  const hasExactProductPhoto = Boolean(product.screenshotUri || product.imageUri);
  const activeLook = getOutfitLookForProduct(product, lookIndex);
  const dailyPct = (quota.dailyRemaining / quota.dailyTotal) * 100;
  const monthlyPct = (quota.monthlyRemaining / quota.monthlyTotal) * 100;

  const adjustScale = (delta: number) => {
    const next = Math.max(0.35, Math.min(2.2, Number((placement.scale + delta).toFixed(2))));
    onChangePlacement({ ...placement, scale: next });
  };

  const adjustRotation = (deltaDeg: number) => {
    const current = placement.rotateDeg ?? 0;
    const next = Math.max(-25, Math.min(25, current + deltaDeg));
    onChangePlacement({ ...placement, rotateDeg: next });
  };

  const cycleMaskStyle = () => {
    const order: GarmentMaskStyle[] = ['natural', 'soft', 'full'];
    const current = placement.maskStyle ?? 'natural';
    const next = order[(order.indexOf(current) + 1) % order.length];
    onChangePlacement({ ...placement, maskStyle: next });
    const labels: Record<GarmentMaskStyle, string> = {
      natural: 'Doğal Silüet',
      soft: 'Yumuşak Kenar',
      full: 'Tam Görsel',
    };
    onShowSnackbar(`Görünüm: ${labels[next]}`);
  };

  const nudgeY = (deltaPct: number) => {
    const nextY = Math.max(-46, Math.min(46, placement.dyPct + deltaPct));
    onChangePlacement({ ...placement, dyPct: nextY });
  };

  const cycleOpacity = () => {
    const steps = [1.0, 0.9, 0.8];
    const current = placement.opacity ?? 0.96;
    const next = current > 0.95 ? steps[1] : current > 0.85 ? steps[2] : steps[0];
    onChangePlacement({ ...placement, opacity: next });
    onShowSnackbar(`Harmanlama: %${Math.round(next * 100)}`);
  };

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
              {interactionMode === 'align'
                ? 'Ürünü parmağınla sürükle veya boyutlandır'
                : 'Kaydırıcıyı sürükleyerek karşılaştır'}
            </Text>
          </View>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}>
            <Pressable
              onPress={() => setFullScreenOpen(true)}
              style={({ pressed }) => [
                styles.reportBtn,
                {
                  backgroundColor: colors.primarySoft,
                  opacity: pressed ? 0.8 : 1,
                },
              ]}
            >
              <Text style={[styles.reportBtnText, { color: colors.primaryOnSoft }]}>
                Tam Ekran
              </Text>
            </Pressable>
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
            </Pressable>
          </View>
        </View>

        {/* Mode Switcher: Compare vs On-Body Alignment */}
        <View
          style={{
            flexDirection: 'row',
            gap: 6,
            paddingHorizontal: 12,
            paddingVertical: 8,
            backgroundColor: colors.bgSurfaceAlt,
            borderBottomWidth: 1,
            borderBottomColor: colors.borderSubtle,
          }}
        >
          <Pressable
            onPress={() => setInteractionMode('compare')}
            style={{
              flex: 1,
              minHeight: 36,
              borderRadius: 10,
              alignItems: 'center',
              justifyContent: 'center',
              backgroundColor:
                interactionMode === 'compare' ? colors.primary : colors.bgSurface,
            }}
          >
            <Text
              style={{
                fontSize: 11,
                fontWeight: '700',
                color: interactionMode === 'compare' ? '#FFFFFF' : colors.textSecondary,
              }}
            >
              ⇆ Önce / Sonra Kıyasla
            </Text>
          </Pressable>
          <Pressable
            onPress={() => setInteractionMode('align')}
            style={{
              flex: 1,
              minHeight: 36,
              borderRadius: 10,
              alignItems: 'center',
              justifyContent: 'center',
              backgroundColor:
                interactionMode === 'align' ? colors.primary : colors.bgSurface,
            }}
          >
            <Text
              style={{
                fontSize: 11,
                fontWeight: '700',
                color: interactionMode === 'align' ? '#FFFFFF' : colors.textSecondary,
              }}
            >
              ✥ Üzerime Hizala
            </Text>
          </Pressable>
        </View>

        <BeforeAfterSlider
          product={product}
          colors={colors}
          sliderPct={sliderPct}
          onChangePct={onChangeSliderPct}
          userPhotoUri={userPhotoUri}
          aiResultUri={aiResultUri}
          mode={interactionMode}
          placement={placement}
          onChangePlacement={onChangePlacement}
          onDragActiveChange={onDragActiveChange}
          canvasHeight={430}
        />

        {/* Active Photorealistic AI Result Banner */}
        {aiResultUri && interactionMode === 'compare' && (
          <View
            style={{
              flexDirection: 'row',
              alignItems: 'center',
              justifyContent: 'space-between',
              paddingHorizontal: 12,
              paddingVertical: 8,
              backgroundColor: colors.primarySoft,
              borderTopWidth: 1,
              borderTopColor: colors.borderSubtle,
            }}
          >
            <Text style={{ flex: 1, fontSize: 11, fontWeight: '700', color: colors.primaryOnSoft }}>
              ✨ Gerçek AI Giydirme Aktif ({aiProviderName || 'Diffusion VTON'})
            </Text>
            {onClearAiResult && (
              <Pressable
                onPress={onClearAiResult}
                style={{
                  paddingHorizontal: 10,
                  paddingVertical: 4,
                  borderRadius: 999,
                  backgroundColor: colors.bgSurface,
                }}
              >
                <Text style={{ fontSize: 10, fontWeight: '700', color: colors.textSecondary }}>
                  Manuel Moda Dön
                </Text>
              </Pressable>
            )}
          </View>
        )}

        {/* Precision On-Body Controls & Exact Product Photo Quick Actions */}
        <View
          style={{
            paddingHorizontal: 12,
            paddingVertical: 10,
            gap: 8,
            borderTopWidth: 1,
            borderTopColor: colors.borderSubtle,
            backgroundColor: colors.bgSurface,
          }}
        >
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}>
            <Pressable
              onPress={() => adjustScale(-0.08)}
              style={{
                flex: 1,
                minHeight: 36,
                borderRadius: 10,
                backgroundColor: colors.bgSurfaceAlt,
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <Text style={{ fontSize: 11, fontWeight: '700', color: colors.textPrimary }}>
                − Küçült
              </Text>
            </Pressable>
            <Pressable
              onPress={() => adjustScale(0.08)}
              style={{
                flex: 1,
                minHeight: 36,
                borderRadius: 10,
                backgroundColor: colors.bgSurfaceAlt,
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <Text style={{ fontSize: 11, fontWeight: '700', color: colors.textPrimary }}>
                + Büyüt
              </Text>
            </Pressable>
            <Pressable
              onPress={() => nudgeY(-3)}
              style={{
                minWidth: 38,
                minHeight: 36,
                borderRadius: 10,
                backgroundColor: colors.bgSurfaceAlt,
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <Text style={{ fontSize: 13, fontWeight: '800', color: colors.textPrimary }}>↑</Text>
            </Pressable>
            <Pressable
              onPress={() => nudgeY(3)}
              style={{
                minWidth: 38,
                minHeight: 36,
                borderRadius: 10,
                backgroundColor: colors.bgSurfaceAlt,
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <Text style={{ fontSize: 13, fontWeight: '800', color: colors.textPrimary }}>↓</Text>
            </Pressable>
            <Pressable
              onPress={onResetPlacement}
              style={{
                paddingHorizontal: 10,
                minHeight: 36,
                borderRadius: 10,
                backgroundColor: colors.secondarySoft,
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <Text style={{ fontSize: 11, fontWeight: '700', color: colors.secondaryOnSoft }}>
                ↺ Sıfırla
              </Text>
            </Pressable>
          </View>

          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}>
            <Pressable
              onPress={() => adjustRotation(-3)}
              style={{
                flex: 1,
                minHeight: 34,
                borderRadius: 10,
                backgroundColor: colors.bgSurfaceAlt,
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <Text style={{ fontSize: 11, fontWeight: '700', color: colors.textPrimary }}>
                ⟲ Sola Eğ
              </Text>
            </Pressable>
            <Pressable
              onPress={() => adjustRotation(3)}
              style={{
                flex: 1,
                minHeight: 34,
                borderRadius: 10,
                backgroundColor: colors.bgSurfaceAlt,
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <Text style={{ fontSize: 11, fontWeight: '700', color: colors.textPrimary }}>
                ⟳ Sağa Eğ
              </Text>
            </Pressable>
            <Pressable
              onPress={cycleOpacity}
              style={{
                flex: 1,
                minHeight: 34,
                borderRadius: 10,
                backgroundColor: colors.bgSurfaceAlt,
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <Text style={{ fontSize: 11, fontWeight: '700', color: colors.textPrimary }}>
                ◐ %{Math.round((placement.opacity ?? 0.96) * 100)}
              </Text>
            </Pressable>
            <Pressable
              onPress={cycleMaskStyle}
              style={{
                flex: 1,
                minHeight: 34,
                borderRadius: 10,
                backgroundColor: colors.primarySoft,
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <Text style={{ fontSize: 11, fontWeight: '700', color: colors.primaryOnSoft }}>
                {(placement.maskStyle ?? 'natural') === 'soft'
                  ? 'Yumuşak'
                  : (placement.maskStyle ?? 'natural') === 'full'
                  ? 'Tam'
                  : 'Doğal'}
              </Text>
            </Pressable>
          </View>

          <View style={{ flexDirection: 'row', gap: 8 }}>
            <Pressable
              onPress={() => {
                if (!hasExactProductPhoto) {
                  onAttachProductImage(product.id, false);
                  return;
                }
                setCropModalOpen(true);
              }}
              style={{
                flex: 1,
                minHeight: 40,
                borderRadius: 11,
                borderWidth: 1,
                borderColor: colors.primary,
                backgroundColor: colors.primary,
                flexDirection: 'row',
                alignItems: 'center',
                justifyContent: 'center',
                gap: 6,
                paddingHorizontal: 8,
              }}
            >
              <ImageIcon size={14} color="#FFFFFF" />
              <Text style={{ fontSize: 11, fontWeight: '700', color: '#FFFFFF' }}>
                {hasExactProductPhoto ? '✂ Sadece Kıyafeti Kırp' : 'Ürün Fotoğrafı Ekle'}
              </Text>
            </Pressable>

            <Pressable
              onPress={onPickUserPhoto}
              style={{
                flex: 1,
                minHeight: 40,
                borderRadius: 11,
                borderWidth: 1,
                borderColor: colors.borderSubtle,
                backgroundColor: colors.bgSurfaceAlt,
                alignItems: 'center',
                justifyContent: 'center',
                paddingHorizontal: 8,
              }}
            >
              <Text style={{ fontSize: 11, fontWeight: '700', color: colors.textPrimary }}>
                {userPhotoUri ? 'Fotoğrafımı Değiştir' : 'Fotoğrafımı Yükle'}
              </Text>
            </Pressable>
          </View>
        </View>
      </View>

      {/* In-App Garment Crop Modal */}
      <GarmentCropModal
        visible={cropModalOpen}
        colors={colors}
        product={product}
        placement={placement}
        onSave={(crop) => {
          onChangePlacement({ ...placement, ...crop });
          setInteractionMode('align');
          onShowSnackbar('Kıyafet kırpıldı! Parmağınla tam üzerine hizalayabilirsin.');
        }}
        onClose={() => setCropModalOpen(false)}
      />

      {/* Full-Screen Zoom Inspection Modal */}
      <Modal
        visible={fullScreenOpen}
        transparent
        animationType="fade"
        onRequestClose={() => setFullScreenOpen(false)}
      >
        <View
          style={{
            flex: 1,
            backgroundColor: 'rgba(10, 15, 12, 0.94)',
            justifyContent: 'center',
            alignItems: 'center',
            padding: 16,
          }}
        >
          <View
            style={{
              width: '100%',
              maxWidth: 380,
              borderRadius: 24,
              overflow: 'hidden',
              backgroundColor: colors.bgSurface,
              borderWidth: 1,
              borderColor: colors.borderSubtle,
            }}
          >
            <View
              style={{
                flexDirection: 'row',
                justifyContent: 'space-between',
                alignItems: 'center',
                paddingHorizontal: 16,
                paddingVertical: 12,
                borderBottomWidth: 1,
                borderBottomColor: colors.borderSubtle,
              }}
            >
              <Text
                numberOfLines={1}
                style={{ flex: 1, fontSize: 13, fontWeight: '700', color: colors.textPrimary }}
              >
                {product.name} ({selectedSize})
              </Text>
              <Pressable
                onPress={() => setFullScreenOpen(false)}
                style={{
                  paddingHorizontal: 12,
                  paddingVertical: 6,
                  borderRadius: 999,
                  backgroundColor: colors.primary,
                }}
              >
                <Text style={{ color: '#FFFFFF', fontSize: 11, fontWeight: '700' }}>Kapat</Text>
              </Pressable>
            </View>
            <VtonStudioFigure
              product={product}
              isAfter
              colors={colors}
              width={360}
              height={500}
              userPhotoUri={userPhotoUri}
              aiResultUri={aiResultUri}
              placement={placement}
            />
          </View>
        </View>
      </Modal>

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
          <Text style={styles.vtonCtaText}>
            {isGeneratingVton
              ? 'Yapay Zekâ Kıyafeti Giydiriyor...'
              : '✨ Gerçek Yapay Zekâ ile Üzerime Giydir'}
          </Text>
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
