// frontend/src/services/experimentService.ts
import { apiRequest } from "../api/client";

export type MatchingStrategy = "funnel_hybrid" | "qwen_direct";

export interface TelemetryDTO {
  strategy: MatchingStrategy;
  model_profile: Record<string, string>;
  context_signature: string;
  total_latency_ms: number;
  stage_timings_ms: Record<string, number>;
  ram_rss_mb: number;
  ram_delta_mb: number;
  cpu_percent: number;
  cache_hit: boolean;
  canonical_filter_used: boolean;
  canonical_fallback_used: boolean;
  candidates_count: number;
}

export interface StrategyCandidateDTO {
  material_id: number;
  codigo: string;
  texto_breve: string;
  texto_largo?: string;
  unidad: string;
  semantic_score: number;
  attribute_score: number;
  rerank_score: number;
  final_score: number;
}

export interface StrategyRunResultDTO {
  session_id: number;
  strategy: MatchingStrategy;
  consulta: string;
  consulta_normalizada: string;
  categoria_identificada: string;
  atributos_extraidos: Record<string, unknown>;
  estado_decision: string;
  requiere_nuevo_codigo: boolean;
  telemetry: TelemetryDTO;
  resultados: StrategyCandidateDTO[];
}

export interface StrategyCompareResponse {
  raw_description: string;
  strategies: Partial<Record<MatchingStrategy, StrategyRunResultDTO>>;
}

export interface StrategyMetricsSummaryRow {
  strategy: string;
  total_runs: number;
  avg_latency_ms: number | null;
  avg_ram_delta_mb: number | null;
  avg_cpu_percent: number | null;
  cache_hits: number;
  canonical_used: number;
  canonical_fallbacks: number;
}

export const experimentService = {
  compareStrategies(
    rawDescription: string,
    limit = 5,
    strategies: MatchingStrategy[] = ["funnel_hybrid", "qwen_direct"]
  ) {
    return apiRequest<StrategyCompareResponse>("/intelligence/compare/", {
      method: "POST",
      body: JSON.stringify({
        raw_description: rawDescription,
        limit,
        strategies,
      }),
      timeoutMs: 120000,
    });
  },

  getMetricsSummary() {
    return apiRequest<StrategyMetricsSummaryRow[]>("/intelligence/metrics/");
  },
};