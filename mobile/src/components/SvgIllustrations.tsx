import React from 'react';
import { Image, StyleSheet, View } from 'react-native';
import Svg, {
  Circle,
  Defs,
  Ellipse,
  G,
  Line,
  LinearGradient,
  Path,
  Polygon,
  Polyline,
  Rect,
  Stop,
} from 'react-native-svg';
import { ThemeColors } from '../theme/colors';
import { GarmentPlacement, GarmentShape, Product } from '../types/stylo';

export function StyloLogoIcon({ size = 20, color = '#FFFFFF' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Path
        d="M12 3L4 9l8 6 8-6-8-6z"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Path
        d="M4 15l8 6 8-6"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </Svg>
  );
}

export function StarIcon({ size = 16, color = '#1B4332' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Path
        d="M12 2l2.4 7.4H22l-6.2 4.5 2.4 7.4L12 16.8l-6.2 4.5 2.4-7.4L2 9.4h7.6L12 2z"
        stroke={color}
        strokeWidth={2.1}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </Svg>
  );
}

export function MoonIcon({ size = 20, color = '#17211C' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Path
        d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </Svg>
  );
}

export function SunIcon({ size = 20, color = '#F1F5F2' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Circle cx="12" cy="12" r="5" stroke={color} strokeWidth={2} />
      <Line x1="12" y1="1" x2="12" y2="3" stroke={color} strokeWidth={2} strokeLinecap="round" />
      <Line x1="12" y1="21" x2="12" y2="23" stroke={color} strokeWidth={2} strokeLinecap="round" />
      <Line x1="4.22" y1="4.22" x2="5.64" y2="5.64" stroke={color} strokeWidth={2} strokeLinecap="round" />
      <Line x1="18.36" y1="18.36" x2="19.78" y2="19.78" stroke={color} strokeWidth={2} strokeLinecap="round" />
      <Line x1="1" y1="12" x2="3" y2="12" stroke={color} strokeWidth={2} strokeLinecap="round" />
      <Line x1="21" y1="12" x2="23" y2="12" stroke={color} strokeWidth={2} strokeLinecap="round" />
      <Line x1="4.22" y1="19.78" x2="5.64" y2="18.36" stroke={color} strokeWidth={2} strokeLinecap="round" />
      <Line x1="18.36" y1="5.64" x2="19.78" y2="4.22" stroke={color} strokeWidth={2} strokeLinecap="round" />
    </Svg>
  );
}

export function SearchIcon({ size = 20, color = '#17211C' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Circle cx="11" cy="11" r="8" stroke={color} strokeWidth={2} />
      <Line x1="21" y1="21" x2="16.65" y2="16.65" stroke={color} strokeWidth={2} strokeLinecap="round" />
    </Svg>
  );
}

export function CubeReportIcon({ size = 20, color = '#17211C' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Path
        d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Polyline
        points="3.27 6.96 12 12.01 20.73 6.96"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Line x1="12" y1="22.08" x2="12" y2="12" stroke={color} strokeWidth={2} strokeLinecap="round" />
    </Svg>
  );
}

export function ShirtWardrobeIcon({ size = 20, color = '#17211C' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Path
        d="M20.38 3.46L16 2a4 4 0 0 1-8 0L3.62 3.46a2 2 0 0 0-1.34 2.23l.58 3.47a1 1 0 0 0 .99.84H6v10c0 1.1.9 2 2 2h8a2 2 0 0 0 2-2V10h2.15a1 1 0 0 0 .99-.84l.58-3.47a2 2 0 0 0-1.34-2.23z"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </Svg>
  );
}

export function UserProfileIcon({ size = 20, color = '#17211C' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Path
        d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Circle cx="12" cy="7" r="4" stroke={color} strokeWidth={2} />
    </Svg>
  );
}

export function ShareUploadIcon({ size = 26, color = '#FFFFFF' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Path
        d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"
        stroke={color}
        strokeWidth={1.9}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Polyline
        points="16 6 12 2 8 6"
        stroke={color}
        strokeWidth={1.9}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Line x1="12" y1="2" x2="12" y2="15" stroke={color} strokeWidth={1.9} strokeLinecap="round" />
    </Svg>
  );
}

export function LinkIcon({ size = 16, color = '#6C7770' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Path
        d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Path
        d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </Svg>
  );
}

export function ImageIcon({ size = 20, color = '#1B4332' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Rect x="3" y="3" width="18" height="18" rx="2" ry="2" stroke={color} strokeWidth={2} />
      <Circle cx="8.5" cy="8.5" r="1.5" stroke={color} strokeWidth={2} />
      <Polyline points="21 15 16 10 5 21" stroke={color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" />
    </Svg>
  );
}

export function PulseIcon({ size = 16, color = '#FFFFFF' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Polyline
        points="22 12 18 12 15 21 9 3 6 12 2 12"
        stroke={color}
        strokeWidth={2.2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </Svg>
  );
}

export function CheckIcon({ size = 14, color = '#1B4332' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Polyline points="20 6 9 17 4 12" stroke={color} strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round" />
    </Svg>
  );
}

export function InfoIcon({ size = 16, color = '#543927' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Circle cx="12" cy="12" r="10" stroke={color} strokeWidth={2.2} />
      <Line x1="12" y1="8" x2="12" y2="12" stroke={color} strokeWidth={2.2} strokeLinecap="round" />
      <Line x1="12" y1="16" x2="12.01" y2="16" stroke={color} strokeWidth={2.2} strokeLinecap="round" />
    </Svg>
  );
}

export function ChatBubbleIcon({ size = 14, color = '#1B4332' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Path
        d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"
        stroke={color}
        strokeWidth={2.2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </Svg>
  );
}

export function BookmarkIcon({
  size = 16,
  color = '#17211C',
  filled = false,
}: {
  size?: number;
  color?: string;
  filled?: boolean;
}) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill={filled ? color : 'none'}>
      <Path
        d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </Svg>
  );
}

export function FlagIcon({ size = 14, color = '#4D5952' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Path
        d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Line x1="4" y1="22" x2="4" y2="15" stroke={color} strokeWidth={2} strokeLinecap="round" />
    </Svg>
  );
}

export function PlayIcon({ size = 16, color = '#FFFFFF' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Polygon points="5 3 19 12 5 21 5 3" stroke={color} strokeWidth={2.2} strokeLinejoin="round" />
    </Svg>
  );
}

export function ShoppingBagIcon({ size = 18, color = '#FFFFFF' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Path
        d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Line x1="3" y1="6" x2="21" y2="6" stroke={color} strokeWidth={2} strokeLinecap="round" />
    </Svg>
  );
}

export function LockIcon({ size = 26, color = '#1B4332' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Rect x="3" y="11" width="18" height="11" rx="2" ry="2" stroke={color} strokeWidth={1.9} />
      <Path d="M7 11V7a5 5 0 0 1 10 0v4" stroke={color} strokeWidth={1.9} strokeLinecap="round" />
    </Svg>
  );
}

export function ShieldIcon({ size = 16, color = '#1B4332' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Path
        d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"
        stroke={color}
        strokeWidth={2.2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </Svg>
  );
}

export function TrashIcon({ size = 16, color = '#B3261E' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Polyline points="3 6 5 6 21 6" stroke={color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" />
      <Path
        d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </Svg>
  );
}

export function AlertTriangleIcon({ size = 24, color = '#B3261E' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Path
        d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Line x1="12" y1="9" x2="12" y2="13" stroke={color} strokeWidth={2} strokeLinecap="round" />
      <Line x1="12" y1="17" x2="12.01" y2="17" stroke={color} strokeWidth={2} strokeLinecap="round" />
    </Svg>
  );
}

export function SliderHandleIcon({ size = 18, color = '#FFFFFF' }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
      <Polyline points="10 17 5 12 10 7" stroke={color} strokeWidth={2.4} strokeLinecap="round" strokeLinejoin="round" />
      <Polyline points="14 7 19 12 14 17" stroke={color} strokeWidth={2.4} strokeLinecap="round" strokeLinejoin="round" />
    </Svg>
  );
}

export function getDefaultAnatomicalZone(shape: GarmentShape): {
  topPct: number;
  widthPct: number;
  heightPct: number;
} {
  switch (shape) {
    case 'jeans':
      // Alt Giyim: high-waist belt line down to ankles
      return { topPct: 45, widthPct: 50, heightPct: 47 };
    case 'dress':
      // Elbise / Tulum: shoulder line down to calf/midi
      return { topPct: 20, widthPct: 56, heightPct: 62 };
    case 'coat':
      // Dış Giyim: shoulder line down to knee
      return { topPct: 19, widthPct: 60, heightPct: 60 };
    case 'blazer':
    default:
      // Üst Giyim: collarbone/shoulder line to hip
      return { topPct: 20, widthPct: 54, heightPct: 39 };
  }
}

export function GarmentIllustration({
  product,
  width = 64,
  height = 80,
}: {
  product: Product;
  width?: number;
  height?: number;
}) {
  const [imgError, setImgError] = React.useState(false);
  const actualImageUri = product.screenshotUri || product.imageUri;

  React.useEffect(() => {
    setImgError(false);
  }, [actualImageUri]);

  if (actualImageUri && !imgError) {
    return (
      <View
        style={[
          styles.screenshotThumbWrap,
          { width, height, backgroundColor: '#FFFFFF', borderColor: 'rgba(23,33,28,0.08)', borderWidth: 1 },
        ]}
      >
        <Image
          source={{ uri: actualImageUri }}
          style={styles.screenshotThumb}
          resizeMode="contain"
          onError={() => setImgError(true)}
        />
      </View>
    );
  }

  const c = product.colorHex;
  const a = product.accentHex;

  if (product.shape === 'dress') {
    return (
      <Svg width={width} height={height} viewBox="0 0 80 100" fill="none">
        <Rect width="80" height="100" rx="14" fill={a} fillOpacity={0.55} />
        <Path
          d="M28 18 L35 28 L45 28 L52 18 L58 24 L52 44 L62 86 C50 90 30 90 18 86 L28 44 L22 24 Z"
          fill={c}
          stroke="#17211C"
          strokeOpacity={0.15}
          strokeWidth={1.5}
        />
        <Path d="M28 44 Q40 48 52 44" stroke="#FAF9F6" strokeWidth={2.5} strokeLinecap="round" />
        <Path d="M40 46 L40 62" stroke="#FAF9F6" strokeWidth={1.5} strokeDasharray="2 2" />
      </Svg>
    );
  }

  if (product.shape === 'coat') {
    return (
      <Svg width={width} height={height} viewBox="0 0 80 100" fill="none">
        <Rect width="80" height="100" rx="14" fill={a} fillOpacity={0.65} />
        <Path
          d="M24 20 L34 16 L40 28 L46 16 L56 20 L66 42 L60 86 L20 86 L14 42 Z"
          fill={c}
          stroke="#17211C"
          strokeOpacity={0.15}
          strokeWidth={1.5}
        />
        <Path d="M34 16 L40 40 L46 16" fill="#FAF9F6" fillOpacity={0.25} />
        <Line x1="40" y1="32" x2="40" y2="86" stroke="#17211C" strokeOpacity={0.25} strokeWidth={1.5} />
        <Circle cx="35" cy="48" r="2" fill="#EDE0D4" />
        <Circle cx="35" cy="60" r="2" fill="#EDE0D4" />
        <Circle cx="45" cy="48" r="2" fill="#EDE0D4" />
        <Circle cx="45" cy="60" r="2" fill="#EDE0D4" />
      </Svg>
    );
  }

  if (product.shape === 'jeans') {
    return (
      <Svg width={width} height={height} viewBox="0 0 80 100" fill="none">
        <Rect width="80" height="100" rx="14" fill={a} fillOpacity={0.65} />
        <Path
          d="M24 18 H56 L58 86 H44 L40 48 L36 86 H22 Z"
          fill={c}
          stroke="#17211C"
          strokeOpacity={0.15}
          strokeWidth={1.5}
        />
        <Line x1="24" y1="25" x2="56" y2="25" stroke="#FAF9F6" strokeOpacity={0.5} strokeWidth={1.5} />
        <Path d="M25 32 Q31 35 34 25" stroke="#FAF9F6" strokeOpacity={0.5} strokeWidth={1.2} />
        <Path d="M55 32 Q49 35 46 25" stroke="#FAF9F6" strokeOpacity={0.5} strokeWidth={1.2} />
      </Svg>
    );
  }

  return (
    <Svg width={width} height={height} viewBox="0 0 80 100" fill="none">
      <Rect width="80" height="100" rx="14" fill={a} fillOpacity={0.65} />
      <Path
        d="M22 22 L33 18 L40 34 L47 18 L58 22 L66 56 L58 58 L54 78 H26 L22 58 L14 56 Z"
        fill={c}
        stroke="#17211C"
        strokeOpacity={0.15}
        strokeWidth={1.5}
      />
      <Path d="M33 18 L40 42 L47 18" fill="#FAF9F6" fillOpacity={0.35} />
      <Circle cx="36" cy="54" r="2" fill="#17211C" fillOpacity={0.45} />
      <Circle cx="44" cy="54" r="2" fill="#17211C" fillOpacity={0.45} />
    </Svg>
  );
}

export function VtonStudioFigure({
  product,
  isAfter,
  colors,
  width,
  height,
  userPhotoUri,
  aiResultUri,
  placement,
  showAlignOutline = false,
}: {
  product: Product;
  isAfter: boolean;
  colors: ThemeColors;
  width: number;
  height: number;
  userPhotoUri?: string | null;
  aiResultUri?: string | null;
  placement?: GarmentPlacement;
  showAlignOutline?: boolean;
}) {
  const [photoFailed, setPhotoFailed] = React.useState(false);
  const [productImgFailed, setProductImgFailed] = React.useState(false);
  const [aiImgFailed, setAiImgFailed] = React.useState(false);

  const actualProductImage = product.screenshotUri || product.imageUri;

  React.useEffect(() => {
    setPhotoFailed(false);
  }, [userPhotoUri]);

  React.useEffect(() => {
    setProductImgFailed(false);
  }, [actualProductImage]);

  React.useEffect(() => {
    setAiImgFailed(false);
  }, [aiResultUri]);

  const gradTop = isAfter ? colors.vtonAfterTop : colors.vtonBeforeTop;
  const gradBottom = isAfter ? colors.vtonAfterBottom : colors.vtonBeforeBottom;

  const dxPct = placement?.dxPct ?? 0;
  const dyPct = placement?.dyPct ?? 0;
  const scale = placement?.scale ?? 1;
  const scaleX = placement?.scaleX ?? 1;
  const scaleY = placement?.scaleY ?? 1;
  const rotateDeg = placement?.rotateDeg ?? 0;
  const opacity = placement?.opacity ?? 0.96;
  const maskStyle = placement?.maskStyle ?? 'natural';

  const cropTop = Math.max(0, Math.min(44, placement?.cropTopPct ?? 0));
  const cropBottom = Math.max(0, Math.min(44, placement?.cropBottomPct ?? 0));
  const cropLeft = Math.max(0, Math.min(44, placement?.cropLeftPct ?? 0));
  const cropRight = Math.max(0, Math.min(44, placement?.cropRightPct ?? 0));

  const visibleWPct = Math.max(12, 100 - cropLeft - cropRight);
  const visibleHPct = Math.max(12, 100 - cropTop - cropBottom);

  const zone = getDefaultAnatomicalZone(product.shape);
  const overlayWidth = width * (zone.widthPct / 100) * scale * scaleX;
  const overlayHeight = height * (zone.heightPct / 100) * scale * scaleY;
  const centerX = width * (0.5 + dxPct / 100);
  const centerY = height * ((zone.topPct + zone.heightPct / 2) / 100 + dyPct / 100);
  const overlayLeft = centerX - overlayWidth / 2;
  const overlayTop = centerY - overlayHeight / 2;

  const maskRadii =
    maskStyle === 'full'
      ? { borderRadius: 4 }
      : maskStyle === 'soft'
      ? {
          borderTopLeftRadius: overlayWidth * 0.34,
          borderTopRightRadius: overlayWidth * 0.34,
          borderBottomLeftRadius: overlayWidth * 0.22,
          borderBottomRightRadius: overlayWidth * 0.22,
        }
      : product.shape === 'jeans'
      ? {
          borderTopLeftRadius: 12,
          borderTopRightRadius: 12,
          borderBottomLeftRadius: 10,
          borderBottomRightRadius: 10,
        }
      : {
          borderTopLeftRadius: overlayWidth * 0.22,
          borderTopRightRadius: overlayWidth * 0.22,
          borderBottomLeftRadius: 14,
          borderBottomRightRadius: 14,
        };

  const renderVectorGarmentInZone = () => {
    if (product.shape === 'dress') {
      return (
        <Svg width="100%" height="100%" viewBox="72 94 96 172" preserveAspectRatio="xMidYMid meet">
          <Path
            d="M98 98 L112 114 L128 114 L142 98 L152 108 L143 152 L162 252 C136 260 104 260 78 252 L97 152 L88 108 Z"
            fill={product.colorHex}
            stroke="#112A1F"
            strokeWidth={1.5}
          />
          <Path d="M97 152 Q120 160 143 152" stroke="#D8F3DC" strokeWidth={4} strokeLinecap="round" />
          <Path
            d="M120 156 L114 180 M120 156 L127 178"
            stroke="#D8F3DC"
            strokeWidth={2.2}
            strokeLinecap="round"
          />
        </Svg>
      );
    }
    if (product.shape === 'coat') {
      return (
        <Svg width="100%" height="100%" viewBox="68 86 104 176" preserveAspectRatio="xMidYMid meet">
          <Path
            d="M88 96 L108 90 L120 118 L132 90 L152 96 L168 175 L154 180 L150 258 L90 258 L86 180 L72 175 Z"
            fill={product.colorHex}
            stroke="#3E2A1D"
            strokeWidth={1.5}
          />
          <Path d="M108 90 L120 132 L132 90" fill="#EDE0D4" fillOpacity={0.35} />
          <Line x1="120" y1="120" x2="120" y2="258" stroke="#3E2A1D" strokeOpacity={0.4} strokeWidth={2} />
          <Circle cx="112" cy="154" r="3" fill="#EDE0D4" />
          <Circle cx="128" cy="154" r="3" fill="#EDE0D4" />
          <Circle cx="112" cy="180" r="3" fill="#EDE0D4" />
          <Circle cx="128" cy="180" r="3" fill="#EDE0D4" />
        </Svg>
      );
    }
    if (product.shape === 'jeans') {
      return (
        <Svg width="100%" height="100%" viewBox="86 146 68 140" preserveAspectRatio="xMidYMid meet">
          <Path
            d="M96 150 H144 L148 282 H125 L120 198 L115 282 H92 Z"
            fill={product.colorHex}
            stroke="#1F3549"
            strokeWidth={1.5}
          />
          <Line x1="96" y1="162" x2="144" y2="162" stroke="#DCE8F2" strokeOpacity={0.6} strokeWidth={2} />
          <Path
            d="M98 172 Q108 178 112 162 M142 172 Q132 178 128 162"
            stroke="#DCE8F2"
            strokeOpacity={0.6}
            strokeWidth={1.5}
          />
        </Svg>
      );
    }
    return (
      <Svg width="100%" height="100%" viewBox="72 88 96 122" preserveAspectRatio="xMidYMid meet">
        <Path
          d="M90 96 L108 92 L120 122 L132 92 L150 96 L164 168 L150 172 L146 206 H94 L90 172 L76 168 Z"
          fill={product.colorHex}
          stroke="#5A452B"
          strokeWidth={1.5}
        />
        <Path d="M108 92 L120 134 L132 92" fill="#FAF9F6" fillOpacity={0.45} />
        <Circle cx="114" cy="166" r="2.8" fill="#4A3720" />
        <Circle cx="126" cy="166" r="2.8" fill="#4A3720" />
      </Svg>
    );
  };

  const renderPositionedGarmentLayer = () => {
    if (!isAfter) return null;
    const hasRealProductImg = Boolean(actualProductImage && !productImgFailed);

    const innerImgWidthPct = (100 / visibleWPct) * 100;
    const innerImgHeightPct = (100 / visibleHPct) * 100;
    const innerImgLeftPct = -(cropLeft / visibleWPct) * 100;
    const innerImgTopPct = -(cropTop / visibleHPct) * 100;

    return (
      <View
        pointerEvents="none"
        style={[
          styles.positionedGarmentBox,
          {
            left: overlayLeft,
            top: overlayTop,
            width: overlayWidth,
            height: overlayHeight,
            opacity,
            transform: [{ rotate: `${rotateDeg}deg` }],
            shadowColor: '#000000',
            shadowOffset: { width: 0, height: 6 },
            shadowOpacity: 0.22,
            shadowRadius: 10,
            elevation: 5,
          },
          showAlignOutline && {
            borderWidth: 1.5,
            borderStyle: 'dashed',
            borderColor: colors.primary,
            backgroundColor: 'rgba(82, 183, 136, 0.08)',
            borderRadius: 14,
          },
        ]}
      >
        {hasRealProductImg ? (
          <View
            style={[
              {
                width: '100%',
                height: '100%',
                overflow: 'hidden',
              },
              maskRadii,
            ]}
          >
            <Image
              source={{ uri: actualProductImage! }}
              style={{
                position: 'absolute',
                width: `${innerImgWidthPct}%`,
                height: `${innerImgHeightPct}%`,
                left: `${innerImgLeftPct}%`,
                top: `${innerImgTopPct}%`,
              }}
              resizeMode="contain"
              onError={() => setProductImgFailed(true)}
            />
          </View>
        ) : (
          renderVectorGarmentInZone()
        )}
      </View>
    );
  };

  // If we have a real photorealistic AI VTON result image for the After layer, render it directly!
  if (isAfter && aiResultUri && !aiImgFailed) {
    return (
      <View style={[styles.vtonContainer, { width, height, backgroundColor: gradTop }]}>
        <Image
          source={{ uri: aiResultUri }}
          style={styles.userFullPhotoBackdrop}
          resizeMode="cover"
          blurRadius={18}
        />
        <Image
          source={{ uri: aiResultUri }}
          style={styles.userFullPhotoContain}
          resizeMode="contain"
          onError={() => setAiImgFailed(true)}
        />
      </View>
    );
  }

  if (userPhotoUri && !photoFailed) {
    return (
      <View style={[styles.vtonContainer, { width, height, backgroundColor: gradTop }]}>
        {/* Soft blurred ambient backdrop so full-body portrait never looks cropped or letterboxed */}
        <Image
          source={{ uri: userPhotoUri }}
          style={styles.userFullPhotoBackdrop}
          resizeMode="cover"
          blurRadius={18}
        />
        {/* Full uncropped user body photo */}
        <Image
          source={{ uri: userPhotoUri }}
          style={styles.userFullPhotoContain}
          resizeMode="contain"
          onError={() => setPhotoFailed(true)}
        />
        {renderPositionedGarmentLayer()}
      </View>
    );
  }

  const hasRealProductImg = Boolean(actualProductImage && !productImgFailed);

  return (
    <View style={[styles.vtonContainer, { width, height }]}>
      <Svg width={width} height={height} viewBox="0 0 320 340">
        <Defs>
          <LinearGradient id={isAfter ? 'gradAfter' : 'gradBefore'} x1="0" y1="0" x2="0" y2="1">
            <Stop offset="0" stopColor={gradTop} stopOpacity="1" />
            <Stop offset="1" stopColor={gradBottom} stopOpacity="1" />
          </LinearGradient>
        </Defs>
        <Rect x="0" y="0" width="320" height="340" fill={`url(#${isAfter ? 'gradAfter' : 'gradBefore'})`} />
        {/* Floor Shadow */}
        <Ellipse cx="160" cy="312" rx="58" ry="8" fill="#000000" fillOpacity={0.1} />

        {/* Studio Model centered at x+40 */}
        <G transform="translate(40, 0)">
          {/* Hair & Head */}
          <Ellipse cx="120" cy="48" rx="18" ry="22" fill="#D9B295" />
          <Path
            d="M100 44 C100 24 140 24 140 44 C142 58 144 68 138 74 C134 62 135 46 120 42 C105 46 106 62 102 74 C96 68 98 58 100 44 Z"
            fill="#3B2F2F"
          />
          {/* Neck */}
          <Rect x="114" y="68" width="12" height="18" rx="5" fill="#D9B295" />
          {/* Arms */}
          <Path d="M94 96 L78 178 L88 182 L102 114 Z" fill="#D9B295" />
          <Path d="M146 96 L162 178 L152 182 L138 114 Z" fill="#D9B295" />
          {/* Legs */}
          <Path d="M98 190 L94 294 L112 294 L118 198 Z" fill="#D9B295" />
          <Path d="M142 190 L146 294 L128 294 L122 198 Z" fill="#D9B295" />
          {/* Shoes */}
          <Path d="M92 294 H114 L112 308 H90 Z" fill="#2A2E2B" />
          <Path d="M126 294 H148 L150 308 H128 Z" fill="#2A2E2B" />

          {/* Base Outfit */}
          <Path
            d="M94 92 L110 86 L120 96 L130 86 L146 92 L152 112 L143 116 L142 154 H98 L97 116 L88 112 Z"
            fill="#FAF9F6"
            stroke="#CFCBC2"
            strokeWidth={1.2}
          />
          <Path d="M98 154 H142 L144 276 H125 L120 198 L115 276 H96 Z" fill="#3A3F3C" />
        </G>
      </Svg>

      {/* Positioned garment layer (uses actual product image when present, or aligned vector garment) */}
      {isAfter && (hasRealProductImg || dxPct !== 0 || dyPct !== 0 || scale !== 1 || !hasRealProductImg)
        ? renderPositionedGarmentLayer()
        : null}
    </View>
  );
}

export function CircularScoreRing({
  score,
  colors,
  size = 112,
}: {
  score: number;
  colors: ThemeColors;
  size?: number;
}) {
  const radius = 44;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score));
  const dashOffset = circumference - (clamped / 100) * circumference;

  return (
    <Svg width={size} height={size} viewBox="0 0 100 100">
      <Circle cx="50" cy="50" r={radius} fill="none" stroke={colors.bgSurfaceAlt} strokeWidth={9} />
      <Circle
        cx="50"
        cy="50"
        r={radius}
        fill="none"
        stroke={colors.primary}
        strokeWidth={9}
        strokeLinecap="round"
        strokeDasharray={`${circumference} ${circumference}`}
        strokeDashoffset={dashOffset}
        rotation="-90"
        origin="50, 50"
      />
    </Svg>
  );
}

const styles = StyleSheet.create({
  screenshotThumbWrap: {
    borderRadius: 14,
    overflow: 'hidden',
    padding: 3,
  },
  screenshotThumb: {
    width: '100%',
    height: '100%',
    borderRadius: 10,
  },
  vtonContainer: {
    alignItems: 'center',
    justifyContent: 'center',
    overflow: 'hidden',
    position: 'relative',
  },
  userFullPhotoBackdrop: {
    ...StyleSheet.absoluteFillObject,
    width: '100%',
    height: '100%',
    opacity: 0.32,
  },
  userFullPhotoContain: {
    width: '100%',
    height: '100%',
  },
  positionedGarmentBox: {
    position: 'absolute',
    alignItems: 'center',
    justifyContent: 'center',
  },
  exactProductOverlayImage: {
    width: '100%',
    height: '100%',
    borderRadius: 10,
  },
});
