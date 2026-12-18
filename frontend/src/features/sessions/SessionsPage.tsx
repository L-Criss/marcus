// frontend/src/features/sessions/SessionsPage.tsx
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronLeft, ChevronRight, ExternalLink, RefreshCw } from "lucide-react";
import { intelligenceService } from "../../services/intelligenceService";
import type { SessionListItem } from "../../types/marcus";
import { SessionStatusBadge } from "../../components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "../../components/ui/EmptyState";

const PAGE_SIZE = 20;

export default function SessionsPage() {
  const [items, setItems] = useState<SessionListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [tipo, setTipo] = useState("");
  const [estado, setEstado] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadSessions = () => {
    setLoading(true);
    setError(null);
    intelligenceService
      .listSessions({
        tipo: tipo || undefined,
        estado: estado || undefined,
        limit: PAGE_SIZE,
        offset,
      })
      .then((res) => {
        setItems(res.results);
        setTotal(res.total);
      })
      .catch((err) =>
        setError(
          err instanceof Error ? err.message : "Error cargando el historial de sesiones."
        )
      )
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadSessions();
  }, [tipo, estado, offset]);

  const canPrev = offset > 0;
  const canNext = offset + PAGE_SIZE < total;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div className="panel">
        <div
          style={{
            display: "flex",
            gap: 10,
            flexWrap: "wrap",
            alignItems: "flex-end",
            justifyContent: "space-between",
          }}
        >
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            <div style={{ width: 180 }}>
              <label className="form-label">Tipo</label>
              <select
                className="select"
                value={tipo}
                onChange={(e) => {
                  setOffset(0);
                  setTipo(e.target.value);
                }}
              >
                <option value="">Todos</option>
                <option value="SINGLE">SINGLE</option>
                <option value="BOM_EXCEL">BOM_EXCEL</option>
              </select>
            </div>
            <div style={{ width: 200 }}>
              <label className="form-label">Estado</label>
              <select
                className="select"
                value={estado}
                onChange={(e) => {
                  setOffset(0);
                  setEstado(e.target.value);
                }}
              >
                <option value="">Todos</option>
                <option value="PROCESSING">PROCESSING</option>
                <option value="READY_FOR_REVIEW">READY_FOR_REVIEW</option>
                <option value="CLOSED">CLOSED</option>
                <option value="FAILED">FAILED</option>
              </select>
            </div>
          </div>

          <button type="button" className="btn btn-secondary" onClick={loadSessions}>
            <RefreshCw size={14} /> Actualizar
          </button>
        </div>
      </div>

      {loading && <LoadingState message="Consultando sesiones de matching..." />}
      {!loading && error && <ErrorState message={error} onRetry={loadSessions} />}

      {!loading && !error && (
        <>
          {items.length === 0 ? (
            <EmptyState
              title="Sin sesiones registradas"
              description="Ejecuta un análisis individual o sube un archivo Excel en Matching BOM."
            />
          ) : (
            <div className="panel" style={{ padding: 0, overflow: "hidden" }}>
              <div className="table-wrap" style={{ border: "none", borderRadius: 0 }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Tipo</th>
                      <th>Archivo / Origen</th>
                      <th>Ítems</th>
                      <th>Estado</th>
                      <th>Fecha</th>
                      <th>Acción</th>
                    </tr>
                  </thead>
                  <tbody>
                    {items.map((s) => (
                      <tr key={s.session_id}>
                        <td className="mono">#{s.session_id}</td>
                        <td>
                          <span className="badge badge-neutral">{s.tipo}</span>
                        </td>
                        <td>
                          <div>{s.filename ?? "Análisis individual"}</div>
                          {s.error_detalle && (
                            <div style={{ fontSize: 11, color: "var(--status-danger)", marginTop: 2 }}>
                              {s.error_detalle}
                            </div>
                          )}
                        </td>
                        <td className="mono">{s.total_items}</td>
                        <td>
                          <SessionStatusBadge status={s.estado} />
                        </td>
                        <td className="mono" style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                          {new Date(s.fecha_creacion).toLocaleString()}
                        </td>
                        <td>
                          <Link
                            to={`/bom?session=${s.session_id}`}
                            className="btn btn-secondary btn-sm"
                          >
                            <ExternalLink size={13} /> Abrir
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  padding: "12px 16px",
                  borderTop: "1px solid var(--border-color)",
                  fontSize: 12,
                  color: "var(--text-secondary)",
                }}
              >
                <span>
                  Mostrando {offset + 1}–{Math.min(offset + items.length, total)} de{" "}
                  <strong>{total}</strong> sesiones
                </span>
                <div style={{ display: "flex", gap: 8 }}>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    disabled={!canPrev}
                    onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                  >
                    <ChevronLeft size={14} /> Anterior
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    disabled={!canNext}
                    onClick={() => setOffset(offset + PAGE_SIZE)}
                  >
                    Siguiente <ChevronRight size={14} />
                  </button>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}