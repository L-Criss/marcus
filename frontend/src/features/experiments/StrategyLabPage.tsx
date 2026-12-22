// frontend/src/features/experiments/StrategyLabPage.tsx
import React, { useEffect, useState } from "react";
import { Activity, AlertTriangle, Cpu, Play, RefreshCw, Zap } from "lucide-react";
import {
  experimentService,
  type MatchingStrategy,
  type StrategyCompareResponse,
  type StrategyMetricsSummaryRow,
  type StrategyRunResultDTO,
} from "../../services/experimentService";

const STRATEGY_LABELS: Record<MatchingStrategy, string> = {
  funnel_hybrid: "Embudo Híbrido (pgvector + GLiNER + Reranker)",
  qwen_direct: "Qwen Directo (LLM sin Reranker)",
};

export default function StrategyLabPage() {
  const [query, setQuery] = useState("");
  const [limit, setLimit] = useState(5);
  const [loading, setLoading] = useState(false);
  const [metricsLoading, setMetricsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [comparison, setComparison] = useState<StrategyCompareResponse | null>(null);
  const [summaryRows, setSummaryRows] = useState<StrategyMetricsSummaryRow[]>([]);

  const loadMetrics = async () => {
    setMetricsLoading(true);
    try {
      const data = await experimentService.getMetricsSummary();
      setSummaryRows(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error cargando métricas.");
    } finally {
      setMetricsLoading(false);
    }
  };

  useEffect(() => {
    loadMetrics();
  }, []);

  const handleCompare = async (e: React.FormEvent) => {
    e.preventDefault();
    const clean = query.trim();
    if (clean.length < 3) {
      setError("Ingresa al menos 3 caracteres para comparar estrategias.");
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const res = await experimentService.compareStrategies(clean, limit, [
        "funnel_hybrid",
        "qwen_direct",
      ]);
      setComparison(res);
      await loadMetrics();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error ejecutando comparación.");
    } finally {
      setLoading(false);
    }
  };

  const renderStrategyCard = (stratKey: MatchingStrategy, data?: StrategyRunResultDTO) => {
    if (!data) return null;
    const t = data.telemetry;
    const stages = Object.entries(t.stage_timings_ms || {}).sort((a, b) => b[1] - a[1]);
    const maxStageMs = stages.length > 0 ? Math.max(stages[0][1], 0.01) : 1;
    const bottleneckStage = stages.length > 0 ? stages[0][0] : null;
    const profileEntries = Object.entries(t.model_profile || {});

    return (
      <div
        key={stratKey}
        className="panel"
        style={{
          display: "flex",
          flexDirection: "column",
          gap: 12,
          borderColor:
            stratKey === "funnel_hybrid"
              ? "rgba(56, 189, 248, 0.45)"
              : "rgba(167, 139, 250, 0.45)",
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-start",
            gap: 8,
            flexWrap: "wrap",
          }}
        >
          <div>
            <div style={{ fontWeight: 700, fontSize: 15 }}>
              {STRATEGY_LABELS[stratKey]}
            </div>
            <div className="mono" style={{ fontSize: 11, color: "var(--text-muted)" }}>
              sig: {t.context_signature} · sesión #{data.session_id}
            </div>
          </div>
          <span
            className="mono"
            style={{
              fontSize: 18,
              fontWeight: 700,
              color:
                t.total_latency_ms < 1000
                  ? "var(--status-success)"
                  : "var(--status-warning)",
            }}
          >
            {t.total_latency_ms.toFixed(1)} ms
          </span>
        </div>

        {/* Badges de telemetría */}
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap", fontSize: 11 }}>
          <span className="badge badge-neutral">
            RAM RSS: {t.ram_rss_mb.toFixed(1)} MB (Δ {t.ram_delta_mb.toFixed(2)} MB)
          </span>
          <span className="badge badge-neutral">CPU: {t.cpu_percent.toFixed(1)}%</span>
          {t.cache_hit && <span className="badge badge-info">CACHE HIT</span>}
          {t.canonical_filter_used && (
            <span className="badge badge-ai">
              Filtro canónico {t.canonical_fallback_used ? "(fallback global)" : "(estricto)"}
            </span>
          )}
        </div>

        {/* Perfil de modelos activo */}
        {profileEntries.length > 0 && (
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", fontSize: 11 }}>
            {profileEntries.map(([role, modelName]) => (
              <span key={role} className="badge badge-neutral mono">
                {role}: {modelName}
              </span>
            ))}
          </div>
        )}

        {/* Tiempos por etapa con barra proporcional y detección de cuello de botella */}
        {stages.length > 0 && (
          <div
            className="panel-elevated"
            style={{ padding: "10px 12px", display: "flex", flexDirection: "column", gap: 8 }}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                fontSize: 11,
                fontWeight: 600,
                color: "var(--text-secondary)",
              }}
            >
              <span>Desglose de latencia por etapa</span>
              {bottleneckStage && (
                <span style={{ display: "inline-flex", alignItems: "center", gap: 4, color: "var(--status-warning)" }}>
                  <AlertTriangle size={12} /> Cuello: {bottleneckStage}
                </span>
              )}
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              {stages.map(([stageName, ms]) => {
                const isBottleneck = stageName === bottleneckStage;
                const widthPct = Math.max(4, Math.round((ms / maxStageMs) * 100));
                return (
                  <div key={stageName} style={{ display: "flex", flexDirection: "column", gap: 2 }}>
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        fontSize: 12,
                      }}
                    >
                      <span className="mono" style={{ color: isBottleneck ? "var(--text-primary)" : "var(--text-muted)", fontWeight: isBottleneck ? 600 : 400 }}>
                        {stageName}
                      </span>
                      <span className="mono" style={{ fontWeight: 600 }}>
                        {ms.toFixed(2)} ms
                      </span>
                    </div>
                    <div className="score-bar-track">
                      <div
                        className="score-bar-fill"
                        style={{
                          width: `${widthPct}%`,
                          backgroundColor: isBottleneck
                            ? "var(--status-warning)"
                            : "var(--accent-primary)",
                        }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Resultados devueltos */}
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <div style={{ fontSize: 12, fontWeight: 600 }}>
            Top-{data.resultados.length} candidatos
          </div>
          {data.resultados.length === 0 ? (
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
              Sin candidatos devueltos por esta estrategia.
            </div>
          ) : (
            data.resultados.map((cand, idx) => (
              <div
                key={cand.material_id}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  gap: 10,
                  padding: "8px 10px",
                  borderRadius: 6,
                  border: "1px solid var(--border-subtle)",
                  fontSize: 12,
                }}
              >
                <div style={{ flex: 1 }}>
                  <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                    <span className="badge badge-neutral">#{idx + 1}</span>
                    <span className="mono" style={{ color: "var(--accent-primary)", fontWeight: 700 }}>
                      {cand.codigo}
                    </span>
                  </div>
                  <div style={{ marginTop: 2 }}>{cand.texto_breve}</div>
                </div>
                <div className="mono" style={{ fontWeight: 700, alignSelf: "center" }}>
                  {cand.final_score.toFixed(3)}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    );
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      {/* Resumen histórico de rendimiento */}
      <section className="panel" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            flexWrap: "wrap",
            gap: 8,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <Activity size={18} color="var(--accent-primary)" />
            <h2 style={{ margin: 0, fontSize: 16 }}>Rendimiento agregado por estrategia</h2>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={loadMetrics}
            disabled={metricsLoading}
          >
            <RefreshCw size={14} /> {metricsLoading ? "Actualizando..." : "Actualizar"}
          </button>
        </div>

        {summaryRows.length === 0 ? (
          <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
            Aún no hay ejecuciones registradas en <code>MatchingRunMetric</code>.
          </div>
        ) : (
          <div className="table-wrap" style={{ border: "none", borderRadius: 0 }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Estrategia</th>
                  <th>Ejecuciones</th>
                  <th>Latencia prom. (ms)</th>
                  <th>RAM Δ prom. (MB)</th>
                  <th>CPU prom. (%)</th>
                  <th>Cache Hits</th>
                  <th>Filtro canónico</th>
                  <th>Fallbacks</th>
                </tr>
              </thead>
              <tbody>
                {summaryRows.map((row) => (
                  <tr key={row.strategy}>
                    <td className="mono" style={{ fontWeight: 600 }}>
                      {row.strategy}
                    </td>
                    <td className="mono">{row.total_runs}</td>
                    <td className="mono">
                      {row.avg_latency_ms != null ? row.avg_latency_ms.toFixed(1) : "—"}
                    </td>
                    <td className="mono">
                      {row.avg_ram_delta_mb != null ? row.avg_ram_delta_mb.toFixed(2) : "—"}
                    </td>
                    <td className="mono">
                      {row.avg_cpu_percent != null ? row.avg_cpu_percent.toFixed(1) : "—"}
                    </td>
                    <td className="mono">{row.cache_hits}</td>
                    <td className="mono">{row.canonical_used}</td>
                    <td className="mono">{row.canonical_fallbacks}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Formulario comparativo */}
      <section className="panel">
        <form
          onSubmit={handleCompare}
          style={{ display: "flex", flexDirection: "column", gap: 10 }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <Zap size={16} color="var(--accent-ai)" />
            <span style={{ fontWeight: 600, fontSize: 14 }}>
              Comparación lado a lado: Embudo Híbrido vs. Qwen Directo
            </span>
          </div>
          <textarea
            className="input"
            rows={3}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder='Ej: SOCKOLET SW. 2"x1 1/2" 3000, A-105, L343-H2'
            style={{ resize: "vertical" }}
          />
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              flexWrap: "wrap",
              gap: 10,
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 12 }}>
              <Cpu size={14} color="var(--text-muted)" />
              <label htmlFor="compare-limit">Top-K candidatos:</label>
              <input
                id="compare-limit"
                type="number"
                min={1}
                max={20}
                className="input mono"
                style={{ width: 72 }}
                value={limit}
                onChange={(e) =>
                  setLimit(Math.max(1, Math.min(20, Number(e.target.value) || 5)))
                }
              />
            </div>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              <Play size={14} /> {loading ? "Comparando..." : "Ejecutar comparación"}
            </button>
          </div>
        </form>
      </section>

      {error && <div className="alert alert-error">{error}</div>}

      {/* Resultados lado a lado */}
      {comparison && (
        <div className="grid-2" style={{ gap: 16, alignItems: "start" }}>
          {renderStrategyCard("funnel_hybrid", comparison.strategies.funnel_hybrid)}
          {renderStrategyCard("qwen_direct", comparison.strategies.qwen_direct)}
        </div>
      )}
    </div>
  );
}