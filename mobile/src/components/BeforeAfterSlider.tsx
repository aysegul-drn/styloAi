import React, { useMemo, useRef, useState } from 'react';
import { LayoutChangeEvent, PanResponder, StyleSheet, Text, View } from 'react-native';
import { ThemeColors } from '../theme/colors';
import { Product } from '../types/stylo';
import { SliderHandleIcon, StarIcon, VtonStudioFigure } from './SvgIllustrations';

interface BeforeAfterSliderProps {
  product: Product;
  colors: ThemeColors;
  sliderPct: number;
  onChangePct: (pct: number) => void;
  userPhotoUri?: string | null;
}

export function BeforeAfterSlider({
  product,
  colors,
  sliderPct,
  onChangePct,
  userPhotoUri,
}: BeforeAfterSliderProps) {
  const [boxWidth, setBoxWidth] = useState<number>(340);
  const boxHeight = 320;
  const widthRef = useRef<number>(340);
  const startPctRef = useRef<number>(sliderPct);

  const handleLayout = (e: LayoutChangeEvent) => {
    const w = e.nativeEvent.layout.width;
    if (w > 0) {
      widthRef.current = w;
      setBoxWidth(w);
    }
  };

  const clampPct = (val: number) => Math.max(6, Math.min(94, val));

  const panResponder = useMemo(
    () =>
      PanResponder.create({
        onStartShouldSetPanResponder: () => true,
        onMoveShouldSetPanResponder: () => true,
        onPanResponderTerminationRequest: () => false,
        onPanResponderGrant: (evt) => {
          const touchX = evt.nativeEvent.locationX;
          if (typeof touchX === 'number' && widthRef.current > 0) {
            const next = clampPct((touchX / widthRef.current) * 100);
            startPctRef.current = next;
            onChangePct(next);
          } else {
            startPctRef.current = sliderPct;
          }
        },
        onPanResponderMove: (_evt, gestureState) => {
          if (widthRef.current <= 0) return;
          const deltaPct = (gestureState.dx / widthRef.current) * 100;
          onChangePct(clampPct(startPctRef.current + deltaPct));
        },
      }),
    [onChangePct, sliderPct]
  );

  const clipWidth = (boxWidth * sliderPct) / 100;

  return (
    <View
      style={[styles.container, { height: boxHeight }]}
      onLayout={handleLayout}
      {...panResponder.panHandlers}
      accessible
      accessibilityRole="adjustable"
      accessibilityLabel="Önce ve Sonra Sanal Giydirme Karşılaştırma Kaydırıcısı"
    >
      {/* Base Layer: Original Photo (Önce) */}
      <View style={StyleSheet.absoluteFill} pointerEvents="none">
        <VtonStudioFigure
          product={product}
          isAfter={false}
          colors={colors}
          width={boxWidth}
          height={boxHeight}
          userPhotoUri={userPhotoUri}
        />
      </View>

      {/* Clipped Top Layer: VTON Result (Sonra) */}
      <View
        style={[styles.afterClipLayer, { width: clipWidth, height: boxHeight }]}
        pointerEvents="none"
      >
        <VtonStudioFigure
          product={product}
          isAfter
          colors={colors}
          width={boxWidth}
          height={boxHeight}
          userPhotoUri={userPhotoUri}
        />
      </View>

      {/* Top Labels */}
      <View style={[styles.badgeTop, styles.badgeLeft]} pointerEvents="none">
        <Text style={styles.badgeText}>Sanal Giydirme</Text>
      </View>
      <View style={[styles.badgeTop, styles.badgeRight]} pointerEvents="none">
        <Text style={styles.badgeText}>Orijinal Fotoğraf</Text>
      </View>

      {/* Bottom AI Watermark Badge */}
      <View style={styles.watermarkBadge} pointerEvents="none">
        <StarIcon size={12} color="#FFFFFF" />
        <Text style={styles.watermarkText}>StyloAI — Yapay Zekâ ile Oluşturuldu</Text>
      </View>

      {/* Divider Line */}
      <View style={[styles.divider, { left: clipWidth - 1 }]} pointerEvents="none" />

      {/* Draggable Handle */}
      <View
        style={[
          styles.handle,
          {
            left: clipWidth - 22,
            backgroundColor: colors.primary,
          },
        ]}
        pointerEvents="none"
      >
        <SliderHandleIcon size={18} color="#FFFFFF" />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    width: '100%',
    position: 'relative',
    overflow: 'hidden',
  },
  afterClipLayer: {
    position: 'absolute',
    left: 0,
    top: 0,
    overflow: 'hidden',
  },
  badgeTop: {
    position: 'absolute',
    top: 12,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
    backgroundColor: 'rgba(0, 0, 0, 0.55)',
  },
  badgeLeft: {
    left: 12,
  },
  badgeRight: {
    right: 12,
    backgroundColor: 'rgba(0, 0, 0, 0.45)',
  },
  badgeText: {
    color: '#FFFFFF',
    fontSize: 10,
    fontWeight: '700',
  },
  watermarkBadge: {
    position: 'absolute',
    bottom: 12,
    left: 12,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: 10,
    backgroundColor: 'rgba(0, 0, 0, 0.48)',
  },
  watermarkText: {
    color: 'rgba(255, 255, 255, 0.92)',
    fontSize: 10,
    fontWeight: '600',
  },
  divider: {
    position: 'absolute',
    top: 0,
    bottom: 0,
    width: 2,
    backgroundColor: '#FFFFFF',
  },
  handle: {
    position: 'absolute',
    top: '50%',
    marginTop: -22,
    width: 44,
    height: 44,
    borderRadius: 22,
    borderWidth: 3,
    borderColor: '#FFFFFF',
    alignItems: 'center',
    justifyContent: 'center',
    elevation: 6,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.3,
    shadowRadius: 6,
  },
});
