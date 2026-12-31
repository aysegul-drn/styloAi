import React, { useEffect, useState } from 'react';
import {
  Image,
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { ThemeColors } from '../theme/colors';
import { GarmentPlacement, Product } from '../types/stylo';

interface GarmentCropModalProps {
  visible: boolean;
  colors: ThemeColors;
  product: Product;
  placement: GarmentPlacement;
  onSave: (crop: Pick<GarmentPlacement, 'cropTopPct' | 'cropBottomPct' | 'cropLeftPct' | 'cropRightPct'>) => void;
  onClose: () => void;
}

const clampCrop = (val: number) => Math.max(0, Math.min(44, Math.round(val)));

export function GarmentCropModal({
  visible,
  colors,
  product,
  placement,
  onSave,
  onClose,
}: GarmentCropModalProps) {
  const [top, setTop] = useState(placement.cropTopPct ?? 0);
  const [bottom, setBottom] = useState(placement.cropBottomPct ?? 0);
  const [left, setLeft] = useState(placement.cropLeftPct ?? 0);
  const [right, setRight] = useState(placement.cropRightPct ?? 0);

  useEffect(() => {
    if (visible) {
      setTop(placement.cropTopPct ?? 0);
      setBottom(placement.cropBottomPct ?? 0);
      setLeft(placement.cropLeftPct ?? 0);
      setRight(placement.cropRightPct ?? 0);
    }
  }, [visible, placement.cropTopPct, placement.cropBottomPct, placement.cropLeftPct, placement.cropRightPct]);

  const imgUri = product.screenshotUri || product.imageUri;
  const visibleW = Math.max(12, 100 - left - right);
  const visibleH = Math.max(12, 100 - top - bottom);

  const adjust = (
    setter: React.Dispatch<React.SetStateAction<number>>,
    current: number,
    delta: number,
    opposite: number
  ) => {
    const next = clampCrop(current + delta);
    if (next + opposite <= 82) {
      setter(next);
    }
  };

  const applyPreset = (t: number, b: number, l: number, r: number) => {
    setTop(t);
    setBottom(b);
    setLeft(l);
    setRight(r);
  };

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View
          style={[
            styles.sheet,
            {
              backgroundColor: colors.bgSurface,
              borderColor: colors.borderSubtle,
            },
          ]}
        >
          <View style={styles.header}>
            <View style={{ flex: 1 }}>
              <Text style={[styles.title, { color: colors.textPrimary }]}>
                Sadece Kıyafeti Kırp
              </Text>
              <Text style={[styles.subtitle, { color: colors.textMuted }]}>
                Modelin başını, arka planı ve ekran çubuklarını kırparak yalnızca kıyafeti bırak
              </Text>
            </View>
            <Pressable
              onPress={onClose}
              style={[styles.closePill, { backgroundColor: colors.bgSurfaceAlt }]}
            >
              <Text style={[styles.closeText, { color: colors.textSecondary }]}>Kapat</Text>
            </Pressable>
          </View>

          <ScrollView contentContainerStyle={{ gap: 14 }} showsVerticalScrollIndicator={false}>
            {/* Crop Preview Frame */}
            <View style={[styles.previewOuter, { backgroundColor: colors.bgSurfaceAlt }]}>
              {imgUri ? (
                <View style={styles.imageStage}>
                  <Image
                    source={{ uri: imgUri }}
                    style={StyleSheet.absoluteFill}
                    resizeMode="contain"
                  />
                  {/* Dimmed excluded regions */}
                  <View style={[styles.mask, { top: 0, left: 0, right: 0, height: `${top}%` }]} />
                  <View style={[styles.mask, { bottom: 0, left: 0, right: 0, height: `${bottom}%` }]} />
                  <View
                    style={[
                      styles.mask,
                      { top: `${top}%`, bottom: `${bottom}%`, left: 0, width: `${left}%` },
                    ]}
                  />
                  <View
                    style={[
                      styles.mask,
                      { top: `${top}%`, bottom: `${bottom}%`, right: 0, width: `${right}%` },
                    ]}
                  />
                  {/* Active garment window border */}
                  <View
                    pointerEvents="none"
                    style={[
                      styles.activeBorder,
                      {
                        top: `${top}%`,
                        left: `${left}%`,
                        width: `${visibleW}%`,
                        height: `${visibleH}%`,
                        borderColor: colors.primary,
                      },
                    ]}
                  />
                </View>
              ) : (
                <Text style={{ fontSize: 12, color: colors.textMuted, textAlign: 'center', padding: 24 }}>
                  Kırpmak için önce bir ürün fotoğrafı veya ekran görüntüsü ekleyin.
                </Text>
              )}
            </View>

            {/* Quick Presets */}
            <View style={styles.presetsRow}>
              <Pressable
                onPress={() => applyPreset(22, 34, 18, 18)}
                style={[styles.presetBtn, { backgroundColor: colors.bgSurfaceAlt }]}
              >
                <Text style={[styles.presetText, { color: colors.textPrimary }]}>Üst Giyim</Text>
              </Pressable>
              <Pressable
                onPress={() => applyPreset(40, 8, 22, 22)}
                style={[styles.presetBtn, { backgroundColor: colors.bgSurfaceAlt }]}
              >
                <Text style={[styles.presetText, { color: colors.textPrimary }]}>Pantolon</Text>
              </Pressable>
              <Pressable
                onPress={() => applyPreset(16, 12, 20, 20)}
                style={[styles.presetBtn, { backgroundColor: colors.bgSurfaceAlt }]}
              >
                <Text style={[styles.presetText, { color: colors.textPrimary }]}>Elbise</Text>
              </Pressable>
              <Pressable
                onPress={() => applyPreset(0, 0, 0, 0)}
                style={[styles.presetBtn, { backgroundColor: colors.secondarySoft }]}
              >
                <Text style={[styles.presetText, { color: colors.secondaryOnSoft }]}>Tam</Text>
              </Pressable>
            </View>

            {/* Edge Trim Controls */}
            <View style={styles.controlsGrid}>
              {[
                { label: 'Üstten', val: top, onMinus: () => adjust(setTop, top, -4, bottom), onPlus: () => adjust(setTop, top, 4, bottom) },
                { label: 'Alttan', val: bottom, onMinus: () => adjust(setBottom, bottom, -4, top), onPlus: () => adjust(setBottom, bottom, 4, top) },
                { label: 'Soldan', val: left, onMinus: () => adjust(setLeft, left, -4, right), onPlus: () => adjust(setLeft, left, 4, right) },
                { label: 'Sağdan', val: right, onMinus: () => adjust(setRight, right, -4, left), onPlus: () => adjust(setRight, right, 4, left) },
              ].map((ctrl) => (
                <View
                  key={ctrl.label}
                  style={[
                    styles.ctrlCard,
                    { backgroundColor: colors.bgSurfaceAlt, borderColor: colors.borderSubtle },
                  ]}
                >
                  <Text style={[styles.ctrlLabel, { color: colors.textSecondary }]}>
                    {ctrl.label}: %{ctrl.val}
                  </Text>
                  <View style={styles.ctrlBtns}>
                    <Pressable
                      onPress={ctrl.onMinus}
                      style={[styles.stepBtn, { backgroundColor: colors.bgSurface }]}
                    >
                      <Text style={[styles.stepText, { color: colors.textPrimary }]}>−</Text>
                    </Pressable>
                    <Pressable
                      onPress={ctrl.onPlus}
                      style={[styles.stepBtn, { backgroundColor: colors.primarySoft }]}
                    >
                      <Text style={[styles.stepText, { color: colors.primaryOnSoft }]}>+</Text>
                    </Pressable>
                  </View>
                </View>
              ))}
            </View>

            <Pressable
              onPress={() => {
                onSave({
                  cropTopPct: top,
                  cropBottomPct: bottom,
                  cropLeftPct: left,
                  cropRightPct: right,
                });
                onClose();
              }}
              style={[styles.saveBtn, { backgroundColor: colors.primary }]}
            >
              <Text style={styles.saveBtnText}>Kırpmayı Uygula ve Üzerimde Göster</Text>
            </Pressable>
          </ScrollView>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: 'rgba(10, 15, 12, 0.85)',
    justifyContent: 'flex-end',
  },
  sheet: {
    maxHeight: '92%',
    borderTopLeftRadius: 28,
    borderTopRightRadius: 28,
    padding: 18,
    borderWidth: 1,
    gap: 12,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  title: {
    fontSize: 16,
    fontWeight: '800',
  },
  subtitle: {
    fontSize: 11,
    marginTop: 2,
    lineHeight: 15,
  },
  closePill: {
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: 999,
  },
  closeText: {
    fontSize: 12,
    fontWeight: '700',
  },
  previewOuter: {
    height: 290,
    borderRadius: 20,
    overflow: 'hidden',
    alignItems: 'center',
    justifyContent: 'center',
  },
  imageStage: {
    width: '100%',
    height: '100%',
    position: 'relative',
  },
  mask: {
    position: 'absolute',
    backgroundColor: 'rgba(0, 0, 0, 0.58)',
  },
  activeBorder: {
    position: 'absolute',
    borderWidth: 2,
    borderStyle: 'dashed',
    borderRadius: 8,
  },
  presetsRow: {
    flexDirection: 'row',
    gap: 8,
  },
  presetBtn: {
    flex: 1,
    minHeight: 38,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  presetText: {
    fontSize: 11,
    fontWeight: '700',
  },
  controlsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    rowGap: 8,
  },
  ctrlCard: {
    width: '48.5%',
    borderRadius: 14,
    padding: 10,
    borderWidth: 1,
    gap: 6,
  },
  ctrlLabel: {
    fontSize: 11,
    fontWeight: '700',
  },
  ctrlBtns: {
    flexDirection: 'row',
    gap: 8,
  },
  stepBtn: {
    flex: 1,
    minHeight: 36,
    borderRadius: 10,
    alignItems: 'center',
    justifyContent: 'center',
  },
  stepText: {
    fontSize: 16,
    fontWeight: '800',
  },
  saveBtn: {
    minHeight: 48,
    borderRadius: 16,
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 2,
  },
  saveBtnText: {
    color: '#FFFFFF',
    fontSize: 13,
    fontWeight: '700',
  },
});
