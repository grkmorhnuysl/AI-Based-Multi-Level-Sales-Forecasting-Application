/** Sayfalar için /api/v1 istemcisi. HTTP ve JSON hatalarını ayırır, bekleyen işleri useQuery izler. */
import { useEffect, useState } from "react";

export interface ApiErrorDetails {
  issues?: { row: number; field: string; reason: string }[];
  dataset_id?: string | null;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public details?: ApiErrorDetails,
    public code?: string,
    public unavailable = false,
  ) {
    super(message);
  }
}

// BÖLÜM | API BAĞLANTISI
// İstek adresinin başına /api/v1 ekler.
// Başarılı yanıtı ekrana iletir, bağlantı veya sunucu hatasını ApiError ile bildirir.
export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch("/api/v1" + path, init);
  } catch (error) {
    if (init?.signal?.aborted) throw error;
    throw new ApiError("API bağlantısı kurulamadı.", undefined, undefined, true);
  }
  const unavailable = [502, 503, 504].includes(response.status);
  if (!response.headers.get("content-type")?.includes("application/json")) {
    throw new ApiError("API yanıtı alınamadı.", undefined, undefined, unavailable);
  }
  const body = await response.json().catch(() => {
    throw new ApiError("API yanıtı okunamadı.", undefined, undefined, unavailable);
  });
  if (response.status === 401 && !path.startsWith("/auth/")) window.location.reload();
  if (!response.ok) {
    throw new ApiError(
      body?.error?.message ?? "İstek tamamlanamadı.",
      body?.error?.details,
      body?.error?.code,
      unavailable,
    );
  }
  return body as T;
}

// BÖLÜM | VERİ GÖNDERME
// Form verisini JSON metnine çevirir. request, bu veriyi POST ile sunucuya gönderir.
export function post<T>(path: string, payload: unknown, signal?: AbortSignal) {
  return request<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
}

export interface Run {
  id: string;
  status: "Pending" | "Processing" | "Completed" | "Failed";
  reason?: string | null;
  error_code?: string | null;
}

// BÖLÜM | VERİ OKUMA
// İlk yanıtı alır. pending işin sürdüğünü bildirirse bir saniye sonra tekrar sorar, iş bitince
// durur.
export function useQuery<T>(path: string | null, pending?: (data: T) => boolean) {
  const [state, setState] = useState<{ path: string; data?: T; error?: string; unavailable?: boolean } | null>(null);

  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function fetchResult(url: string) {
      try {
        const data = await request<T>(url, { signal: controller.signal });
        if (controller.signal.aborted) return;
        setState({ path: url, data });
        if (pending?.(data)) timer = setTimeout(() => void fetchResult(url), 1000);
      } catch (error) {
        if (!controller.signal.aborted) {
          setState({
            path: url,
            error: errorMessage(error),
            unavailable: error instanceof ApiError && error.unavailable,
          });
        }
      }
    }
    void fetchResult(path);
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [path, pending]);

  return state?.path === path ? state : null;
}

export function waiting(run: Run): boolean {
  return run.status === "Pending" || run.status === "Processing";
}

export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "İstek tamamlanamadı.";
}
