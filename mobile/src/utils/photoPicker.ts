import * as ImagePicker from 'expo-image-picker';
import { Linking } from 'react-native';

export interface SafeImageResult {
  uri: string | null;
  fileName: string | null;
  cancelled: boolean;
  errorMessage: string | null;
}

function normalizePickerMediaTypes(): ImagePicker.MediaType[] {
  return ['images'];
}

/**
 * Safely opens the device gallery using the Android/iOS system Photo Picker first
 * (which does NOT block on storage permissions on Android 11+), with a permission
 * request fallback for older devices.
 */
export async function pickImageFromGallery(): Promise<SafeImageResult> {
  try {
    // 1. Try launching the system photo picker directly first.
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: normalizePickerMediaTypes(),
      allowsEditing: false,
      quality: 0.85,
      exif: false,
      base64: false,
      selectionLimit: 1,
    });

    if (result.canceled || !result.assets || result.assets.length === 0) {
      return { uri: null, fileName: null, cancelled: true, errorMessage: null };
    }

    const asset = result.assets[0];
    if (!asset.uri) {
      return {
        uri: null,
        fileName: null,
        cancelled: false,
        errorMessage: 'Seçilen görsel okunamadı, lütfen başka bir fotoğraf deneyin.',
      };
    }

    const fallbackName = asset.uri.split('/').pop() || 'styloai_foto.jpg';
    return {
      uri: asset.uri,
      fileName: asset.fileName || fallbackName,
      cancelled: false,
      errorMessage: null,
    };
  } catch {
    // 2. Fallback for older Android versions requiring explicit permission first.
    try {
      const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
      const granted = perm.granted || perm.accessPrivileges === 'limited';
      if (!granted) {
        if (!perm.canAskAgain) {
          Linking.openSettings().catch(() => undefined);
        }
        return {
          uri: null,
          fileName: null,
          cancelled: false,
          errorMessage:
            'Galeri izni gerekli. Ayarlar > Uygulamalar > StyloAI > İzinler bölümünden izin verin.',
        };
      }

      const retry = await ImagePicker.launchImageLibraryAsync({
        mediaTypes: normalizePickerMediaTypes(),
        allowsEditing: false,
        quality: 0.85,
        exif: false,
        base64: false,
      });

      if (retry.canceled || !retry.assets || retry.assets.length === 0) {
        return { uri: null, fileName: null, cancelled: true, errorMessage: null };
      }

      const asset = retry.assets[0];
      if (!asset.uri) {
        return {
          uri: null,
          fileName: null,
          cancelled: false,
          errorMessage: 'Seçilen görsel okunamadı, lütfen tekrar deneyin.',
        };
      }

      const fallbackName = asset.uri.split('/').pop() || 'styloai_foto.jpg';
      return {
        uri: asset.uri,
        fileName: asset.fileName || fallbackName,
        cancelled: false,
        errorMessage: null,
      };
    } catch {
      return {
        uri: null,
        fileName: null,
        cancelled: false,
        errorMessage: 'Galeri açılamadı. Lütfen cihaz izinlerini kontrol edip tekrar deneyin.',
      };
    }
  }
}

/**
 * Safely requests camera permission and launches the device camera.
 */
export async function takePhotoWithCamera(): Promise<SafeImageResult> {
  try {
    const perm = await ImagePicker.requestCameraPermissionsAsync();
    if (!perm.granted) {
      if (!perm.canAskAgain) {
        Linking.openSettings().catch(() => undefined);
      }
      return {
        uri: null,
        fileName: null,
        cancelled: false,
        errorMessage:
          'Kamera izni gerekli. Ayarlar > Uygulamalar > StyloAI > İzinler bölümünden kamerayı etkinleştirin.',
      };
    }

    const result = await ImagePicker.launchCameraAsync({
      mediaTypes: normalizePickerMediaTypes(),
      cameraType: ImagePicker.CameraType.back,
      allowsEditing: false,
      quality: 0.85,
      exif: false,
      base64: false,
    });

    if (result.canceled || !result.assets || result.assets.length === 0) {
      return { uri: null, fileName: null, cancelled: true, errorMessage: null };
    }

    const asset = result.assets[0];
    if (!asset.uri) {
      return {
        uri: null,
        fileName: null,
        cancelled: false,
        errorMessage: 'Çekilen fotoğraf kaydedilemedi, lütfen tekrar deneyin.',
      };
    }

    return {
      uri: asset.uri,
      fileName: asset.fileName || `styloai_kamera_${Date.now()}.jpg`,
      cancelled: false,
      errorMessage: null,
    };
  } catch {
    return {
      uri: null,
      fileName: null,
      cancelled: false,
      errorMessage:
        'Kamera açılamadı. Ayarlar > Uygulamalar > StyloAI bölümünden kamera iznini kontrol edin.',
    };
  }
}
