// frontend/src/services/pricingService.ts
import { apiRequest } from "../api/client";
import type {
  BulkPurchaseUploadResultDTO,
  PricingMetricsDTO,
} from "../types/marcus";

export const pricingService = {
  getMaterialPricing(materialId: number | string) {
    return apiRequest<PricingMetricsDTO>(
      `/pricing/materials/${materialId}/pricing/`
    );
  },

  getBatchPricing(materialIds: number[]) {
    return apiRequest<Record<string, PricingMetricsDTO>>(
      "/pricing/materials/batch/",
      {
        method: "POST",
        body: JSON.stringify({ material_ids: materialIds }),
      }
    );
  },

  uploadPurchaseHistoryFile(file: File) {
    const formData = new FormData();
    formData.append("file", file);
    return apiRequest<BulkPurchaseUploadResultDTO>("/pricing/purchases/bulk/", {
      method: "POST",
      body: formData,
      timeoutMs: 120000,
    });
  },
};