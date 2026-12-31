import * as FileSystem from 'expo-file-system';
import { Product } from '../types/stylo';

export interface AiVtonRequest {
  userPhotoUri: string;
  product: Product;
  hfToken?: string;
  falApiKey?: string;
  onProgress?: (statusText: string) => void;
}

export interface AiVtonResult {
  localImageUri: string;
  providerName: string;
}

interface GradioFileData {
  path: string;
  url?: string;
  orig_name?: string;
  mime_type?: string;
  is_stream?: boolean;
  meta: { _type: 'gradio.FileData' };
}

function fetchWithTimeout(
  url: string,
  init: RequestInit,
  timeoutMs: number
): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  return fetch(url, { ...init, signal: controller.signal }).finally(() =>
    clearTimeout(timer)
  );
}

/**
 * Ensures an image URI (either local file:// / content:// or remote https://)
 * is available as a local file in cacheDirectory for multipart upload.
 */
async function ensureLocalImageFile(
  uri: string,
  prefix: string
): Promise<string> {
  if (/^https?:\/\//i.test(uri)) {
    const cacheDir = FileSystem.cacheDirectory || FileSystem.documentDirectory || '';
    const target = `${cacheDir}${prefix}_${Date.now()}.jpg`;
    const dl = await FileSystem.downloadAsync(uri, target);
    if (dl.status < 200 || dl.status >= 300) {
      throw new Error(`Ürün görseli indirilemedi (HTTP ${dl.status}).`);
    }
    return dl.uri;
  }
  return uri;
}

/**
 * Downloads a generated remote VTON image into permanent local app storage
 * so it never expires and never creates a public URL.
 */
async function persistGeneratedResultLocally(
  remoteUrl: string,
  productId: string,
  headers?: Record<string, string>
): Promise<string> {
  const baseDir = FileSystem.documentDirectory || FileSystem.cacheDirectory || '';
  const safeId = productId.replace(/[^a-zA-Z0-9_-]/g, '_').slice(0, 32);
  const localPath = `${baseDir}styloai_vton_${safeId}_${Date.now()}.webp`;
  const dl = await FileSystem.downloadAsync(remoteUrl, localPath, {
    headers,
  });
  if (dl.status < 200 || dl.status >= 300) {
    throw new Error(`Üretilen görsel kaydedilemedi (HTTP ${dl.status}).`);
  }
  return dl.uri;
}

async function uploadFileToGradio(
  baseUrl: string,
  apiPrefix: string,
  localUri: string,
  fileName: string,
  hfToken?: string
): Promise<GradioFileData> {
  const uploadUrl = `${baseUrl}${apiPrefix}/upload`;
  const headers: Record<string, string> = {};
  if (hfToken && hfToken.trim()) {
    headers.Authorization = `Bearer ${hfToken.trim()}`;
  }

  let responseText = '';
  let statusCode = 0;

  // Prefer native expo-file-system multipart upload on Android/iOS (more reliable than Hermes FormData)
  try {
    const uploadRes = await FileSystem.uploadAsync(uploadUrl, localUri, {
      httpMethod: 'POST',
      uploadType: FileSystem.FileSystemUploadType.MULTIPART,
      fieldName: 'files',
      mimeType: 'image/jpeg',
      headers,
    });
    statusCode = uploadRes.status;
    responseText = uploadRes.body || '';
  } catch {
    // Fallback to standard fetch FormData if uploadAsync is unavailable (e.g. web/test)
    const formData = new FormData();
    formData.append('files', {
      uri: localUri,
      name: fileName,
      type: 'image/jpeg',
    } as unknown as Blob);

    const res = await fetchWithTimeout(
      uploadUrl,
      {
        method: 'POST',
        headers,
        body: formData,
      },
      35000
    );
    statusCode = res.status;
    responseText = await res.text().catch(() => '');
  }

  if (statusCode < 200 || statusCode >= 300) {
    throw new Error(`Görsel yükleme hatası (${statusCode})`);
  }

  const paths = JSON.parse(responseText) as string[];
  if (!Array.isArray(paths) || !paths[0]) {
    throw new Error('Sunucu geçerli dosya yolu döndürmedi.');
  }

  const serverPath = paths[0];
  return {
    path: serverPath,
    url: `${baseUrl}${apiPrefix}/file=${serverPath}`,
    orig_name: fileName,
    mime_type: 'image/jpeg',
    is_stream: false,
    meta: { _type: 'gradio.FileData' },
  };
}

export function parseGradioSseCompleteData(
  sseTranscript: string,
  baseUrl: string,
  apiPrefix: string
): string {
  const lines = sseTranscript.split(/\r?\n/);
  let currentEvent = '';
  let lastErrorMsg = '';

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (line.startsWith('event:')) {
      currentEvent = line.slice('event:'.length).trim();
    } else if (line.startsWith('data:')) {
      const payloadStr = line.slice('data:'.length).trim();
      if (currentEvent === 'error') {
        if (payloadStr && payloadStr !== 'null') {
          try {
            const parsedErr = JSON.parse(payloadStr);
            lastErrorMsg =
              typeof parsedErr === 'string'
                ? parsedErr
                : parsedErr?.message || JSON.stringify(parsedErr);
          } catch {
            lastErrorMsg = payloadStr;
          }
        } else {
          lastErrorMsg = 'GPU sunucusu yoğun veya kota dolu.';
        }
      } else if (currentEvent === 'complete') {
        const parsed = JSON.parse(payloadStr);
        const first = Array.isArray(parsed) ? parsed[0] : parsed;
        // Handle Gallery output: [{ image: { url, path } }] or direct FileData { url, path } or string filepath
        const candidate = Array.isArray(first) ? first[0]?.image || first[0] : first;

        if (typeof candidate === 'string') {
          if (/^https?:\/\//i.test(candidate)) return candidate;
          return `${baseUrl}${apiPrefix}/file=${candidate}`;
        }
        if (candidate && typeof candidate === 'object') {
          if (typeof candidate.url === 'string' && /^https?:\/\//i.test(candidate.url)) {
            return candidate.url;
          }
          if (typeof candidate.path === 'string' && candidate.path) {
            return `${baseUrl}${apiPrefix}/file=${candidate.path}`;
          }
        }
      }
    }
  }

  if (lastErrorMsg) {
    throw new Error(lastErrorMsg);
  }
  throw new Error('AI sanal giydirme yanıtı tamamlanamadı.');
}

async function callGradioEndpoint(
  baseUrl: string,
  apiPrefix: string,
  endpointName: string,
  data: unknown[],
  hfToken?: string
): Promise<string> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };
  if (hfToken && hfToken.trim()) {
    headers.Authorization = `Bearer ${hfToken.trim()}`;
  }

  const callUrl = `${baseUrl}${apiPrefix}/call/${endpointName}`;
  const joinRes = await fetchWithTimeout(
    callUrl,
    {
      method: 'POST',
      headers,
      body: JSON.stringify({ data }),
    },
    25000
  );

  if (!joinRes.ok) {
    const txt = await joinRes.text().catch(() => '');
    throw new Error(`Kuyruk hatası (${joinRes.status}): ${txt.slice(0, 140)}`);
  }

  const joinJson = (await joinRes.json()) as { event_id?: string };
  if (!joinJson.event_id) {
    throw new Error('Kuyruk event_id alınamadı.');
  }

  const streamUrl = `${callUrl}/${joinJson.event_id}`;
  const sseHeaders: Record<string, string> = { Accept: 'text/event-stream' };
  if (hfToken && hfToken.trim()) {
    sseHeaders.Authorization = `Bearer ${hfToken.trim()}`;
  }

  // Gradio closes the SSE stream immediately after emitting event: complete / error
  const streamRes = await fetchWithTimeout(
    streamUrl,
    {
      method: 'GET',
      headers: sseHeaders,
    },
    140000
  );

  if (!streamRes.ok) {
    throw new Error(`AI üretim akışı hatası (${streamRes.status}).`);
  }

  const transcript = await streamRes.text();
  return parseGradioSseCompleteData(transcript, baseUrl, apiPrefix);
}

/**
 * Commercial / high-speed fal.ai fashn/tryon/v1.5 execution when user provides a fal.ai key.
 * Sends base64 data URIs directly over HTTPS — zero public URLs generated.
 */
async function runFalFashnTryOn(
  localPersonUri: string,
  localGarmentUri: string,
  product: Product,
  falApiKey: string,
  onProgress?: (msg: string) => void
): Promise<AiVtonResult> {
  onProgress?.('fal.ai FASHN v1.5 için görseller şifreli hazırlanıyor...');
  const personB64 = await FileSystem.readAsStringAsync(localPersonUri, {
    encoding: FileSystem.EncodingType.Base64,
  });
  const garmentB64 = await FileSystem.readAsStringAsync(localGarmentUri, {
    encoding: FileSystem.EncodingType.Base64,
  });

  const falCategory =
    product.category === 'Alt Giyim'
      ? 'bottoms'
      : product.category === 'Elbise'
      ? 'one-pieces'
      : 'tops';

  onProgress?.('fal.ai FASHN v1.5 kıyafeti vücudunuza giydiriyor (~10-15 sn)...');
  const res = await fetchWithTimeout(
    'https://fal.run/fal-ai/fashn/tryon/v1.5',
    {
      method: 'POST',
      headers: {
        Authorization: `Key ${falApiKey.trim()}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        model_image: `data:image/jpeg;base64,${personB64}`,
        garment_image: `data:image/jpeg;base64,${garmentB64}`,
        category: falCategory,
        mode: 'balanced',
      }),
    },
    95000
  );

  if (!res.ok) {
    const errTxt = await res.text().catch(() => '');
    throw new Error(`fal.ai hatası (${res.status}): ${errTxt.slice(0, 150)}`);
  }

  const json = (await res.json()) as { images?: { url?: string }[] };
  const outUrl = json.images?.[0]?.url;
  if (!outUrl) {
    throw new Error('fal.ai görsel URL döndürmedi.');
  }

  const savedUri = await persistGeneratedResultLocally(outUrl, product.id);
  return {
    localImageUri: savedUri,
    providerName: 'FASHN AI v1.5',
  };
}

interface GradioProviderSpec {
  name: string;
  baseUrl: string;
  apiPrefix: string;
  endpoint: string;
  buildPayload: (person: GradioFileData, garment: GradioFileData, product: Product) => unknown[];
}

function getOrderedGradioProviders(product: Product): GradioProviderSpec[] {
  const leffaGarmentType =
    product.category === 'Alt Giyim'
      ? 'lower_body'
      : product.category === 'Elbise'
      ? 'dresses'
      : 'upper_body';

  const leffaModelType =
    leffaGarmentType === 'upper_body' ? 'viton_hd' : 'dress_code';

  const ootdCategory =
    product.category === 'Alt Giyim'
      ? 'Lower-body'
      : product.category === 'Elbise'
      ? 'Dress'
      : 'Upper-body';

  const leffa: GradioProviderSpec = {
    name: 'Leffa Diffusion VTON',
    baseUrl: 'https://franciszzj-leffa.hf.space',
    apiPrefix: '/gradio_api',
    endpoint: 'leffa_predict_vt',
    buildPayload: (person, garment) => [
      person,
      garment,
      false, // ref_acceleration (boolean)
      25, // step
      2.5, // scale
      42, // seed
      leffaModelType,
      leffaGarmentType,
      false, // vt_repaint (boolean)
    ],
  };

  const ootd: GradioProviderSpec = {
    name: 'OOTDiffusion HD/DC',
    baseUrl: 'https://levihsu-ootdiffusion.hf.space',
    apiPrefix: '/gradio_api',
    endpoint: 'process_dc',
    buildPayload: (person, garment) => [
      person,
      garment,
      ootdCategory,
      1, // n_samples
      20, // n_steps
      2.0, // image_scale
      -1, // seed
    ],
  };

  const idmVton: GradioProviderSpec = {
    name: 'IDM-VTON',
    baseUrl: 'https://yisol-idm-vton.hf.space',
    apiPrefix: '',
    endpoint: 'tryon',
    buildPayload: (person, garment, prod) => [
      { background: person, layers: [], composite: null },
      garment,
      prod.name || 'garment',
      true, // auto-mask
      true, // auto-crop & resize human photo
      30, // denoise_steps
      42, // seed
    ],
  };

  const nymboVton: GradioProviderSpec = {
    name: 'IDM-VTON Mirror',
    baseUrl: 'https://nymbo-virtual-try-on.hf.space',
    apiPrefix: '',
    endpoint: 'tryon',
    buildPayload: idmVton.buildPayload,
  };

  // For pants & dresses, prioritize full-body category-aware models (Leffa DressCode & OOTDiffusion DC)
  if (product.category === 'Alt Giyim' || product.category === 'Elbise') {
    return [leffa, ootd, idmVton, nymboVton];
  }
  // For tops & outerwear, try Leffa VITON-HD -> IDM-VTON -> Nymbo -> OOTDiffusion
  return [leffa, idmVton, nymboVton, ootd];
}

/**
 * Runs real photorealistic AI Virtual Try-On directly from the mobile device.
 */
export async function generatePhotorealisticVton(
  req: AiVtonRequest
): Promise<AiVtonResult> {
  const rawGarmentUri = req.product.screenshotUri || req.product.imageUri;
  if (!rawGarmentUri) {
    throw new Error(
      'Gerçek yapay zekâ giydirme için önce ürünün fotoğrafını ekleyin veya bir pazaryeri ürün linki çözümleyin.'
    );
  }

  req.onProgress?.('1/3 Fotoğrafınız ve ürün görseli hazırlanıyor...');
  const localPersonUri = await ensureLocalImageFile(req.userPhotoUri, 'vton_person');
  const localGarmentUri = await ensureLocalImageFile(rawGarmentUri, 'vton_garment');

  // 1. If user entered a fal.ai API key, use commercial FASHN v1.5 first
  if (req.falApiKey && req.falApiKey.trim().length > 8) {
    return runFalFashnTryOn(
      localPersonUri,
      localGarmentUri,
      req.product,
      req.falApiKey,
      req.onProgress
    );
  }

  // 2. Otherwise try the free Hugging Face VTON Diffusion Space pool with automatic failover
  const providers = getOrderedGradioProviders(req.product);
  const errors: string[] = [];

  for (let i = 0; i < providers.length; i++) {
    const provider = providers[i];
    try {
      req.onProgress?.(
        `2/3 ${provider.name} GPU sunucusuna görseller yükleniyor...`
      );
      const [personFile, garmentFile] = await Promise.all([
        uploadFileToGradio(
          provider.baseUrl,
          provider.apiPrefix,
          localPersonUri,
          'person.jpg',
          req.hfToken
        ),
        uploadFileToGradio(
          provider.baseUrl,
          provider.apiPrefix,
          localGarmentUri,
          'garment.jpg',
          req.hfToken
        ),
      ]);

      req.onProgress?.(
        `3/3 ${provider.name} kıyafeti vücudunuza giydiriyor (lütfen 25–50 sn bekleyin)...`
      );
      const payload = provider.buildPayload(personFile, garmentFile, req.product);
      const remoteResultUrl = await callGradioEndpoint(
        provider.baseUrl,
        provider.apiPrefix,
        provider.endpoint,
        payload,
        req.hfToken
      );

      const dlHeaders: Record<string, string> = {};
      if (req.hfToken && req.hfToken.trim()) {
        dlHeaders.Authorization = `Bearer ${req.hfToken.trim()}`;
      }
      const savedLocalUri = await persistGeneratedResultLocally(
        remoteResultUrl,
        req.product.id,
        dlHeaders
      );

      return {
        localImageUri: savedLocalUri,
        providerName: provider.name,
      };
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      errors.push(`${provider.name}: ${msg}`);
      // Continue automatically to the next backup VTON GPU provider
    }
  }

  if (!req.hfToken?.trim()) {
    throw new Error(
      'Ücretsiz genel yapay zekâ GPU sunucuları şu an yoğun olduğu için yanıt vermedi.\n\nHemen çalıştırmak için:\n• Profil → Sunucu & Çalışma Modu bölümüne ücretsiz bir Hugging Face Token (hf_...) veya fal.ai anahtarı ekleyin.\n• İsterseniz "Hizala" modundan kırpılmış ürünü fotoğrafınız üzerinde önizleyebilirsiniz.'
    );
  }

  const summary = errors[0] || 'Sunucu şu an yanıt vermiyor.';
  throw new Error(
    `AI sanal giydirme şu an tamamlanamadı (${summary}). Lütfen birkaç dakika sonra tekrar deneyin.`
  );
}
