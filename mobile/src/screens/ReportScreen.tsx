import React from 'react';
import { Pressable, Share, StyleSheet, Text, View } from 'react-native';
import {
  SelectableCategory,
  getAdjustedScore,
  getRecommendedSizeForProfile,
} from '../engine/fitEngine';
import { ThemeColors } from '../theme/colors';
import { BodyProfile, Product, SizeKey } from '../types/stylo';
import {
  BookmarkIcon,
  ChatBubbleIcon,
  CheckIcon,
  CircularScoreRing,
  GarmentIllustration,
  InfoIcon,
  ShareUploadIcon,
  StarIcon,
} from '../components/SvgIllustrations';

interface ReportScreenProps {
  colors: ThemeColors;
  product: Product;
  selectedSize: SizeKey;
  profile: BodyProfile;
  isSaved: boolean;
  onSelectSize: (size: SizeKey) => void;
  onRecategorizeProduct: (productId: string, nextCategory: SelectableCategory) => void;
  onOpenCabin: () => void;
  onToggleSaveWardrobe: (productId: string) => void;
}

const SIZES: SizeKey[] = ['S', 'M', 'L'];
const REPORT_CATEGORIES: SelectableCategory[] = [
  'Alt Giyim',
  'Üst Giyim',
  'Elbise',
  'Dış Giyim',
];

export function ReportScreen({
  colors,
  product,
  selectedSize,
  profile,
  isSaved,
  onSelectSize,
  onRecategorizeProduct,
  onOpenCabin,
  onToggleSaveWardrobe,
}: ReportScreenProps) {
  const sizeData = product.sizes[selectedSize];
  const recommendedSize = getRecommendedSizeForProfile(product, profile);
  const score = getAdjustedScore(product, selectedSize, profile);

  const handleShareReport = async () => {
    try {
      await Share.share({
        message: `StyloAI Beden Raporu — ${product.name} (${product.marketplace}): Önerilen ${recommendedSize} Beden, Uyum Skoru %${score}/100. ${sizeData.summary}`,
      });
    } catch {
      // Ignore user dismiss
    }
  };

  return (
    <View style={styles.screenWrap}>
      {/* Selected Product Summary Card */}
      <View
        style={[
          styles.summaryCard,
          {
            backgroundColor: colors.bgSurface,
            borderColor: colors.borderSubtle,
          },
        ]}
      >
        <GarmentIllustration product={product} width={64} height={80} />
        <View style={styles.summaryInfo}>
          <View style={styles.summaryBadges}>
            <View style={[styles.badge, { backgroundColor: colors.secondarySoft }]}>
              <Text style={[styles.badgeText, { color: colors.secondaryOnSoft }]}>
                {product.marketplace}
              </Text>
            </View>
            <View style={[styles.badge, { backgroundColor: colors.bgSurfaceAlt }]}>
              <Text style={[styles.badgeText, { color: colors.textSecondary }]}>
                {product.fitType}
              </Text>
            </View>
          </View>
          <Text numberOfLines={1} style={[styles.productTitle, { color: colors.textPrimary }]}>
            {product.name}
          </Text>
          <Text style={[styles.fabricText, { color: colors.textMuted }]}>
            {product.fabric} · {product.price}
          </Text>
        </View>
        <Pressable
          onPress={handleShareReport}
          hitSlop={8}
          style={[styles.iconActionBtn, { backgroundColor: colors.bgSurfaceAlt }]}
          accessibilityRole="button"
          accessibilityLabel="Beden raporunu paylaş"
        >
          <ShareUploadIcon size={18} color={colors.textPrimary} />
        </Pressable>
      </View>

      {/* Quick Category Correction Row */}
      <View style={{ gap: 6 }}>
        <Text style={[styles.sectionHeaderSmall, { color: colors.textMuted }]}>
          KATEGORİ ({product.category.toUpperCase()}) · YANLIŞSA DÜZELT
        </Text>
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 }}>
          {REPORT_CATEGORIES.map((cat) => {
            const active = product.category === cat;
            return (
              <Pressable
                key={cat}
                onPress={() => {
                  if (!active) onRecategorizeProduct(product.id, cat);
                }}
                style={{
                  paddingHorizontal: 11,
                  paddingVertical: 6,
                  borderRadius: 999,
                  borderWidth: 1,
                  backgroundColor: active ? colors.primarySoft : colors.bgSurface,
                  borderColor: active ? colors.primary : colors.borderSubtle,
                }}
              >
                <Text
                  style={{
                    fontSize: 11,
                    fontWeight: '700',
                    color: active ? colors.primaryOnSoft : colors.textSecondary,
                  }}
                >
                  {cat}
                </Text>
              </Pressable>
            );
          })}
        </View>
      </View>

      {/* Circular Fit Score + Recommended Size + Regional Bars */}
      <View
        style={[
          styles.card,
          {
            backgroundColor: colors.bgSurface,
            borderColor: colors.borderSubtle,
          },
        ]}
      >
        <View style={styles.scoreRow}>
          <View style={styles.ringWrap}>
            <CircularScoreRing score={score} colors={colors} size={112} />
            <View style={styles.ringCenterText}>
              <Text style={[styles.scoreNumber, { color: colors.textPrimary }]}>{score}</Text>
              <Text style={[styles.scoreDenom, { color: colors.textMuted }]}>/ 100</Text>
            </View>
          </View>

          <View style={styles.scoreDetails}>
            <View style={[styles.recPill, { backgroundColor: colors.primarySoft }]}>
              <CheckIcon size={14} color={colors.primaryOnSoft} />
              <Text style={[styles.recPillText, { color: colors.primaryOnSoft }]}>
                Önerilen: {recommendedSize} Beden
              </Text>
            </View>
            <Text style={[styles.fitLabelTitle, { color: colors.textPrimary }]}>
              {sizeData.label}
            </Text>
            <Text style={[styles.selectedMeta, { color: colors.textSecondary }]}>
              Seçili beden:{' '}
              <Text style={styles.boldText}>{selectedSize}</Text> · Tercih: {profile.fitPref}
            </Text>
          </View>
        </View>

        {/* Size Selector Segmented Control (S / M / L) */}
        <View style={[styles.segmentedBar, { backgroundColor: colors.bgSurfaceAlt }]}>
          {SIZES.map((sz) => {
            const active = selectedSize === sz;
            const isRec = sz === recommendedSize;
            return (
              <Pressable
                key={sz}
                onPress={() => onSelectSize(sz)}
                style={[
                  styles.segmentBtn,
                  active && { backgroundColor: colors.primary },
                ]}
                accessibilityRole="button"
                accessibilityState={{ selected: active }}
              >
                <Text
                  style={[
                    styles.segmentBtnText,
                    { color: active ? '#FFFFFF' : colors.textSecondary },
                  ]}
                >
                  {sz} Beden
                </Text>
                {isRec && (
                  <View
                    style={[
                      styles.recDot,
                      { backgroundColor: active ? '#FFFFFF' : colors.primary },
                    ]}
                  />
                )}
              </Pressable>
            );
          })}
        </View>

        {/* Regional Fit Bars */}
        <View style={styles.regionsSection}>
          <Text style={[styles.sectionHeaderSmall, { color: colors.textMuted }]}>
            BÖLGESEL KALIP UYUMU
          </Text>
          {sizeData.regions.map((r) => {
            const barColor =
              r.tone === 'warn'
                ? colors.secondary
                : r.tone === 'neutral'
                ? colors.borderSubtle
                : colors.primary;
            const statusColor =
              r.tone === 'warn'
                ? colors.secondary
                : r.tone === 'neutral'
                ? colors.textMuted
                : colors.primary;

            return (
              <View key={r.name} style={styles.regionItem}>
                <View style={styles.regionLabelRow}>
                  <Text style={[styles.regionName, { color: colors.textPrimary }]}>{r.name}</Text>
                  <Text style={[styles.regionStatus, { color: statusColor }]}>{r.status}</Text>
                </View>
                <View style={[styles.progressTrack, { backgroundColor: colors.bgSurfaceAlt }]}>
                  <View
                    style={[
                      styles.progressFill,
                      {
                        width: `${r.pct}%`,
                        backgroundColor: barColor,
                      },
                    ]}
                  />
                </View>
              </View>
            );
          })}
        </View>
      </View>

      {/* Fabric & Cut Warnings */}
      <View
        style={[
          styles.warningsCard,
          {
            backgroundColor: colors.secondarySoft,
            borderColor: colors.borderSubtle,
          },
        ]}
      >
        <View style={styles.warningsHeader}>
          <InfoIcon size={16} color={colors.secondaryOnSoft} />
          <Text style={[styles.warningsTitle, { color: colors.secondaryOnSoft }]}>
            Kumaş & Kesim Notları
          </Text>
        </View>
        <View style={styles.warningsList}>
          {product.warnings.map((w, idx) => (
            <View key={idx} style={styles.warningRow}>
              <Text style={[styles.warningBullet, { color: colors.secondaryOnSoft }]}>•</Text>
              <Text style={[styles.warningText, { color: colors.secondaryOnSoft }]}>{w}</Text>
            </View>
          ))}
        </View>
      </View>

      {/* Inclusive AI Explanation Box */}
      <View
        style={[
          styles.card,
          {
            backgroundColor: colors.bgSurface,
            borderColor: colors.borderSubtle,
          },
        ]}
      >
        <View style={styles.aiSummaryHeader}>
          <View style={[styles.aiIconBadge, { backgroundColor: colors.primarySoft }]}>
            <ChatBubbleIcon size={14} color={colors.primaryOnSoft} />
          </View>
          <Text style={[styles.warningsTitle, { color: colors.textPrimary }]}>
            Yapay Zekâ Gerekçe Özeti
          </Text>
        </View>
        <Text style={[styles.aiSummaryBody, { color: colors.textSecondary }]}>
          {sizeData.summary}
        </Text>
      </View>

      {/* Bottom Action Buttons */}
      <View style={styles.bottomActionsRow}>
        <Pressable
          onPress={onOpenCabin}
          style={({ pressed }) => [
            styles.actionPrimary,
            {
              backgroundColor: colors.primary,
              transform: [{ scale: pressed ? 0.97 : 1 }],
            },
          ]}
        >
          <StarIcon size={16} color="#FFFFFF" />
          <Text style={styles.actionPrimaryText}>Sihirli Kabin&apos;de Dene</Text>
        </Pressable>

        <Pressable
          onPress={() => onToggleSaveWardrobe(product.id)}
          style={({ pressed }) => [
            styles.actionSecondary,
            {
              backgroundColor: colors.bgSurface,
              borderColor: colors.borderSubtle,
              transform: [{ scale: pressed ? 0.97 : 1 }],
            },
          ]}
        >
          <BookmarkIcon size={16} color={colors.textPrimary} filled={isSaved} />
          <Text style={[styles.actionSecondaryText, { color: colors.textPrimary }]}>
            {isSaved ? 'Gardıropta Kayıtlı' : 'Gardıroba Kaydet'}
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
  summaryCard: {
    borderRadius: 24,
    padding: 14,
    borderWidth: 1,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 14,
  },
  summaryInfo: {
    flex: 1,
  },
  summaryBadges: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginBottom: 4,
  },
  badge: {
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
  },
  badgeText: {
    fontSize: 10,
    fontWeight: '700',
  },
  productTitle: {
    fontSize: 14,
    fontWeight: '700',
  },
  fabricText: {
    fontSize: 12,
    marginTop: 2,
  },
  iconActionBtn: {
    width: 40,
    height: 40,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  card: {
    borderRadius: 24,
    padding: 16,
    borderWidth: 1,
  },
  scoreRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 16,
  },
  ringWrap: {
    width: 112,
    height: 112,
    alignItems: 'center',
    justifyContent: 'center',
    position: 'relative',
  },
  ringCenterText: {
    position: 'absolute',
    alignItems: 'center',
    justifyContent: 'center',
  },
  scoreNumber: {
    fontSize: 24,
    fontWeight: '800',
  },
  scoreDenom: {
    fontSize: 10,
    fontWeight: '600',
  },
  scoreDetails: {
    flex: 1,
  },
  recPill: {
    alignSelf: 'flex-start',
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
    marginBottom: 6,
  },
  recPillText: {
    fontSize: 12,
    fontWeight: '700',
  },
  fitLabelTitle: {
    fontSize: 14,
    fontWeight: '700',
  },
  selectedMeta: {
    fontSize: 12,
    marginTop: 4,
  },
  boldText: {
    fontWeight: '700',
  },
  segmentedBar: {
    flexDirection: 'row',
    gap: 8,
    padding: 4,
    borderRadius: 16,
    marginTop: 16,
  },
  segmentBtn: {
    flex: 1,
    minHeight: 44,
    borderRadius: 12,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 5,
  },
  segmentBtnText: {
    fontSize: 12,
    fontWeight: '700',
  },
  recDot: {
    width: 6,
    height: 6,
    borderRadius: 3,
  },
  regionsSection: {
    marginTop: 16,
    gap: 10,
  },
  sectionHeaderSmall: {
    fontSize: 11,
    fontWeight: '700',
    letterSpacing: 0.6,
  },
  regionItem: {
    gap: 4,
  },
  regionLabelRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  regionName: {
    fontSize: 12,
    fontWeight: '500',
  },
  regionStatus: {
    fontSize: 12,
    fontWeight: '700',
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
  warningsCard: {
    borderRadius: 24,
    padding: 16,
    borderWidth: 1,
    gap: 8,
  },
  warningsHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  warningsTitle: {
    fontSize: 12,
    fontWeight: '700',
  },
  warningsList: {
    gap: 6,
  },
  warningRow: {
    flexDirection: 'row',
    gap: 6,
  },
  warningBullet: {
    fontSize: 12,
    lineHeight: 18,
  },
  warningText: {
    flex: 1,
    fontSize: 12,
    lineHeight: 18,
  },
  aiSummaryHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginBottom: 8,
  },
  aiIconBadge: {
    width: 26,
    height: 26,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
  },
  aiSummaryBody: {
    fontSize: 12,
    lineHeight: 19,
  },
  bottomActionsRow: {
    flexDirection: 'row',
    gap: 10,
  },
  actionPrimary: {
    flex: 1,
    minHeight: 48,
    borderRadius: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    paddingHorizontal: 10,
  },
  actionPrimaryText: {
    color: '#FFFFFF',
    fontSize: 12,
    fontWeight: '700',
  },
  actionSecondary: {
    flex: 1,
    minHeight: 48,
    borderRadius: 16,
    borderWidth: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    paddingHorizontal: 10,
  },
  actionSecondaryText: {
    fontSize: 12,
    fontWeight: '700',
  },
});
