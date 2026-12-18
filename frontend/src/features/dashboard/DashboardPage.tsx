// frontend/src/features/dashboard/DashboardPage.tsx
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Boxes,
  CheckCircle2,
  Database,
  DollarSign,
  FileSpreadsheet,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { analyticsService } from "../../services/analyticsService";
import { intelligenceService } from "../../services/intelligenceService";
import type { GlobalDashboardMetrics, SessionListItem } from "../../types/marcus";
import { MetricCard } from "../../components/ui/MetricCard";
import { EmptyState, ErrorState, LoadingState } from "../../components/ui/EmptyState";
import { SessionStatusBadge } from "../../components/ui/StatusBadge";

export default function DashboardPage() {
  const [metrics, setMetrics] = useState<GlobalDashboardMetrics | null>(null);
  const [sessions, setSessions] = useState<SessionListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = () => {
    setLoading(true);
    setError(null);
    Promise.all([
      analyticsService.getDashboardSummary(),
      intelligenceService.listSessions({ limit: 5, offset: 0 }),
    ])
      .then(([m, s]) => {
        setMetrics(m);
        setSessions(s.results);
      })
      .catch((err) =>
        setError(
          err instanceof Error
            ? err.message
            : "Error cargando el resumen ejecutivo."
        )
      )
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  if (loading) return <LoadingState message="Consultando indicadores reales de MARCUS..." />;
  if (error) return <ErrorState message={error} onRetry={loadData} />;
  if (!metrics) return null;

  const { catalog_summary, pricing_coverage, matching_quality } = metrics;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <div className="grid-metrics">
        <MetricCard
          title="Materiales en Maestro"
          value={catalog_summary.total_materiales_registrados}
          subtitle={`${catalog_summary.materiales_borrador_pendientes} en borrador (DRAFT)`}
          icon={<Boxes size={18} />}
          accentColor="var(--accent-primary)"
        />
        <MetricCard
          title="Data Quality Index (DQI)"
          value={`${catalog_summary.data_quality_index.toFixed(1)}%`}
          subtitle={`${catalog_summary.total_categorias_activas} categorías activas`}
          icon={<Database size={18} />}
          accentColor="var(--status-success)"
        />
        <MetricCard
          title="Cobertura de Precios"
          value={`${pricing_coverage.cobertura_historial_porcentaje.toFixed(1)}%`}
          subtitle={`${pricing_coverage.materiales_con_historial_compras} mat. · ${pricing_coverage.total_transacciones_procesadas} OC`}
          icon={<DollarSign size={18} />}
          accentColor="var(--status-warning)"
        />
        <MetricCard
          title="Precisión Top-1 Auditada"
          value={`${matching_quality.precision_top1_porcentaje.toFixed(1)}%`}
          subtitle={`${matching_quality.aceptaciones_directas} de ${matching_quality.total_decisiones_auditadas} decisiones`}
          icon={<TrendingUp size={18} />}
          accentColor="var(--accent-ai)"
        />
      </div>

      <div className="grid-2">
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">
                <Sparkles size={16} color="var(--accent-primary)" />
                Accesos Rápidos
              </h2>
              <p className="panel-subtitle">Flujos operativos principales de catalogación</p>
            </div>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <Link to="/bom" className="panel-elevated" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", color: "var(--text-primary)" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <FileSpreadsheet size={18} color="var(--accent-primary)" />
                <div>
                  <div style={{ fontWeight: 600 }}>Procesar BOM / Análisis Individual</div>
                  <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                    Recuperación híbrida, compatibilidad técnica y revisión asistida
                  </div>
                </div>
              </div>
              <ArrowRight size={16} color="var(--text-muted)" />
            </Link>
            <Link to="/catalogo" className="panel-elevated" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", color: "var(--text-primary)" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <Boxes size={18} color="var(--status-success)" />
                <div>
                  <div style={{ fontWeight: 600 }}>Explorar Maestro de Materiales</div>
                  <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                    Consulta de códigos ACTIVE, DRAFT y DEPRECATED
                  </div>
                </div>
              </div>
              <ArrowRight size={16} color="var(--text-muted)" />
            </Link>
            <Link to="/pricing" className="panel-elevated" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", color: "var(--text-primary)" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <DollarSign size={18} color="var(--status-warning)" />
                <div>
                  <div style={{ fontWeight: 600 }}>Ingesta de Historial de Compras ERP</div>
                  <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                    Carga masiva CSV/Excel de precios históricos
                  </div>
                </div>
              </div>
              <ArrowRight size={16} color="var(--text-muted)" />
            </Link>
          </div>
        </section>

        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">
                <CheckCircle2 size={16} color="var(--accent-ai)" />
                Últimas Sesiones de Matching
              </h2>
              <p className="panel-subtitle">Trazabilidad reciente registrada en el backend</p>
            </div>
            <Link to="/sesiones" className="btn btn-secondary btn-sm">
              Ver todas
            </Link>
          </div>

          {sessions.length === 0 ? (
            <EmptyState
              title="Sin sesiones registradas"
              description="Ejecuta un análisis individual o carga un BOM en /bom para comenzar."
            />
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Tipo</th>
                    <th>Archivo / Consulta</th>
                    <th>Ítems</th>
                    <th>Estado</th>
                  </tr>
                </thead>
                <tbody>
                  {sessions.map((s) => (
                    <tr key={s.session_id}>
                      <td className="mono">#{s.session_id}</td>
                      <td>
                        <span className="badge badge-neutral">{s.tipo}</span>
                      </td>
                      <td>{s.filename ?? "Análisis individual"}</td>
                      <td className="mono">{s.total_items}</td>
                      <td>
                        <SessionStatusBadge status={s.estado} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}