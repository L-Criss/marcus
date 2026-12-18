// frontend/src/features/catalog/CatalogPage.tsx
import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronLeft, ChevronRight, Search } from "lucide-react";
import { catalogService } from "../../services/catalogService";
import { knowledgeService } from "../../services/knowledgeService";
import type { CategoryDTO, MaterialDTO } from "../../types/marcus";
import { MaterialStatusBadge } from "../../components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "../../components/ui/EmptyState";

const PAGE_SIZE = 25;

export default function CatalogPage() {
  const [items, setItems] = useState<MaterialDTO[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [query, setQuery] = useState("");
  const [appliedQuery, setAppliedQuery] = useState("");
  const [estado, setEstado] = useState("");
  const [categoriaId, setCategoriaId] = useState("");
  const [categories, setCategories] = useState<CategoryDTO[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    knowledgeService
      .listCategories()
      .then(setCategories)
      .catch(() => {
        // Si falla categorías, el catálogo sigue operando normalmente
      });
  }, []);

  const loadMaterials = () => {
    setLoading(true);
    setError(null);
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
  }, [appliedQuery, estado, categoriaId, offset]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setOffset(0);
    setAppliedQuery(query.trim());
  };

  const catName = (cid: number | null) =>
    cid == null
      ? "—"
      : categories.find((c) => c.id === cid)?.nombre ?? `Cat #${cid}`;

  const canPrev = offset > 0;
  const canNext = offset + PAGE_SIZE < total;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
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
              placeholder="Ej: VALVULA, ASTM A106, MAT-001..."
            />
          </div>
          <div style={{ width: 170 }}>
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
              <option value="ACTIVE">ACTIVE</option>
              <option value="DRAFT">DRAFT</option>
              <option value="DEPRECATED">DEPRECATED</option>
            </select>
          </div>
          <div style={{ width: 200 }}>
            <label className="form-label">Categoría</label>
            <select
              className="select"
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
            <Search size={15} />
            Buscar
          </button>
        </form>
      </div>

      {loading && <LoadingState message="Consultando maestro corporativo..." />}
      {!loading && error && <ErrorState message={error} onRetry={loadMaterials} />}

      {!loading && !error && (
        <>
          {items.length === 0 ? (
            <EmptyState
              title="No se encontraron materiales"
              description="Ajusta los filtros de búsqueda o registra materiales en el catálogo."
            />
          ) : (
            <div className="panel" style={{ padding: 0, overflow: "hidden" }}>
              <div className="table-wrap" style={{ border: "none", borderRadius: 0 }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Código</th>
                      <th>Descripción Original</th>
                      <th>Unidad</th>
                      <th>Categoría</th>
                      <th>Estado</th>
                      <th>Acción</th>
                    </tr>
                  </thead>
                  <tbody>
                    {items.map((mat) => (
                      <tr key={mat.id}>
                        <td className="mono" style={{ color: "var(--accent-primary)", fontWeight: 600 }}>
                          {mat.codigo}
                        </td>
                        <td>
                          <div>{mat.texto_breve}</div>
                          {mat.texto_normalizado &&
                            mat.texto_normalizado !== mat.texto_breve && (
                              <div
                                className="mono"
                                style={{
                                  fontSize: 11,
                                  color: "var(--text-muted)",
                                  marginTop: 2,
                                }}
                              >
                                {mat.texto_normalizado}
                              </div>
                            )}
                        </td>
                        <td className="mono">{mat.unidad}</td>
                        <td>{catName(mat.categoria_id)}</td>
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
                  Mostrando {offset + 1}–{Math.min(offset + items.length, total)} de{" "}
                  <strong>{total}</strong> materiales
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