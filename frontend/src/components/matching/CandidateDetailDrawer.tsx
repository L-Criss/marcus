// frontend/src/components/matching/CandidateDetailDrawer.tsx
import React from "react";
import { Check, PlusCircle, X } from "lucide-react";
import type { BomItemSummary, ScoredCandidateDTO } from "../../types/marcus";
import { DecisionStatusBadge } from "../ui/StatusBadge";
import { PricingBadge } from "../ui/PricingBadge";
import { ScoreBar } from "../ui/ScoreBar";

interface CandidateDetailDrawerProps {
  item: BomItemSummary | null;
  onClose: () => void;
  onSelectCandidate: (item: BomItemSummary, candidate: ScoredCandidateDTO, isTop1: boolean) => void;
  onRequestNewMaterial: (item: BomItemSummary) => void;
}

export const CandidateDetailDrawer: React.FC<CandidateDetailDrawerProps> = ({
  item,
  onClose,
  onSelectCandidate,
  onRequestNewMaterial,
}) => {
  if (!item) return null;

  return (
    <div className="overlay" role="dialog" aria-modal="true">
      <div className="drawer">
        <div className="drawer-header">
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <strong style={{ fontSize: 15 }}>Ítem #{item.item_id}</strong>
              <DecisionStatusBadge status={item.estado_decision} />
            </div>
            <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 2 }}>
              {item.candidates.length} candidato(s) devuelto(s) por el backend
            </div>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={onClose}
            aria-label="Cerrar panel"
          >
            <X size={16} />
          </button>
        </div>

        <div className="drawer-body">
          <div className="panel-elevated" style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            <div style={{ fontSize: 11, color: "var(--text-muted)", textTransform: "uppercase" }}>
              Descripción original BOM
            </div>
            <div style={{ fontWeight: 600 }}>{item.input_text}</div>
            {item.normalized_text && (
              <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                Normalizada: <span className="mono">{item.normalized_text}</span>
              </div>
            )}
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 4 }}>
              <span className="badge badge-ai">Categoría: {item.categoria_identificada}</span>
              <span className="badge badge-neutral">Cantidad: {item.cantidad}</span>
            </div>
            {item.atributos_extraidos && Object.keys(item.atributos_extraidos).length > 0 && (
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 6 }}>
                {Object.entries(item.atributos_extraidos).map(([k, v]) => (
                  <span key={k} className="badge badge-info mono">
                    {k}: {String(v)}
                  </span>
                ))}
              </div>
            )}
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            {item.candidates.length === 0 ? (
              <div className="alert alert-warning">
                El backend no devolvió candidatos compatibles para este ítem.
              </div>
            ) : (
              item.candidates.map((cand, idx) => {
                const isTop1 = idx === 0;
                const isSelected = item.material_seleccionado_id === cand.material_id;
                return (
                  <div
                    key={`${cand.material_id}-${idx}`}
                    className="panel"
                    style={{
                      borderColor: isSelected
                        ? "var(--status-success)"
                        : isTop1
                        ? "rgba(56, 189, 248, 0.55)"
                        : "var(--border-color)",
                      display: "flex",
                      flexDirection: "column",
                      gap: 10,
                    }}
                  >
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "flex-start",
                        gap: 10,
                        flexWrap: "wrap",
                      }}
                    >
                      <div>
                        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                          <span className="badge badge-neutral">#{idx + 1}</span>
                          <span className="mono" style={{ color: "var(--accent-primary)", fontWeight: 700 }}>
                            {cand.codigo}
                          </span>
                          {isTop1 && <span className="badge badge-info">Mejor puntuación</span>}
                          {isSelected && <span className="badge badge-success">Seleccionado</span>}
                        </div>
                        <div style={{ marginTop: 4, fontWeight: 500 }}>{cand.texto_breve}</div>
                        <div style={{ fontSize: 11, color: "var(--text-muted)" }}>
                          Unidad: {cand.unidad}
                        </div>
                      </div>
                      <div style={{ textAlign: "right" }}>
                        <div style={{ fontSize: 11, color: "var(--text-muted)" }}>Score final</div>
                        <div
                          className="mono"
                          style={{
                            fontSize: 20,
                            fontWeight: 700,
                            color:
                              cand.final_score >= 0.72
                                ? "var(--status-success)"
                                : "var(--status-warning)",
                          }}
                        >
                          {cand.final_score.toFixed(3)}
                        </div>
                      </div>
                    </div>

                    <div className="grid-2" style={{ gap: 10 }}>
                      <ScoreBar label="Semántico" value={cand.semantic_score} accent="ai" />
                      <ScoreBar label="Compatibilidad técnica" value={cand.attribute_score} />
                      <ScoreBar label="Reranking" value={cand.rerank_score} accent="primary" />
                      <ScoreBar label="Score final" value={cand.final_score} />
                    </div>

                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        gap: 10,
                        flexWrap: "wrap",
                        borderTop: "1px solid var(--border-subtle)",
                        paddingTop: 10,
                      }}
                    >
                      <PricingBadge pricing={cand.pricing_info} />
                      <button
                        type="button"
                        className="btn btn-success btn-sm"
                        onClick={() => onSelectCandidate(item, cand, isTop1)}
                      >
                        <Check size={14} />
                        {isTop1 ? "Aceptar candidato" : "Seleccionar como corrección"}
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </div>

          <div
            style={{
              borderTop: "1px solid var(--border-color)",
              paddingTop: 14,
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: 12,
              flexWrap: "wrap",
            }}
          >
            <span style={{ fontSize: 12, color: "var(--text-secondary)" }}>
              ¿Ninguno de los candidatos corresponde físicamente?
            </span>
            <button
              type="button"
              className="btn btn-danger btn-sm"
              onClick={() => onRequestNewMaterial(item)}
            >
              <PlusCircle size={14} />
              Ninguno corresponde — Solicitar nuevo material
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};