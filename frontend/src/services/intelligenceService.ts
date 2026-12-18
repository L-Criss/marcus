// frontend/src/services/intelligenceService.ts
import { apiRequest } from "../api/client";
import type {
  BulkBomAsyncResponse,
  BulkBomSyncResponse,
  SessionDetailResponse,
  SessionListResponse,
  SingleAnalyzeResponse,
} from "../types/marcus";

export const intelligenceService = {
  analyzeSingle(rawDescription: string, limit = 10) {
    return apiRequest<SingleAnalyzeResponse>("/intelligence/analyze/", {
      method: "POST",
      body: JSON.stringify({ raw_description: rawDescription, limit }),
      timeoutMs: 90000,
    });
  },

  uploadBomExcel(file: File, forceAsync = false) {
    const formData = new FormData();
    formData.append("file", file);
    const qs = forceAsync ? "?async=true" : "";
    return apiRequest<BulkBomSyncResponse | BulkBomAsyncResponse>(
      `/intelligence/bulk-excel/${qs}`,
      {
        method: "POST",
        body: formData,
        timeoutMs: 180000,
      }
    );
  },

  listSessions(params?: {
    tipo?: string;
    estado?: string;
    limit?: number;
    offset?: number;
  }) {
    const qs = new URLSearchParams();
    if (params?.tipo) qs.set("tipo", params.tipo);
    if (params?.estado) qs.set("estado", params.estado);
    qs.set("limit", String(params?.limit ?? 20));
    qs.set("offset", String(params?.offset ?? 0));
    return apiRequest<SessionListResponse>(
      `/intelligence/sessions/?${qs.toString()}`
    );
  },

  getSessionDetail(sessionId: number | string) {
    return apiRequest<SessionDetailResponse>(
      `/intelligence/sessions/${sessionId}/`
    );
  },
};