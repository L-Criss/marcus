// frontend/src/components/ui/PricingBadge.tsx
import React from "react";
import { AlertCircle, CheckCircle2, Info } from "lucide-react";
import type { PricingMetricsDTO } from "../../types/marcus";

interface PricingBadgeProps {
  pricing?: PricingMetricsDTO | null;
  compact?: boolean;
}

export const PricingBadge: React.FC<PricingBadgeProps> = ({
  pricing,
  compact = false,
}) => {
  if (!pricing || pricing.estado_historial === "NO_PURCHASE_HISTORY") {
    const ref = pricing?.referencia_familia;
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
        <span className="badge badge-neutral" title="Sin historial de compras registrado">
          <Info size={12} />
          Sin historial de compras
        </span>
        {!compact && ref && (
          <span style={{ fontSize: 11, color: "var(--text-secondary)" }}>
            Ref. familia ({ref.total_muestras_familia} muestras):{" "}
            <strong className="mono">
              {ref.precio_min_familia} – {ref.precio_max_familia}
            </strong>{" "}
            (med. {ref.precio_mediano_familia})
          </span>
        )}
      </div>
    );
  }

  const isHigh = pricing.estado_historial === "AVAILABLE_HIGH_CONFIDENCE";
  const priceText =
    pricing.precio_sugerido != null
      ? `${pricing.precio_sugerido} ${pricing.moneda ?? "USD"}`
      : "N/D";

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
      <span
        className={`badge ${isHigh ? "badge-success" : "badge-warning"}`}
        title={
          isHigh
            ? "Historial con confianza alta"
            : "Historial con confianza limitada"
        }
      >
        {isHigh ? <CheckCircle2 size={12} /> : <AlertCircle size={12} />}
        <span className="mono">{priceText}</span>
        {!compact && (
          <span>({isHigh ? "Conf. alta" : "Conf. limitada"})</span>
        )}
      </span>
      {!compact && (
        <span style={{ fontSize: 11, color: "var(--text-secondary)" }}>
          {pricing.total_registros} OC · conf.{" "}
          {Math.round(pricing.nivel_confianza * 100)}%
        </span>
      )}
    </div>
  );
};