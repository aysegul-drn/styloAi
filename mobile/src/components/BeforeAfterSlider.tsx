import React, { useMemo, useRef, useState } from 'react';
import { LayoutChangeEvent, PanResponder, StyleSheet, Text, View } from 'react-native';
import { ThemeColors } from '../theme/colors';
import { GarmentPlacement, Product } from '../types/stylo';
import { SliderHandleIcon, StarIcon, VtonStudioFigure } from './SvgIllustrations';

export type CabinInteractionMode = 'compare' | 'align';

interface BeforeAfterSliderProps {
  product: Product;
  colors: ThemeColors;
  sliderPct: number;
  onChangePct: (pct: number) => void;
  userPhotoUri?: string | null;
  aiResultUri?: string | null;
  mode?: CabinInteractionMode;
  placement?: GarmentPlacement;
  onChangePlacement?: (next: GarmentPlacement) => void;
  onDragActiveChange?: (active: boolean) => void;
  canvasHeight?: number;
}

const DEFAULT_PLACEMENT: GarmentPlacement = {
  dxPct: 0,
  dyPct: 0,
  scale: 1,
};

function clamp(val: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, val));
}

function getTouchDistance(touches: readonly { pageX: number; pageY: number }[]): number {
  if (touches.length < 2) return 0;
  const dx = touches[0].pageX - touches[1].pageX;
  const dy = touches[0].pageY - touches[1].pageY;
  return Math.hypot(dx, dy);
}

export function BeforeAfterSlider({
  product,
  colors,
  sliderPct,
  onChangePct,
  userPhotoUri,
  aiResultUri,
  mode = 'compare',
  placement = DEFAULT_PLACEMENT,
  onChangePlacement,
  onDragActiveChange,
  canvasHeight = 420,
}: BeforeAfterSliderProps) {
  const [boxWidth, setBoxWidth] = useState<number>(340);
  const widthRef = useRef<number>(340);
  const heightRef = useRef<number>(canvasHeight);
  heightRef.current = canvasHeight;

  const startPctRef = useRef<number>(sliderPct);
  const startPlacementRef = useRef<GarmentPlacement>(placement);
  const initialPinchDistRef = useRef<number>(0);

  const placementRef = useRef<GarmentPlacement>(placement);
  placementRef.current = placement;

  const sliderPctRef = useRef<number>(sliderPct);
  sliderPctRef.current = sliderPct;

  const handleLayout = (e: LayoutChangeEvent) => {
    const w = e.nativeEvent.layout.width;
    if (w > 0) {
      widthRef.current = w;
      setBoxWidth(w);
    }
  };

  const clampPct = (val: number) => clamp(val, 6, 94);

  const panResponder = useMemo(
    () =>
      PanResponder.create({
        onStartShouldSetPanResponder: () => true,
        onMoveShouldSetPanResponder: () => true,
        onPanResponderTerminationRequest: () => false,
        onPanResponderGrant: (evt) => {
          onDragActiveChange?.(true);
          if (mode === 'align') {
            startPlacementRef.current = { ...placementRef.current };
            const touches = evt.nativeEvent.touches || [];
            initialPinchDistRef.current = touches.length >= 2 ? getTouchDistance(touches) : 0;
            return;
          }

          const touchX = evt.nativeEvent.locationX;
          if (typeof touchX === 'number' && widthRef.current > 0) {
            const next = clampPct((touchX / widthRef.current) * 100);
            startPctRef.current = next;
            onChangePct(next);
          } else {
            startPctRef.current = sliderPctRef.current;
          }
        },
        onPanResponderMove: (evt, gestureState) => {
          if (widthRef.current <= 0) return;

          if (mode === 'align') {
            if (!onChangePlacement) return;
            const touches = evt.nativeEvent.touches || [];
            let nextScale = startPlacementRef.current.scale;

            if (touches.length >= 2) {
              const dist = getTouchDistance(touches);
              if (initialPinchDistRef.current > 10 && dist > 0) {
                const ratio = dist / initialPinchDistRef.current;
                nextScale = clamp(startPlacementRef.current.scale * ratio, 0.35, 2.2);
              } else if (dist > 10) {
                initialPinchDistRef.current = dist;
              }
            }

            const deltaXPct = (gestureState.dx / widthRef.current) * 100;
            const deltaYPct = (gestureState.dy / Math.max(1, heightRef.current)) * 100;

            onChangePlacement({
              dxPct: clamp(startPlacementRef.current.dxPct + deltaXPct, -46, 46),
              dyPct: clamp(startPlacementRef.current.dyPct + deltaYPct, -46, 46),
              scale: Number(nextScale.toFixed(3)),
            });
            return;
          }

          const deltaPct = (gestureState.dx / widthRef.current) * 100;
          onChangePct(clampPct(startPctRef.current + deltaPct));
        },
        onPanResponderRelease: () => {
          onDragActiveChange?.(false);
        },
        onPanResponderTerminate: () => {
          onDragActiveChange?.(false);
        },
      }),
    [mode, onChangePct, onChangePlacement, onDragActiveChange]
  );

  const isAlignMode = mode === 'align';
  const effectivePct = isAlignMode ? 100 : sliderPct;
  const clipWidth = (boxWidth * effectivePct) / 100;

  return (
    <View
      style={[styles.container, { height: canvasHeight }]}
      onLayout={handleLayout}
      {...panResponder.panHandlers}
      accessible
      accessibilityRole="adjustable"
      accessibilityLabel={
        isAlignMode
          ? 'Kıyafeti fotoğraf üzerinde sürükleyerek ve iki parmakla yakınlaştırarak hizala'
          : 'Önce ve Sonra Sanal Giydirme Karşılaştırma Kaydırıcısı'
      }
    >
      {/* Base Layer: Original Photo (Önce) */}
      <View style={StyleSheet.absoluteFill} pointerEvents="none">
        <VtonStudioFigure
          product={product}
          isAfter={false}
          colors={colors}
          width={boxWidth}
          height={canvasHeight}
          userPhotoUri={userPhotoUri}
          placement={placement}
        />
      </View>

      {/* Clipped Top Layer: VTON Result (Sonra) */}
      <View
        style={[styles.afterClipLayer, { width: clipWidth, height: canvasHeight }]}
        pointerEvents="none"
      >
        <VtonStudioFigure
          product={product}
          isAfter
          colors={colors}
          width={boxWidth}
          height={canvasHeight}
          userPhotoUri={userPhotoUri}
          aiResultUri={isAlignMode ? null : aiResultUri}
          placement={placement}
          showAlignOutline={isAlignMode}
        />
      </View>

      {/* Top Labels */}
      <View style={[styles.badgeTop, styles.badgeLeft]} pointerEvents="none">
        <Text style={styles.badgeText}>
          {isAlignMode ? 'Hizalama Modu (Sürükle / İki Parmakla Boyutla)' : 'Sanal Giydirme'}
        </Text>
      </View>
      {!isAlignMode && (
        <View style={[styles.badgeTop, styles.badgeRight]} pointerEvents="none">
          <Text style={styles.badgeText}>Orijinal Fotoğraf</Text>
        </View>
      )}

      {/* Bottom AI Watermark Badge */}
      <View style={styles.watermarkBadge} pointerEvents="none">
        <StarIcon size={12} color="#FFFFFF" />
        <Text style={styles.watermarkText}>
          {aiResultUri && !isAlignMode
            ? 'StyloAI ✨ Gerçek AI Sanal Giydirme'
            : product.screenshotUri || product.imageUri
            ? 'StyloAI · Manuel Kırpma & Önizleme'
            : 'StyloAI — Yapay Zekâ ile Oluşturuldu'}
        </Text>
      </View>

      {/* Divider Line & Draggable Handle (only in Compare Mode) */}
      {!isAlignMode && (
        <>
          <View style={[styles.divider, { left: clipWidth - 1 }]} pointerEvents="none" />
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
        </>
      )}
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
    backgroundColor: 'rgba(0, 0, 0, 0.58)',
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
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
  },
  watermarkText: {
    color: 'rgba(255, 255, 255, 0.94)',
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
