// frontend/src/features/learning/LearningPage.tsx
import React, { useState } from "react";
import { BrainCircuit, CheckCircle2, Database, Sparkles } from "lucide-react";
import { learningService } from "../../services/learningService";
import type { CategoryProposalDTO, DatasetSummaryDTO } from "../../types/marcus";
import { EmptyState } from "../../components/ui/EmptyState";

export default function LearningPage() {
  const [proposals, setProposals] = useState<CategoryProposalDTO[]>([]);
  const [discovering, setDiscovering] = useState(false);
  const [approvingName, setApprovingName] = useState<string | null>(null);

  const [datasetVersion, setDatasetVersion] = useState("v1.0.0");
  const [compiling, setCompiling] = useState(false);
  const [compiledResult, setCompiledResult] = useState<DatasetSummaryDTO | null>(
    null
  );

  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const handleDiscover = async () => {
    setDiscovering(true);
    setError(null);
    setSuccess(null);
    try {
      const res = await learningService.discoverCategories();
      setProposals(res);
      if (res.length === 0) {
        setSuccess("Análisis completado: no se detectaron nuevas categorías pendientes.");
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Error ejecutando descubrimiento de categorías."
      );
    } finally {
      setDiscovering(false);
    }
  };

  const handleApprove = async (proposal: CategoryProposalDTO) => {
    setApprovingName(proposal.suggested_category_name);
    setError(null);
    setSuccess(null);
    try {
      const res = await learningService.approveCategory({
        suggested_name: proposal.suggested_category_name,
        suggested_attributes: proposal.suggested_attributes,
        material_ids: proposal.material_ids,
      });
      setProposals((prev) =>
        prev.filter(
          (p) => p.suggested_category_name !== proposal.suggested_category_name
        )
      );
      setSuccess(
        `Categoría "${proposal.suggested_category_name}" aprobada (ID #${res.categoria_id}) · ${res.materiales_actualizados} materiales actualizados.`
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "No se pudo aprobar la categoría."
      );
    } finally {
      setApprovingName(null);
    }
  };

  const handleCompileDataset = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!datasetVersion.trim()) return;
    setCompiling(true);
    setError(null);
    setSuccess(null);
    try {
      const res = await learningService.compileDataset(datasetVersion.trim());
      setCompiledResult(res);
      setSuccess(
        `Dataset ${res.version} compilado correctamente (${res.total_ejemplos} ejemplos).`
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Error compilando el dataset JSONL."
      );
    } finally {
      setCompiling(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      {error && <div className="alert alert-error">{error}</div>}
      {success && <div className="alert alert-success">{success}</div>}

      <section className="panel">
        <div className="panel-header">
          <div>
            <h2 className="panel-title">
              <Database size={16} color="var(--accent-ai)" />
              Compilación de Dataset de Entrenamiento (JSONL)
            </h2>
            <p className="panel-subtitle">
              Genera una versión estructurada a partir de las decisiones auditadas
            </p>
          </div>
        </div>
        <form
          onSubmit={handleCompileDataset}
          style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "flex-end" }}
        >
          <div style={{ width: 220 }}>
            <label className="form-label">Versión del dataset</label>
            <input
              className="input mono"
              value={datasetVersion}
              onChange={(e) => setDatasetVersion(e.target.value)}
              placeholder="v1.0.0"
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={compiling}>
            <BrainCircuit size={15} />
            {compiling ? "Compilando..." : "Compilar dataset"}
          </button>
        </form>

        {compiledResult && (
          <div className="panel-elevated" style={{ marginTop: 14, display: "flex", gap: 16, flexWrap: "wrap" }}>
            <span className="badge badge-ai mono">Versión: {compiledResult.version}</span>
            <span className="badge badge-neutral">Modelo: {compiledResult.tipo_modelo}</span>
            <span className="badge badge-success mono">
              Ejemplos: {compiledResult.total_ejemplos}
            </span>
          </div>
        )}
      </section>

      <section className="panel">
        <div className="panel-header">
          <div>
            <h2 className="panel-title">
              <Sparkles size={16} color="var(--accent-primary)" />
              Descubrimiento de Categorías (DBSCAN)
            </h2>
            <p className="panel-subtitle">
              Agrupa materiales sin categoría para proponer nuevas familias técnicas
            </p>
          </div>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={handleDiscover}
            disabled={discovering}
          >
            <Sparkles size={14} />
            {discovering ? "Analizando..." : "Ejecutar descubrimiento"}
          </button>
        </div>

        {proposals.length === 0 ? (
          <EmptyState
            title="Sin propuestas activas"
            description="Haz clic en 'Ejecutar descubrimiento' para analizar materiales sin clasificar."
          />
        ) : (
          <div className="grid-2">
            {proposals.map((p) => (
              <div
                key={p.suggested_category_name}
                className="panel-elevated"
                style={{ display: "flex", flexDirection: "column", gap: 10 }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <strong style={{ color: "var(--accent-primary)" }}>
                    {p.suggested_category_name}
                  </strong>
                  <span className="badge badge-info mono">{p.total_items} ítems</span>
                </div>

                {p.suggested_attributes.length > 0 && (
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                    {p.suggested_attributes.map((attr) => (
                      <span key={attr} className="badge badge-neutral mono">
                        {attr}
                      </span>
                    ))}
                  </div>
                )}

                <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                  <div style={{ marginBottom: 4 }}>Muestras detectadas:</div>
                  <ul style={{ margin: 0, paddingLeft: 18 }}>
                    {p.sample_texts.slice(0, 3).map((txt, i) => (
                      <li key={i}>{txt}</li>
                    ))}
                  </ul>
                </div>

                <div style={{ marginTop: "auto", paddingTop: 6 }}>
                  <button
                    type="button"
                    className="btn btn-success btn-sm"
                    disabled={approvingName === p.suggested_category_name}
                    onClick={() => handleApprove(p)}
                  >
                    <CheckCircle2 size={14} />
                    {approvingName === p.suggested_category_name
                      ? "Aprobando..."
                      : "Aprobar categoría"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}