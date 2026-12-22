// frontend/src/services/intelligenceService.ts
import { apiRequest } from "../api/client";
import type {
  BulkBomAsyncResponse,
  BulkBomSyncResponse,
  SessionDetailResponse,
  SessionListResponse,
  SingleAnalyzeResponse,
} from "../types/marcus";
import type { MatchingStrategy } from "./experimentService";

export interface BomFilterParams {
  centroFilter?: string;
  almacenFilter?: string;
  incluirSinAlmacen?: boolean;
  selectedRuleIds?: number[];
}

export const intelligenceService = {
  analyzeSingle(
    rawDescription: string,
    limit = 10,
    strategy: MatchingStrategy = "funnel_hybrid",
    filters: BomFilterParams = {}
  ) {
    const payload: Record<string, unknown> = {
      raw_description: rawDescription,
      limit,
      strategy,
    };

    if (filters.centroFilter?.trim()) {
      payload.centro_filter = filters.centroFilter.trim();
    }
    if (filters.almacenFilter?.trim()) {
      payload.almacen_filter = filters.almacenFilter.trim();
    }
    if (filters.incluirSinAlmacen !== undefined) {
      payload.incluir_sin_almacen = filters.incluirSinAlmacen;
    }
    if (filters.selectedRuleIds?.length) {
      payload.rule_ids = filters.selectedRuleIds;
    }

    return apiRequest<SingleAnalyzeResponse>("/intelligence/analyze/", {
      method: "POST",
      body: JSON.stringify(payload),
      timeoutMs: 90000,
    });
  },

  uploadBomExcel(
    file: File,
    forceAsync = false,
    strategy: MatchingStrategy = "funnel_hybrid",
    filters: BomFilterParams = {}
  ) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("strategy", strategy);

    if (filters.centroFilter?.trim()) {
      formData.append("centro_filter", filters.centroFilter.trim());
    }
    if (filters.almacenFilter?.trim()) {
      formData.append("almacen_filter", filters.almacenFilter.trim());
    }
    if (filters.incluirSinAlmacen !== undefined) {
      formData.append(
        "incluir_sin_almacen",
        String(filters.incluirSinAlmacen)
      );
    }
    if (filters.selectedRuleIds?.length) {
      formData.append("rule_ids", JSON.stringify(filters.selectedRuleIds));
    }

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