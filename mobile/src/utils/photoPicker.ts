import * as ImagePicker from 'expo-image-picker';
import { Alert, Linking, PermissionsAndroid, Platform } from 'react-native';

export interface SafeImageResult {
  uri: string | null;
  fileName: string | null;
  cancelled: boolean;
  errorMessage: string | null;
}

function getErrorText(error: unknown): string {
  if (error instanceof Error && error.message) {
    return error.message;
  }
  try {
    return JSON.stringify(error);
  } catch {
    return String(error);
  }
}

function showExactErrorAlert(title: string, error: unknown): string {
  const detail = getErrorText(error);
  Alert.alert(title, detail || 'Bilinmeyen bir hata oluştu.');
  return detail;
}

function showSettingsAlert(title: string, message: string): void {
  Alert.alert(title, message, [
    { text: 'Vazgeç', style: 'cancel' },
    {
      text: 'Ayarları Aç',
      onPress: () => {
        Linking.openSettings().catch((err) => {
          showExactErrorAlert('Ayarlar Açılamadı', err);
        });
      },
    },
  ]);
}

function toResult(
  result: ImagePicker.ImagePickerResult,
  fallbackPrefix: string
): SafeImageResult {
  if (result.canceled || !result.assets || result.assets.length === 0) {
    return { uri: null, fileName: null, cancelled: true, errorMessage: null };
  }

  const asset = result.assets[0];
  if (!asset.uri) {
    const msg = 'Seçilen görselin URI bilgisi boş döndü.';
    Alert.alert('Hata', msg);
    return { uri: null, fileName: null, cancelled: false, errorMessage: msg };
  }

  const fallbackName =
    asset.uri.split('/').pop() || `${fallbackPrefix}_${Date.now()}.jpg`;
  return {
    uri: asset.uri,
    fileName: asset.fileName || fallbackName,
    cancelled: false,
    errorMessage: null,
  };
}

/**
 * Requests Android 13+ READ_MEDIA_IMAGES or legacy READ_EXTERNAL_STORAGE via
 * PermissionsAndroid, then launches the gallery picker. Shows exact native
 * errors via Alert.alert instead of swallowing them.
 */
export async function pickImageFromGallery(options?: {
  allowsEditing?: boolean;
}): Promise<SafeImageResult> {
  const allowsEditing = Boolean(options?.allowsEditing);
  try {
    if (Platform.OS === 'android') {
      const apiLevel = Number(Platform.Version) || 0;
      const permission =
        apiLevel >= 33
          ? PermissionsAndroid.PERMISSIONS.READ_MEDIA_IMAGES
          : PermissionsAndroid.PERMISSIONS.READ_EXTERNAL_STORAGE;

      const status = await PermissionsAndroid.request(permission, {
        title: 'Galeri İzni',
        message: 'StyloAI, fotoğraf yükleyebilmeniz için galerinize erişmek istiyor.',
        buttonPositive: 'İzin Ver',
        buttonNegative: 'İzin Verme',
      });

      if (status === PermissionsAndroid.RESULTS.NEVER_ASK_AGAIN) {
        showSettingsAlert(
          'Galeri İzni Kapalı',
          'Galeri izni kalıcı olarak kapatılmış. Ayarlar > Uygulamalar > StyloAI > İzinler bölümünden izin verin.'
        );
        return {
          uri: null,
          fileName: null,
          cancelled: false,
          errorMessage: 'Galeri izni kalıcı olarak reddedildi (NEVER_ASK_AGAIN).',
        };
      }

      if (status !== PermissionsAndroid.RESULTS.GRANTED) {
        Alert.alert(
          'Galeri İzni Gerekli',
          `Galeri izni verilmedi (durum: ${status}).`
        );
        return {
          uri: null,
          fileName: null,
          cancelled: false,
          errorMessage: `Galeri izni verilmedi (durum: ${status}).`,
        };
      }
    } else {
      const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
      if (!perm.granted && perm.accessPrivileges !== 'limited') {
        Alert.alert(
          'Galeri İzni Gerekli',
          `Galeri izni verilmedi (status: ${perm.status}).`
        );
        return {
          uri: null,
          fileName: null,
          cancelled: false,
          errorMessage: `Galeri izni verilmedi (status: ${perm.status}).`,
        };
      }
    }

    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ['images'],
      allowsEditing,
      quality: 0.9,
      exif: false,
      base64: false,
    });

    return toResult(result, 'styloai_galeri');
  } catch (error) {
    const detail = showExactErrorAlert('Hata', error);
    return {
      uri: null,
      fileName: null,
      cancelled: false,
      errorMessage: detail,
    };
  }
}

/**
 * Requests Android CAMERA permission via PermissionsAndroid, then launches the
 * device camera. Shows exact native errors via Alert.alert instead of
 * swallowing them.
 */
export async function takePhotoWithCamera(): Promise<SafeImageResult> {
  try {
    if (Platform.OS === 'android') {
      const status = await PermissionsAndroid.request(
        PermissionsAndroid.PERMISSIONS.CAMERA,
        {
          title: 'Kamera İzni',
          message: 'StyloAI, tam boy fotoğraf çekebilmeniz için kameranıza erişmek istiyor.',
          buttonPositive: 'İzin Ver',
          buttonNegative: 'İzin Verme',
        }
      );

      if (status === PermissionsAndroid.RESULTS.NEVER_ASK_AGAIN) {
        showSettingsAlert(
          'Kamera İzni Kapalı',
          'Kamera izni kalıcı olarak kapatılmış. Ayarlar > Uygulamalar > StyloAI > İzinler bölümünden kamerayı etkinleştirin.'
        );
        return {
          uri: null,
          fileName: null,
          cancelled: false,
          errorMessage: 'Kamera izni kalıcı olarak reddedildi (NEVER_ASK_AGAIN).',
        };
      }

      if (status !== PermissionsAndroid.RESULTS.GRANTED) {
        Alert.alert(
          'Kamera İzni Gerekli',
          `Kamera izni verilmedi (durum: ${status}).`
        );
        return {
          uri: null,
          fileName: null,
          cancelled: false,
          errorMessage: `Kamera izni verilmedi (durum: ${status}).`,
        };
      }
    } else {
      const perm = await ImagePicker.requestCameraPermissionsAsync();
      if (!perm.granted) {
        Alert.alert(
          'Kamera İzni Gerekli',
          `Kamera izni verilmedi (status: ${perm.status}).`
        );
        return {
          uri: null,
          fileName: null,
          cancelled: false,
          errorMessage: `Kamera izni verilmedi (status: ${perm.status}).`,
        };
      }
    }

    const result = await ImagePicker.launchCameraAsync({
      mediaTypes: ['images'],
      allowsEditing: false,
      quality: 0.85,
      exif: false,
      base64: false,
    });

    return toResult(result, 'styloai_kamera');
  } catch (error) {
    const detail = showExactErrorAlert('Hata', error);
    return {
      uri: null,
      fileName: null,
      cancelled: false,
      errorMessage: detail,
    };
  }
}
