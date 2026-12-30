import * as ImagePicker from 'expo-image-picker';
import { Alert, Linking, Platform } from 'react-native';

export interface SafeImageResult {
  uri: string | null;
  fileName: string | null;
  cancelled: boolean;
  errorMessage: string | null;
}

const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

function askUserPermissionConsent(title: string, message: string): Promise<boolean> {
  return new Promise((resolve) => {
    let settled = false;
    const done = (value: boolean) => {
      if (!settled) {
        settled = true;
        // Give Android time to fully dismiss the AlertDialog before launching
        // an ActivityResult intent (camera/gallery/permission dialog).
        setTimeout(() => resolve(value), Platform.OS === 'android' ? 280 : 50);
      }
    };

    Alert.alert(
      title,
      message,
      [
        { text: 'İzin Verme', style: 'cancel', onPress: () => done(false) },
        { text: 'İzin Ver', style: 'default', onPress: () => done(true) },
      ],
      { cancelable: true, onDismiss: () => done(false) }
    );
  });
}

function promptOpenSettings(title: string, message: string): void {
  Alert.alert(
    title,
    message,
    [
      { text: 'Vazgeç', style: 'cancel' },
      {
        text: 'Ayarları Aç',
        style: 'default',
        onPress: () => {
          Linking.openSettings().catch(() => undefined);
        },
      },
    ],
    { cancelable: true }
  );
}

function formatError(err: unknown): string {
  if (err instanceof Error && err.message) {
    return err.message;
  }
  return '';
}

function toResult(result: ImagePicker.ImagePickerResult, fallbackPrefix: string): SafeImageResult {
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

  const fallbackName = asset.uri.split('/').pop() || `${fallbackPrefix}_${Date.now()}.jpg`;
  return {
    uri: asset.uri,
    fileName: asset.fileName || fallbackName,
    cancelled: false,
    errorMessage: null,
  };
}

/**
 * Displays an explicit "İzin Ver" / "İzin Verme" prompt, waits for the Android
 * Activity to resume cleanly, then opens the Gallery (Photo Picker with legacy
 * GET_CONTENT fallback for custom ROMs / older Android).
 */
export async function pickImageFromGallery(): Promise<SafeImageResult> {
  const userApproved = await askUserPermissionConsent(
    'Galeri İzni',
    'StyloAI, fotoğraf yükleyebilmeniz için galerinize erişmek istiyor. İzin veriyor musunuz?'
  );

  if (!userApproved) {
    return { uri: null, fileName: null, cancelled: true, errorMessage: null };
  }

  // Attempt 1: System Photo Picker (Android 11+ / iOS) without blocking on storage permission.
  try {
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ['images'],
      allowsEditing: false,
      quality: 0.85,
      exif: false,
      base64: false,
      selectionLimit: 1,
    });
    return toResult(result, 'styloai_galeri');
  } catch (firstErr) {
    // Attempt 2: Request explicit media library permission and retry with legacy gallery intent.
    try {
      const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
      const granted = perm.granted || perm.accessPrivileges === 'limited';

      if (!granted) {
        if (!perm.canAskAgain) {
          promptOpenSettings(
            'Galeri İzni Kapalı',
            'Galeri erişimi cihaz ayarlarından kapatılmış. Ayarlar > Uygulamalar > StyloAI > İzinler bölümünden galeri iznini açabilirsiniz.'
          );
        }
        return {
          uri: null,
          fileName: null,
          cancelled: false,
          errorMessage: 'Galeri izni verilmedi.',
        };
      }

      if (Platform.OS === 'android') {
        await wait(250);
      }

      const retry = await ImagePicker.launchImageLibraryAsync({
        mediaTypes: ['images'],
        allowsEditing: false,
        quality: 0.85,
        exif: false,
        base64: false,
        legacy: true,
      });
      return toResult(retry, 'styloai_galeri');
    } catch (secondErr) {
      const detail = formatError(secondErr) || formatError(firstErr);
      return {
        uri: null,
        fileName: null,
        cancelled: false,
        errorMessage: detail
          ? `Galeri açılamadı: ${detail}`
          : 'Galeri açılamadı. Lütfen cihaz izinlerini kontrol edip tekrar deneyin.',
      };
    }
  }
}

/**
 * Displays an explicit "İzin Ver" / "İzin Verme" prompt, requests OS camera
 * permission, waits for the Android permission dialog to fully dismiss, then
 * launches the device camera.
 */
export async function takePhotoWithCamera(): Promise<SafeImageResult> {
  const userApproved = await askUserPermissionConsent(
    'Kamera İzni',
    'StyloAI, tam boy fotoğraf çekebilmeniz için kameranıza erişmek istiyor. İzin veriyor musunuz?'
  );

  if (!userApproved) {
    return { uri: null, fileName: null, cancelled: true, errorMessage: null };
  }

  try {
    const current = await ImagePicker.getCameraPermissionsAsync();
    let granted = current.granted;

    if (!granted) {
      const perm = await ImagePicker.requestCameraPermissionsAsync();
      granted = perm.granted;
      if (!granted) {
        if (!perm.canAskAgain) {
          promptOpenSettings(
            'Kamera İzni Kapalı',
            'Kamera erişimi cihaz ayarlarından kapatılmış. Ayarlar > Uygulamalar > StyloAI > İzinler bölümünden kamera iznini açabilirsiniz.'
          );
        }
        return {
          uri: null,
          fileName: null,
          cancelled: false,
          errorMessage: 'Kamera izni verilmedi.',
        };
      }
      // Wait for Android system permission dialog to fully finish closing
      if (Platform.OS === 'android') {
        await wait(300);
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
  } catch (err) {
    const detail = formatError(err);
    return {
      uri: null,
      fileName: null,
      cancelled: false,
      errorMessage: detail
        ? `Kamera açılamadı: ${detail}`
        : 'Kamera açılamadı. Lütfen cihaz izinlerini kontrol edip tekrar deneyin.',
    };
  }
}
