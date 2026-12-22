// frontend/src/services/catalogService.ts
import { apiRequest } from "../api/client";
import type {
  MaterialCreatePayload,
  MaterialDTO,
  MaterialListResponse,
  MaterialUpdatePayload,
} from "../types/marcus";

export interface CatalogSearchParams {
  q?: string;
  categoria_id?: number | string;
  estado?: string;
  limit?: number;
  offset?: number;
}

export const catalogService = {
  list(params: CatalogSearchParams = {}) {
    const qs = new URLSearchParams();
    if (params.q?.trim()) qs.set("q", params.q.trim());
    if (params.categoria_id !== undefined && params.categoria_id !== "") {
      qs.set("categoria_id", String(params.categoria_id));
    }
    if (params.estado) qs.set("estado", params.estado);
    qs.set("limit", String(params.limit ?? 50));
    qs.set("offset", String(params.offset ?? 0));
    return apiRequest<MaterialListResponse>(`/catalog/materials/?${qs.toString()}`);
  },

  getById(materialId: number | string) {
    return apiRequest<MaterialDTO>(`/catalog/materials/${materialId}/`);
  },

  create(payload: MaterialCreatePayload) {
    return apiRequest<MaterialDTO>("/catalog/materials/", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  update(materialId: number | string, payload: MaterialUpdatePayload) {
    return apiRequest<MaterialDTO>(`/catalog/materials/${materialId}/`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  bulkCreate(materials: MaterialCreatePayload[]) {
    return apiRequest<{ message: string; total_created: number }>(
      "/catalog/materials/bulk/",
      {
        method: "POST",
        body: JSON.stringify({ materials }),
        timeoutMs: 120000,
      }
    );
  },

  getEmbeddingsStatus() {
    return apiRequest<{
      total: number;
      completed: number;
      pending: number;
      progress_pct: number;
      is_running: boolean;
    }>("/catalog/materials/embeddings-status/");
  },

  resumeEmbeddings() {
    return apiRequest<{
      status: string;
      pending?: number;
      message: string;
    }>("/catalog/materials/embeddings-resume/", {
      method: "POST",
    });
  },

  checkExistingCodes(codes: string[]) {
    return apiRequest<{
      existing_codes: string[];
      total_checked: number;
      total_existing: number;
    }>("/catalog/check-existing/", {
      method: "POST",
      body: JSON.stringify({ codes }),
    });
  },
};