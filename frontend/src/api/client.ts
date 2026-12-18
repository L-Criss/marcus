// frontend/src/api/client.ts
const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL as string | undefined
)?.replace(/\/$/, "") ?? "http://localhost:8000/api/v1";

export class ApiError extends Error {
  status: number;
  code: string;
  details: unknown;

  constructor(status: number, message: string, code = "API_ERROR", details?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export interface RequestOptions extends RequestInit {
  timeoutMs?: number;
}

export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {}
): Promise<T> {
  const { timeoutMs = 45000, headers, body, signal, ...rest } = options;
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const url = `${API_BASE_URL}${normalizedPath}`;
  const isFormData = body instanceof FormData;

  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs);

  const mergedSignal = signal ?? controller.signal;

  const requestHeaders: HeadersInit = isFormData
    ? { ...(headers ?? {}) }
    : {
        "Content-Type": "application/json",
        ...(headers ?? {}),
      };

  try {
    const response = await fetch(url, {
      ...rest,
      body,
      headers: requestHeaders,
      signal: mergedSignal,
    });

    if (!response.ok) {
      let errorMessage = `Error HTTP ${response.status}`;
      let errorCode = `HTTP_${response.status}`;
      let errorDetails: unknown = null;

      try {
        const payload = await response.json();
        errorDetails = payload;
        if (payload && typeof payload === "object") {
          const obj = payload as Record<string, unknown>;
          if (typeof obj.error === "string") errorMessage = obj.error;
          else if (typeof obj.detail === "string") errorMessage = obj.detail;
          if (typeof obj.code === "string") errorCode = obj.code;
        }
      } catch {
        // respuesta no JSON
      }

      throw new ApiError(response.status, errorMessage, errorCode, errorDetails);
    }

    if (response.status === 204) {
      return undefined as T;
    }

    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError(
        408,
        "La solicitud excedió el tiempo de espera del servidor.",
        "TIMEOUT"
      );
    }
    throw new ApiError(
      0,
      "No se pudo conectar con el backend de MARCUS. Verifica que el servicio esté activo.",
      "NETWORK_ERROR",
      error
    );
  } finally {
    window.clearTimeout(timeoutId);
  }
}

export function getApiBaseUrl(): string {
  return API_BASE_URL;
}