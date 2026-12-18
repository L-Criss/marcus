// frontend/src/features/knowledge/KnowledgePage.tsx
import React, { useEffect, useState } from "react";
import { BookOpen, Plus } from "lucide-react";
import { knowledgeService } from "../../services/knowledgeService";
import type { CategoryDTO, SynonymDTO } from "../../types/marcus";
import { ErrorState, LoadingState } from "../../components/ui/EmptyState";

export default function KnowledgePage() {
  const [categories, setCategories] = useState<CategoryDTO[]>([]);
  const [synonyms, setSynonyms] = useState<SynonymDTO[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [catName, setCatName] = useState("");
  const [catSchema, setCatSchema] = useState("{}");

  const [termino, setTermino] = useState("");
  const [equivalente, setEquivalente] = useState("");

  const loadAll = () => {
    setLoading(true);
    setError(null);
    Promise.all([
      knowledgeService.listCategories(),
      knowledgeService.listSynonyms(),
    ])
      .then(([cats, syns]) => {
        setCategories(cats);
        setSynonyms(syns);
      })
      .catch((err) =>
        setError(
          err instanceof Error
            ? err.message
            : "Error cargando el módulo de conocimiento."
        )
      )
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleAddCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    let parsed: Record<string, unknown> = {};
    try {
      parsed = JSON.parse(catSchema || "{}");
    } catch {
      setError("El esquema de atributos debe ser un JSON válido.");
      return;
    }
    try {
      const created = await knowledgeService.createCategory({
        nombre: catName.trim(),
        schema_atributos: parsed,
      });
      setCategories((prev) => [...prev, created]);
      setCatName("");
      setCatSchema("{}");
      setSuccess(`Categoría "${created.nombre}" creada correctamente.`);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "No se pudo crear la categoría."
      );
    }
  };

  const handleAddSynonym = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!termino.trim() || !equivalente.trim()) return;
    setError(null);
    setSuccess(null);
    try {
      const created = await knowledgeService.createSynonym({
        termino: termino.trim(),
        equivalente: equivalente.trim(),
      });
      setSynonyms((prev) => [...prev, created]);
      setTermino("");
      setEquivalente("");
      setSuccess(`Sinónimo "${created.termino}" → "${created.equivalente}" registrado.`);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "No se pudo crear el sinónimo."
      );
    }
  };

  if (loading) return <LoadingState message="Cargando taxonomía y diccionario..." />;
  if (error && categories.length === 0) return <ErrorState message={error} onRetry={loadAll} />;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      {error && <div className="alert alert-error">{error}</div>}
      {success && <div className="alert alert-success">{success}</div>}

      <div className="grid-2">
        <section className="panel" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="panel-header" style={{ marginBottom: 0 }}>
            <h2 className="panel-title">
              <BookOpen size={16} color="var(--accent-primary)" />
              Categorías ({categories.length})
            </h2>
          </div>

          <form onSubmit={handleAddCategory} style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <input
              className="input"
              value={catName}
              onChange={(e) => setCatName(e.target.value)}
              placeholder="Nombre de categoría (ej: VALVULAS)"
              required
            />
            <textarea
              className="textarea mono"
              rows={2}
              value={catSchema}
              onChange={(e) => setCatSchema(e.target.value)}
              placeholder='{"diametro": "string", "clase": "string"}'
            />
            <button type="submit" className="btn btn-primary btn-sm" style={{ alignSelf: "flex-start" }}>
              <Plus size={14} /> Agregar categoría
            </button>
          </form>

          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Nombre</th>
                  <th>Atributos</th>
                </tr>
              </thead>
              <tbody>
                {categories.map((c) => (
                  <tr key={c.id}>
                    <td className="mono">#{c.id}</td>
                    <td style={{ fontWeight: 600 }}>{c.nombre}</td>
                    <td className="mono" style={{ fontSize: 11, color: "var(--text-secondary)" }}>
                      {Object.keys(c.schema_atributos ?? {}).join(", ") || "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="panel" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="panel-header" style={{ marginBottom: 0 }}>
            <h2 className="panel-title">
              <BookOpen size={16} color="var(--accent-ai)" />
              Diccionario de Sinónimos ({synonyms.length})
            </h2>
          </div>

          <form onSubmit={handleAddSynonym} style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <input
              className="input"
              style={{ flex: 1 }}
              value={termino}
              onChange={(e) => setTermino(e.target.value)}
              placeholder="Término (ej: VLV)"
              required
            />
            <input
              className="input"
              style={{ flex: 1 }}
              value={equivalente}
              onChange={(e) => setEquivalente(e.target.value)}
              placeholder="Equivalente (ej: VALVULA)"
              required
            />
            <button type="submit" className="btn btn-primary btn-sm">
              <Plus size={14} /> Agregar
            </button>
          </form>

          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Término</th>
                  <th>Equivalente</th>
                </tr>
              </thead>
              <tbody>
                {synonyms.map((s, i) => (
                  <tr key={s.id ?? `${s.termino}-${i}`}>
                    <td className="mono">{s.termino}</td>
                    <td className="mono" style={{ color: "var(--accent-primary)" }}>
                      {s.equivalente}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  );
}