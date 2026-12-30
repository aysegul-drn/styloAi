import * as ImagePicker from 'expo-image-picker';
import { Alert, Linking } from 'react-native';

export interface SafeImageResult {
  uri: string | null;
  fileName: string | null;
  cancelled: boolean;
  errorMessage: string | null;
}

function askUserPermissionConsent(title: string, message: string): Promise<boolean> {
  return new Promise((resolve) => {
    let settled = false;
    const done = (value: boolean) => {
      if (!settled) {
        settled = true;
        resolve(value);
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

/**
 * Always displays an explicit "İzin Ver" / "İzin Verme" prompt before
 * requesting OS permission and opening the device gallery.
 */
export async function pickImageFromGallery(): Promise<SafeImageResult> {
  const userApproved = await askUserPermissionConsent(
    'Galeri İzni',
    'StyloAI, fotoğraf yükleyebilmeniz için galerinize erişmek istiyor. İzin veriyor musunuz?'
  );

  if (!userApproved) {
    return {
      uri: null,
      fileName: null,
      cancelled: true,
      errorMessage: null,
    };
  }

  try {
    // Request OS media permission explicitly first
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    const granted = perm.granted || perm.accessPrivileges === 'limited';

    if (!granted && !perm.canAskAgain) {
      promptOpenSettings(
        'Galeri İzni Kapalı',
        'Galeri erişimi cihaz ayarlarından kapatılmış. Ayarlar > Uygulamalar > StyloAI > İzinler bölümünden galeri iznini açabilirsiniz.'
      );
      return {
        uri: null,
        fileName: null,
        cancelled: false,
        errorMessage: 'Galeri izni cihaz ayarlarından kapalı.',
      };
    }

    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ['images'],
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
    return {
      uri: null,
      fileName: null,
      cancelled: false,
      errorMessage: 'Galeri açılamadı. Lütfen cihaz izinlerini kontrol edip tekrar deneyin.',
    };
  }
}

/**
 * Always displays an explicit "İzin Ver" / "İzin Verme" prompt before
 * requesting OS camera permission and opening the device camera.
 */
export async function takePhotoWithCamera(): Promise<SafeImageResult> {
  const userApproved = await askUserPermissionConsent(
    'Kamera İzni',
    'StyloAI, tam boy fotoğraf çekebilmeniz için kameranıza erişmek istiyor. İzin veriyor musunuz?'
  );

  if (!userApproved) {
    return {
      uri: null,
      fileName: null,
      cancelled: true,
      errorMessage: null,
    };
  }

  try {
    const perm = await ImagePicker.requestCameraPermissionsAsync();
    if (!perm.granted) {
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

    const result = await ImagePicker.launchCameraAsync({
      mediaTypes: ['images'],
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
      errorMessage: 'Kamera açılamadı. Lütfen cihaz izinlerini kontrol edip tekrar deneyin.',
    };
  }
}
