// frontend/src/services/analyticsService.ts
import { apiRequest } from "../api/client";
import type { GlobalDashboardMetrics } from "../types/marcus";

export const analyticsService = {
  getDashboardSummary() {
    return apiRequest<GlobalDashboardMetrics>("/analytics/dashboard/summary/");
  },
};