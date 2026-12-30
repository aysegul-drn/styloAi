import * as ImagePicker from 'expo-image-picker';

export interface SafeImageResult {
  uri: string | null;
  fileName: string | null;
  cancelled: boolean;
  errorMessage: string | null;
}

/**
 * Safely opens the device gallery without crashing or throwing unhandled errors
 * across Android 8–15, iOS, and emulators.
 */
export async function pickImageFromGallery(): Promise<SafeImageResult> {
  try {
    const existing = await ImagePicker.getMediaLibraryPermissionsAsync();
    let granted = existing.granted || existing.accessPrivileges === 'limited';

    if (!granted) {
      if (!existing.canAskAgain) {
        return {
          uri: null,
          fileName: null,
          cancelled: false,
          errorMessage:
            'Galeri izni kapalı. Telefon Ayarları > Uygulamalar > StyloAI bölümünden izin verebilir veya kamera/stüdyo modeli kullanabilirsin.',
        };
      }
      const req = await ImagePicker.requestMediaLibraryPermissionsAsync();
      granted = req.granted || req.accessPrivileges === 'limited';
    }

    if (!granted) {
      return {
        uri: null,
        fileName: null,
        cancelled: false,
        errorMessage: 'Galeri erişim izni verilmedi.',
      };
    }

    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ['images'],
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
    return {
      uri: null,
      fileName: null,
      cancelled: false,
      errorMessage: 'Galeri açılırken bir sorun oluştu. Lütfen tekrar deneyin.',
    };
  }
}

/**
 * Safely opens the device camera for capturing a full-body photo.
 */
export async function takePhotoWithCamera(): Promise<SafeImageResult> {
  try {
    const existing = await ImagePicker.getCameraPermissionsAsync();
    let granted = existing.granted;

    if (!granted) {
      if (!existing.canAskAgain) {
        return {
          uri: null,
          fileName: null,
          cancelled: false,
          errorMessage:
            'Kamera izni kapalı. Telefon Ayarları > Uygulamalar > StyloAI bölümünden izin verebilirsin.',
        };
      }
      const req = await ImagePicker.requestCameraPermissionsAsync();
      granted = req.granted;
    }

    if (!granted) {
      return {
        uri: null,
        fileName: null,
        cancelled: false,
        errorMessage: 'Kamera izni verilmedi.',
      };
    }

    const result = await ImagePicker.launchCameraAsync({
      mediaTypes: ['images'],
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
      errorMessage: 'Kamera bu cihazda açılamadı; galeriden fotoğraf seçebilirsin.',
    };
  }
}
