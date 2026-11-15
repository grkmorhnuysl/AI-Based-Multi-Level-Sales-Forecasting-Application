import { useEffect, useState } from "react";

export interface ApiErrorDetails {
  issues?: { row: number; field: string; reason: string }[];
  dataset_id?: string | null;
}

export class ApiError extends Error {
  constructor(message: string, public details?: ApiErrorDetails, public code?: string) {
    super(message);
  }
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch("/api/v1" + path, init);
  if (!response.headers.get("content-type")?.includes("application/json")) {
    throw new ApiError("API yanıtı alınamadı.");
  }
  const body = await response.json();
  if (!response.ok) {
    throw new ApiError(body.error?.message ?? "İstek tamamlanamadı.", body.error?.details, body.error?.code);
  }
  return body as T;
}

export function post<T>(path: string, payload: object) {
  return request<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export interface Run {
  id: string;
  status: "Pending" | "Processing" | "Completed" | "Failed";
  reason?: string | null;
  error_code?: string | null;
}

export function useQuery<T>(path: string | null, pending?: (data: T) => boolean) {
  const [state, setState] = useState<{ path: string; data?: T; error?: string } | null>(null);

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
        if (!controller.signal.aborted) setState({ path: url, error: errorMessage(error) });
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
