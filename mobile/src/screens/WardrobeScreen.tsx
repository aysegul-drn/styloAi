import React, { useState } from 'react';
import { Modal, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { GarmentIllustration } from '../components/SvgIllustrations';
import { getAdjustedScore, getRecommendedSizeForProfile } from '../engine/fitEngine';
import { ThemeColors } from '../theme/colors';
import { BodyProfile, Product, WardrobeCategory, WardrobeSubTab } from '../types/stylo';

interface WardrobeScreenProps {
  colors: ThemeColors;
  products: Product[];
  savedIds: string[];
  profile: BodyProfile;
  subTab: WardrobeSubTab;
  onChangeSubTab: (tab: WardrobeSubTab) => void;
  category: WardrobeCategory;
  onChangeCategory: (cat: WardrobeCategory) => void;
  compareA: string;
  compareB: string;
  onUpdateCompare: (slot: 'A' | 'B', productId: string) => void;
  onOpenReport: (productId: string) => void;
}

const CATEGORIES: WardrobeCategory[] = [
  'Tümü',
  'Üst Giyim',
  'Alt Giyim',
  'Dış Giyim',
  'Elbise',
];

export function WardrobeScreen({
  colors,
  products,
  savedIds,
  profile,
  subTab,
  onChangeSubTab,
  category,
  onChangeCategory,
  compareA,
  compareB,
  onUpdateCompare,
  onOpenReport,
}: WardrobeScreenProps) {
  const [pickerSlot, setPickerSlot] = useState<'A' | 'B' | null>(null);

  const savedProducts = products.filter((p) => savedIds.includes(p.id));
  const filtered =
    category === 'Tümü'
      ? savedProducts
      : savedProducts.filter((p) => p.category === category);

  const prodA = products.find((p) => p.id === compareA) || products[0];
  const prodB = products.find((p) => p.id === compareB) || products[1] || products[0];
  const recA = getRecommendedSizeForProfile(prodA, profile);
  const recB = getRecommendedSizeForProfile(prodB, profile);
  const scoreA = getAdjustedScore(prodA, recA, profile);
  const scoreB = getAdjustedScore(prodB, recB, profile);

  return (
    <View style={styles.screenWrap}>
      {/* Sub-Tabs */}
      <View style={[styles.subTabBar, { backgroundColor: colors.bgSurfaceAlt }]}>
        <Pressable
          onPress={() => onChangeSubTab('items')}
          style={[
            styles.subTabBtn,
            subTab === 'items' && { backgroundColor: colors.primary },
          ]}
        >
          <Text
            style={[
              styles.subTabText,
              { color: subTab === 'items' ? '#FFFFFF' : colors.textSecondary },
            ]}
          >
            Parçalarım & Kombinler
          </Text>
        </Pressable>
        <Pressable
          onPress={() => onChangeSubTab('compare')}
          style={[
            styles.subTabBtn,
            subTab === 'compare' && { backgroundColor: colors.primary },
          ]}
        >
          <Text
            style={[
              styles.subTabText,
              { color: subTab === 'compare' ? '#FFFFFF' : colors.textSecondary },
            ]}
          >
            Yan Yana Kıyasla
          </Text>
        </Pressable>
      </View>

      {subTab === 'items' ? (
        <>
          {/* Category Filter Chips */}
          <ScrollView
            horizontal
            showsHorizontalScrollIndicator={false}
            contentContainerStyle={styles.catChipsRow}
          >
            {CATEGORIES.map((cat) => {
              const active = category === cat;
              return (
                <Pressable
                  key={cat}
                  onPress={() => onChangeCategory(cat)}
                  style={[
                    styles.catChip,
                    active
                      ? { backgroundColor: colors.primarySoft, borderColor: colors.primarySoft }
                      : { backgroundColor: colors.bgSurface, borderColor: colors.borderSubtle },
                  ]}
                >
                  <Text
                    style={[
                      styles.catChipText,
                      { color: active ? colors.primaryOnSoft : colors.textSecondary },
                    ]}
                  >
                    {cat}
                  </Text>
                </Pressable>
              );
            })}
          </ScrollView>

          {/* Saved Garments 2-Column Grid */}
          {filtered.length === 0 ? (
            <View
              style={[
                styles.emptyCard,
                {
                  backgroundColor: colors.bgSurface,
                  borderColor: colors.borderSubtle,
                },
              ]}
            >
              <Text style={[styles.emptyText, { color: colors.textMuted }]}>
                Bu kategoride kayıtlı parça bulunmuyor.
              </Text>
            </View>
          ) : (
            <View style={styles.gridWrap}>
              {filtered.map((p) => {
                const rec = getRecommendedSizeForProfile(p, profile);
                const sc = getAdjustedScore(p, rec, profile);
                return (
                  <View
                    key={p.id}
                    style={[
                      styles.gridCard,
                      {
                        backgroundColor: colors.bgSurface,
                        borderColor: colors.borderSubtle,
                      },
                    ]}
                  >
                    <View>
                      <View style={styles.gridIllusWrap}>
                        <GarmentIllustration product={p} width={80} height={96} />
                      </View>
                      <View
                        style={[
                          styles.categoryBadge,
                          { backgroundColor: colors.secondarySoft },
                        ]}
                      >
                        <Text
                          style={[
                            styles.categoryBadgeText,
                            { color: colors.secondaryOnSoft },
                          ]}
                        >
                          {p.category}
                        </Text>
                      </View>
                      <Text
                        numberOfLines={2}
                        style={[styles.gridTitle, { color: colors.textPrimary }]}
                      >
                        {p.name}
                      </Text>
                      <Text style={[styles.gridMeta, { color: colors.textMuted }]}>
                        Önerilen: {rec} · %{sc}
                      </Text>
                    </View>

                    <Pressable
                      onPress={() => onOpenReport(p.id)}
                      style={({ pressed }) => [
                        styles.openReportBtn,
                        {
                          backgroundColor: colors.bgSurfaceAlt,
                          transform: [{ scale: pressed ? 0.96 : 1 }],
                        },
                      ]}
                    >
                      <Text style={[styles.openReportText, { color: colors.textPrimary }]}>
                        Raporu Aç
                      </Text>
                    </Pressable>
                  </View>
                );
              })}
            </View>
          )}
        </>
      ) : (
        /* Side-by-Side Comparison View */
        <View
          style={[
            styles.compareCard,
            {
              backgroundColor: colors.bgSurface,
              borderColor: colors.borderSubtle,
            },
          ]}
        >
          <View style={styles.selectorRow}>
            <View style={styles.selectorCol}>
              <Text style={[styles.selectorLabel, { color: colors.textMuted }]}>1. ÜRÜN</Text>
              <Pressable
                onPress={() => setPickerSlot('A')}
                style={[
                  styles.selectorBox,
                  {
                    backgroundColor: colors.bgSurfaceAlt,
                    borderColor: colors.borderSubtle,
                  },
                ]}
              >
                <Text
                  numberOfLines={1}
                  style={[styles.selectorValue, { color: colors.textPrimary }]}
                >
                  {prodA.name}
                </Text>
                <Text style={{ color: colors.textMuted, fontSize: 10 }}>▼</Text>
              </Pressable>
            </View>

            <View style={styles.selectorCol}>
              <Text style={[styles.selectorLabel, { color: colors.textMuted }]}>2. ÜRÜN</Text>
              <Pressable
                onPress={() => setPickerSlot('B')}
                style={[
                  styles.selectorBox,
                  {
                    backgroundColor: colors.bgSurfaceAlt,
                    borderColor: colors.borderSubtle,
                  },
                ]}
              >
                <Text
                  numberOfLines={1}
                  style={[styles.selectorValue, { color: colors.textPrimary }]}
                >
                  {prodB.name}
                </Text>
                <Text style={{ color: colors.textMuted, fontSize: 10 }}>▼</Text>
              </Pressable>
            </View>
          </View>

          {/* Visual Thumbnails */}
          <View style={styles.thumbsRow}>
            <Pressable
              onPress={() => onOpenReport(prodA.id)}
              style={[styles.thumbBox, { backgroundColor: colors.bgSurfaceAlt }]}
            >
              <GarmentIllustration product={prodA} width={64} height={80} />
              <Text
                numberOfLines={1}
                style={[styles.thumbTitle, { color: colors.textPrimary }]}
              >
                {prodA.name}
              </Text>
            </Pressable>

            <Pressable
              onPress={() => onOpenReport(prodB.id)}
              style={[styles.thumbBox, { backgroundColor: colors.bgSurfaceAlt }]}
            >
              <GarmentIllustration product={prodB} width={64} height={80} />
              <Text
                numberOfLines={1}
                style={[styles.thumbTitle, { color: colors.textPrimary }]}
              >
                {prodB.name}
              </Text>
            </Pressable>
          </View>

          {/* Comparison Matrix */}
          <View>
            {[
              {
                label: 'Uyum Skoru',
                valA: `%${scoreA}`,
                valB: `%${scoreB}`,
                highlight: true,
              },
              {
                label: 'Önerilen Beden',
                valA: `${recA} Beden`,
                valB: `${recB} Beden`,
                bold: true,
              },
              {
                label: 'Esneklik',
                valA: prodA.stretch,
                valB: prodB.stretch,
              },
              {
                label: 'Kalıp',
                valA: prodA.fitType,
                valB: prodB.fitType,
              },
              {
                label: 'Kombin',
                valA: prodA.combinability,
                valB: prodB.combinability,
              },
              {
                label: 'Fiyat',
                valA: prodA.price,
                valB: prodB.price,
              },
            ].map((row, idx) => (
              <View
                key={row.label}
                style={[
                  styles.matrixRow,
                  idx > 0 && { borderTopWidth: 1, borderTopColor: colors.borderSubtle },
                ]}
              >
                <Text style={[styles.matrixLabel, { color: colors.textMuted }]}>
                  {row.label}
                </Text>
                <Text
                  style={[
                    styles.matrixCell,
                    {
                      color: row.highlight ? colors.primary : colors.textPrimary,
                      fontWeight: row.highlight || row.bold ? '700' : '500',
                    },
                  ]}
                >
                  {row.valA}
                </Text>
                <Text
                  style={[
                    styles.matrixCell,
                    {
                      color: row.highlight ? colors.primary : colors.textPrimary,
                      fontWeight: row.highlight || row.bold ? '700' : '500',
                    },
                  ]}
                >
                  {row.valB}
                </Text>
              </View>
            ))}
          </View>
        </View>
      )}

      {/* Product Selector Modal for Side-by-Side Comparison */}
      <Modal
        visible={pickerSlot !== null}
        transparent
        animationType="fade"
        onRequestClose={() => setPickerSlot(null)}
      >
        <Pressable style={styles.modalBackdrop} onPress={() => setPickerSlot(null)}>
          <View
            style={[
              styles.modalBox,
              {
                backgroundColor: colors.bgSurface,
                borderColor: colors.borderSubtle,
              },
            ]}
          >
            <Text style={[styles.modalTitle, { color: colors.textPrimary }]}>
              {pickerSlot === 'A' ? '1. Ürünü Seç' : '2. Ürünü Seç'}
            </Text>
            <View style={styles.modalList}>
              {products.map((item) => {
                const selected =
                  (pickerSlot === 'A' && item.id === compareA) ||
                  (pickerSlot === 'B' && item.id === compareB);
                return (
                  <Pressable
                    key={item.id}
                    onPress={() => {
                      if (pickerSlot) onUpdateCompare(pickerSlot, item.id);
                      setPickerSlot(null);
                    }}
                    style={[
                      styles.modalOption,
                      {
                        backgroundColor: selected
                          ? colors.primarySoft
                          : colors.bgSurfaceAlt,
                        borderColor: selected ? colors.primary : colors.borderSubtle,
                      },
                    ]}
                  >
                    <Text
                      style={[
                        styles.modalOptionText,
                        {
                          color: selected ? colors.primaryOnSoft : colors.textPrimary,
                        },
                      ]}
                    >
                      {item.name} ({item.marketplace})
                    </Text>
                  </Pressable>
                );
              })}
            </View>
          </View>
        </Pressable>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  screenWrap: {
    gap: 16,
  },
  subTabBar: {
    flexDirection: 'row',
    gap: 6,
    padding: 4,
    borderRadius: 16,
  },
  subTabBtn: {
    flex: 1,
    minHeight: 44,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  subTabText: {
    fontSize: 12,
    fontWeight: '700',
  },
  catChipsRow: {
    gap: 8,
    paddingBottom: 2,
  },
  catChip: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 999,
    borderWidth: 1,
  },
  catChipText: {
    fontSize: 12,
    fontWeight: '600',
  },
  emptyCard: {
    borderRadius: 24,
    padding: 24,
    borderWidth: 1,
    alignItems: 'center',
  },
  emptyText: {
    fontSize: 12,
    fontWeight: '500',
  },
  gridWrap: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    rowGap: 12,
  },
  gridCard: {
    width: '48.2%',
    borderRadius: 18,
    padding: 12,
    borderWidth: 1,
    justifyContent: 'space-between',
  },
  gridIllusWrap: {
    alignItems: 'center',
    marginBottom: 8,
  },
  categoryBadge: {
    alignSelf: 'flex-start',
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
  },
  categoryBadgeText: {
    fontSize: 10,
    fontWeight: '700',
  },
  gridTitle: {
    fontSize: 12,
    fontWeight: '700',
    marginTop: 6,
    lineHeight: 17,
  },
  gridMeta: {
    fontSize: 11,
    marginTop: 3,
  },
  openReportBtn: {
    marginTop: 12,
    minHeight: 38,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  openReportText: {
    fontSize: 11,
    fontWeight: '700',
  },
  compareCard: {
    borderRadius: 24,
    padding: 16,
    borderWidth: 1,
    gap: 16,
  },
  selectorRow: {
    flexDirection: 'row',
    gap: 10,
  },
  selectorCol: {
    flex: 1,
    gap: 4,
  },
  selectorLabel: {
    fontSize: 10,
    fontWeight: '700',
  },
  selectorBox: {
    minHeight: 44,
    borderRadius: 12,
    borderWidth: 1,
    paddingHorizontal: 10,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 6,
  },
  selectorValue: {
    flex: 1,
    fontSize: 12,
    fontWeight: '600',
  },
  thumbsRow: {
    flexDirection: 'row',
    gap: 12,
  },
  thumbBox: {
    flex: 1,
    borderRadius: 16,
    padding: 10,
    alignItems: 'center',
  },
  thumbTitle: {
    fontSize: 12,
    fontWeight: '700',
    marginTop: 6,
  },
  matrixRow: {
    paddingVertical: 10,
    flexDirection: 'row',
    alignItems: 'center',
  },
  matrixLabel: {
    flex: 1,
    fontSize: 12,
    fontWeight: '500',
  },
  matrixCell: {
    flex: 1,
    fontSize: 12,
    textAlign: 'center',
  },
  modalBackdrop: {
    flex: 1,
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 20,
  },
  modalBox: {
    width: '100%',
    maxWidth: 340,
    borderRadius: 24,
    padding: 18,
    borderWidth: 1,
    gap: 12,
  },
  modalTitle: {
    fontSize: 15,
    fontWeight: '700',
  },
  modalList: {
    gap: 8,
  },
  modalOption: {
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 14,
    borderWidth: 1,
  },
  modalOptionText: {
    fontSize: 12,
    fontWeight: '600',
  },
});
