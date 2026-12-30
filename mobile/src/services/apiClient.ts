export interface BackendHealthStatus {
  online: boolean;
  message: string;
}

export async function checkBackendHealth(baseUrl: string): Promise<BackendHealthStatus> {
  const cleanUrl = baseUrl.trim().replace(/\/+$/, '');
  if (!cleanUrl) {
    return { online: false, message: 'Çevrimdışı Deterministik Mod (Yerel Motor Aktif)' };
  }

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 3500);

  try {
    const res = await fetch(`${cleanUrl}/health`, {
      method: 'GET',
      headers: { Accept: 'application/json' },
      signal: controller.signal,
    });
    clearTimeout(timeout);
    if (res.ok) {
      return { online: true, message: 'FastAPI Sunucusuna Bağlı (/health 200 OK)' };
    }
    return {
      online: false,
      message: `Sunucu yanıt kodu: ${res.status} (Yerel Motor Yedekte)`,
    };
  } catch {
    clearTimeout(timeout);
    return {
      online: false,
      message: 'Sunucuya ulaşılamadı — Çevrimdışı Deterministik Motor aktif',
    };
  }
}
