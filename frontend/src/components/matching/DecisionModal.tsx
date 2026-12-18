// frontend/src/components/matching/DecisionModal.tsx
import React, { useState } from "react";
import { X } from "lucide-react";
import type { ScoredCandidateDTO } from "../../types/marcus";

export interface DecisionIntent {
  mode: "ACCEPT" | "CORRECT" | "NEW_MATERIAL";
  matchingItemId?: number | null;
  queryTexto: string;
  categoriaSugerida: string;
  atributosSugeridos: Record<string, unknown>;
  topCandidate: ScoredCandidateDTO | null;
  selectedCandidate: ScoredCandidateDTO | null;
}

interface DecisionModalProps {
  intent: DecisionIntent | null;
  submitting: boolean;
  onCancel: () => void;
  onConfirm: (extra: {
    nuevoCodigoProvisional?: string;
    nuevaUnidad?: string;
  }) => void;
}

export const DecisionModal: React.FC<DecisionModalProps> = ({
  intent,
  submitting,
  onCancel,
  onConfirm,
}) => {
  const [provisionalCode, setProvisionalCode] = useState("");
  const [unit, setUnit] = useState("UND");

  if (!intent) return null;

  const isNew = intent.mode === "NEW_MATERIAL";
  const title = isNew
    ? "Solicitar creación de nuevo material"
    : intent.mode === "ACCEPT"
    ? "Confirmar aceptación de candidato"
    : "Confirmar corrección de código";

  return (
    <div className="overlay-center" role="dialog" aria-modal="true">
      <div className="modal">
        <div className="modal-header">
          <strong style={{ fontSize: 15 }}>{title}</strong>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={onCancel}
            disabled={submitting}
            aria-label="Cerrar"
          >
            <X size={16} />
          </button>
        </div>

        <div className="modal-body">
          <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
            Descripción BOM:
            <div style={{ color: "var(--text-primary)", marginTop: 4, fontWeight: 500 }}>
              {intent.queryTexto}
            </div>
          </div>

          {!isNew && intent.selectedCandidate && (
            <div className="panel-elevated" style={{ fontSize: 13 }}>
              <div style={{ fontSize: 11, color: "var(--text-secondary)" }}>
                Material seleccionado por especialista
              </div>
              <div className="mono" style={{ color: "var(--accent-primary)", fontWeight: 700, marginTop: 4 }}>
                {intent.selectedCandidate.codigo}
              </div>
              <div style={{ marginTop: 2 }}>{intent.selectedCandidate.texto_breve}</div>
              <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 4 }}>
                Unidad: {intent.selectedCandidate.unidad} · Score final:{" "}
                {intent.selectedCandidate.final_score.toFixed(3)}
              </div>
            </div>
          )}

          {isNew && (
            <>
              <div className="alert alert-warning">
                Esta acción registra la solicitud en <strong>learning</strong> y crea un borrador{" "}
                <strong>DRAFT</strong> en el maestro para revisión de gobernanza.
              </div>
              <div>
                <label className="form-label">Código provisional (opcional)</label>
                <input
                  className="input mono"
                  value={provisionalCode}
                  onChange={(e) => setProvisionalCode(e.target.value)}
                  placeholder="Ej: DRAFT-VALV-001"
                />
              </div>
              <div>
                <label className="form-label">Unidad base</label>
                <input
                  className="input"
                  value={unit}
                  onChange={(e) => setUnit(e.target.value.toUpperCase())}
                  placeholder="UND"
                />
              </div>
            </>
          )}
        </div>

        <div className="modal-footer">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={onCancel}
            disabled={submitting}
          >
            Cancelar
          </button>
          <button
            type="button"
            className={`btn ${isNew ? "btn-danger" : "btn-success"}`}
            disabled={submitting}
            onClick={() =>
              onConfirm({
                nuevoCodigoProvisional: provisionalCode.trim() || undefined,
                nuevaUnidad: unit.trim() || "UND",
              })
            }
          >
            {submitting ? "Guardando..." : "Confirmar decisión"}
          </button>
        </div>
      </div>
    </div>
  );
};