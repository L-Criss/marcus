// frontend/src/features/catalog/CatalogPage.tsx
import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronLeft, ChevronRight, Search, Sparkles, Upload } from "lucide-react";
import { catalogService } from "../../services/catalogService";
import { intelligenceService } from "../../services/intelligenceService";
import { knowledgeService } from "../../services/knowledgeService";
import type { CategoryDTO, MaterialDTO } from "../../types/marcus";
import { MaterialStatusBadge } from "../../components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "../../components/ui/EmptyState";
import { CatalogImportPanel } from "../../components/catalog/CatalogImportPanel";
import { useCatalogUpload } from "../../context/CatalogUploadContext";

const PAGE_SIZE = 25;

type CatalogRow = MaterialDTO & { ai_score?: number };

function cleanTextoLargo(textoLargo?: string): string {
  if (!textoLargo) return "";
  const match = textoLargo.match(/texto\s+largo\s*:\s*([\s\S]+)/i);
  return (match ? match[1] : textoLargo).trim();
}

export default function CatalogPage() {
  const {
    syncing: uploadingCatalog,
    progressPct: uploadPct,
    progressText: uploadText,
  } = useCatalogUpload();

  const [items, setItems] = useState<CatalogRow[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [query, setQuery] = useState("");
  const [appliedQuery, setAppliedQuery] = useState("");
  const [useAiSearch, setUseAiSearch] = useState(false);
  const [showingAiResults, setShowingAiResults] = useState(false);
  const [estado, setEstado] = useState("");
  const [categoriaId, setCategoriaId] = useState("");
  const [categories, setCategories] = useState<CategoryDTO[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showImport, setShowImport] = useState(false);
  const [resumingEmbeddings, setResumingEmbeddings] = useState(false);
  const [embStatus, setEmbStatus] = useState<{
    total: number;
    completed: number;
    pending: number;
    progress_pct: number;
    is_running: boolean;
  } | null>(null);

  useEffect(() => {
    knowledgeService
      .listCategories()
      .then(setCategories)
      .catch(() => {
        // Si falla categorías, el catálogo sigue operando normalmente
      });
  }, []);

  useEffect(() => {
    let active = true;
    const checkStatus = () => {
      catalogService
        .getEmbeddingsStatus()
        .then((res) => {
          if (active) setEmbStatus(res);
        })
        .catch(() => {
          // reintenta en el siguiente ciclo
        });
    };

    checkStatus();
    const timer = window.setInterval(checkStatus, 3000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  const handleResumeEmbeddings = () => {
    setResumingEmbeddings(true);
    catalogService
      .resumeEmbeddings()
      .then(() => catalogService.getEmbeddingsStatus())
      .then((res) => setEmbStatus(res))
      .catch(() => {
        // reintenta en el siguiente ciclo
      })
      .finally(() => setResumingEmbeddings(false));
  };

  const loadMaterials = () => {
    setLoading(true);
    setError(null);

    if (useAiSearch && appliedQuery.trim().length >= 3) {
      intelligenceService
        .analyzeSingle(appliedQuery.trim(), 20)
        .then((res) => {
          const mapped: CatalogRow[] = res.resultados.map((cand) => ({
            id: cand.material_id,
            codigo: cand.codigo,
            texto_breve: cand.texto_breve,
            texto_largo: (cand as { texto_largo?: string }).texto_largo ?? "",
            texto_normalizado: "",
            unidad: cand.unidad,
            categoria_id: null,
            estado: "ACTIVE",
            atributos: {},
            ai_score: cand.final_score,
          }));
          setItems(mapped);
          setTotal(mapped.length);
          setShowingAiResults(true);
        })
        .catch((err) =>
          setError(
            err instanceof Error
              ? err.message
              : "Error ejecutando la búsqueda semántica con IA."
          )
        )
        .finally(() => setLoading(false));
      return;
    }

    setShowingAiResults(false);
    catalogService
      .list({
        q: appliedQuery,
        estado: estado || undefined,
        categoria_id: categoriaId || undefined,
        limit: PAGE_SIZE,
        offset,
      })
      .then((res) => {
        setItems(res.results);
        setTotal(res.total);
      })
      .catch((err) =>
        setError(
          err instanceof Error ? err.message : "Error cargando el catálogo."
        )
      )
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadMaterials();
  }, [appliedQuery, estado, categoriaId, offset, useAiSearch]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setOffset(0);
    setAppliedQuery(query.trim());
  };

  const catName = (cid: number | null) =>
    cid == null
      ? "—"
      : categories.find((c) => c.id === cid)?.nombre ?? `Cat #${cid}`;

  const canPrev = !showingAiResults && offset > 0;
  const canNext = !showingAiResults && offset + PAGE_SIZE < total;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {uploadingCatalog && (
        <div
          className="panel"
          style={{
            display: "flex",
            flexDirection: "column",
            gap: 8,
            borderColor: "rgba(34, 197, 94, 0.45)",
            background: "rgba(34, 197, 94, 0.05)",
          }}
        >
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              flexWrap: "wrap",
              gap: 8,
            }}
          >
            <div style={{ fontSize: 13, fontWeight: 600 }}>{uploadText}</div>
            <span
              className="mono"
              style={{
                fontSize: 14,
                fontWeight: 700,
                color: "var(--status-success)",
              }}
            >
              {uploadPct}%
            </span>
          </div>

          <div
            style={{
              width: "100%",
              height: 8,
              borderRadius: 999,
              background: "rgba(148, 163, 184, 0.2)",
              overflow: "hidden",
            }}
          >
            <div
              style={{
                width: `${uploadPct}%`,
                height: "100%",
                borderRadius: 999,
                background: "var(--status-success)",
                transition: "width 0.3s ease",
              }}
            />
          </div>
        </div>
      )}

      {embStatus && embStatus.pending > 0 && (
        <div
          className="panel"
          style={{
            display: "flex",
            flexDirection: "column",
            gap: 8,
            borderColor: "rgba(56, 189, 248, 0.45)",
            background: "rgba(56, 189, 248, 0.05)",
          }}
        >
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              flexWrap: "wrap",
              gap: 8,
            }}
          >
            <div style={{ fontSize: 13, fontWeight: 600 }}>
              {embStatus.is_running
                ? "Generando embeddings en segundo plano"
                : "Embeddings en pausa / detenidos"}{" "}
              · {embStatus.completed} / {embStatus.total} listos (
              {embStatus.pending} pendientes)
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              {!embStatus.is_running && (
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={resumingEmbeddings}
                  onClick={handleResumeEmbeddings}
                >
                  {resumingEmbeddings ? "Reanudando..." : "Reanudar"}
                </button>
              )}
              <span
                className="mono"
                style={{
                  fontSize: 14,
                  fontWeight: 700,
                  color: "var(--accent-primary)",
                }}
              >
                {embStatus.progress_pct}%
              </span>
            </div>
          </div>

          <div
            style={{
              width: "100%",
              height: 8,
              borderRadius: 999,
              background: "rgba(148, 163, 184, 0.2)",
              overflow: "hidden",
            }}
          >
            <div
              style={{
                width: `${embStatus.progress_pct}%`,
                height: "100%",
                borderRadius: 999,
                background:
                  "linear-gradient(90deg, var(--accent-primary), var(--accent-ai))",
                transition: "width 0.5s ease",
              }}
            />
          </div>
        </div>
      )}

      <div className="panel">
        <form
          onSubmit={handleSearch}
          style={{
            display: "flex",
            gap: 10,
            flexWrap: "wrap",
            alignItems: "flex-end",
          }}
        >
          <div style={{ flex: "1 1 260px" }}>
            <label className="form-label">Buscar por código o descripción</label>
            <input
              className="input"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={
                useAiSearch
                  ? 'Ej: Espárrago 5/8 x 100mm ASTM A193 B7 con 2 tuercas...'
                  : 'Ej: VALVULA, ASTM A106, MAT-001...'
              }
            />
          </div>

          <label
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 6,
              fontSize: 12,
              color: useAiSearch ? "var(--accent-ai)" : "var(--text-secondary)",
              paddingBottom: 9,
              cursor: "pointer",
              fontWeight: useAiSearch ? 600 : 400,
            }}
          >
            <input
              type="checkbox"
              checked={useAiSearch}
              onChange={(e) => {
                setOffset(0);
                setUseAiSearch(e.target.checked);
              }}
            />
            <Sparkles size={14} />
            Búsqueda IA
          </label>

          <div style={{ width: 170 }}>
            <label className="form-label">Estado</label>
            <select
              className="select"
              disabled={useAiSearch && appliedQuery.trim().length >= 3}
              value={estado}
              onChange={(e) => {
                setOffset(0);
                setEstado(e.target.value);
              }}
            >
              <option value="">Todos</option>
              <option value="ACTIVE">ACTIVE</option>
              <option value="DRAFT">DRAFT</option>
              <option value="DEPRECATED">DEPRECATED</option>
            </select>
          </div>
          <div style={{ width: 200 }}>
            <label className="form-label">Categoría</label>
            <select
              className="select"
              disabled={useAiSearch && appliedQuery.trim().length >= 3}
              value={categoriaId}
              onChange={(e) => {
                setOffset(0);
                setCategoriaId(e.target.value);
              }}
            >
              <option value="">Todas</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nombre}
                </option>
              ))}
            </select>
          </div>
          <button type="submit" className="btn btn-primary">
            {useAiSearch ? <Sparkles size={15} /> : <Search size={15} />}
            {useAiSearch ? "Buscar con IA" : "Buscar"}
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => setShowImport((prev) => !prev)}
          >
            <Upload size={15} />
            {showImport ? "Ocultar importador" : "Importar Excel"}
          </button>
        </form>
      </div>

      {showImport && (
        <CatalogImportPanel
          onImported={() => {
            setOffset(0);
            loadMaterials();
          }}
          onClose={() => setShowImport(false)}
        />
      )}

      {loading && (
        <LoadingState
          message={
            useAiSearch && appliedQuery.trim().length >= 3
              ? "Ejecutando matching semántico con IA..."
              : "Consultando maestro corporativo..."
          }
        />
      )}
      {!loading && error && <ErrorState message={error} onRetry={loadMaterials} />}

      {!loading && !error && (
        <>
          {items.length === 0 ? (
            <EmptyState
              title="No se encontraron materiales"
              description="Ajusta los filtros de búsqueda o importa materiales usando el botón 'Importar Excel'."
            />
          ) : (
            <div className="panel" style={{ padding: 0, overflow: "hidden" }}>
              <div className="table-wrap" style={{ border: "none", borderRadius: 0 }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Código</th>
                      <th>Descripción (Corta / Larga)</th>
                      <th>Unidad</th>
                      {showingAiResults ? <th>Score IA</th> : <th>Categoría</th>}
                      <th>Estado</th>
                      <th>Acción</th>
                    </tr>
                  </thead>
                  <tbody>
                    {items.map((mat) => (
                      <tr key={mat.id}>
                        <td
                          className="mono"
                          style={{ color: "var(--accent-primary)", fontWeight: 600 }}
                        >
                          {mat.codigo}
                        </td>
                        <td style={{ maxWidth: 460 }}>
                          <div style={{ fontWeight: 600, fontSize: 13.5, color: "var(--text-primary)" }}>
                            {mat.texto_breve}
                          </div>
                          {(() => {
                            const largoLimpio = cleanTextoLargo(mat.texto_largo);
                            if (!largoLimpio) return null;
                            return (
                              <div
                                style={{
                                  fontSize: 12.5,
                                  color: "var(--text-secondary)",
                                  marginTop: 4,
                                  lineHeight: 1.45,
                                }}
                              >
                                {largoLimpio}
                              </div>
                            );
                          })()}
                        </td>
                        <td className="mono">{mat.unidad}</td>
                        {showingAiResults ? (
                          <td
                            className="mono"
                            style={{
                              fontWeight: 700,
                              color:
                                (mat.ai_score ?? 0) >= 0.72
                                  ? "var(--status-success)"
                                  : "var(--status-warning)",
                            }}
                          >
                            {mat.ai_score != null ? mat.ai_score.toFixed(3) : "—"}
                          </td>
                        ) : (
                          <td>{catName(mat.categoria_id)}</td>
                        )}
                        <td>
                          <MaterialStatusBadge status={mat.estado} />
                        </td>
                        <td>
                          <Link
                            to={`/material/${mat.id}`}
                            className="btn btn-secondary btn-sm"
                          >
                            Ver ficha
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
                  {showingAiResults ? (
                    <>
                      Mostrando <strong>{items.length}</strong> coincidencias ordenadas por{" "}
                      <span style={{ color: "var(--accent-ai)" }}>Score IA</span>
                    </>
                  ) : (
                    <>
                      Mostrando {offset + 1}–{Math.min(offset + items.length, total)} de{" "}
                      <strong>{total}</strong> materiales
                    </>
                  )}
                </span>
                {!showingAiResults && (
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
                )}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}