// frontend/src/features/catalog/DetailPage.tsx
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, DollarSign, Layers } from "lucide-react";
import { catalogService } from "../../services/catalogService";
import { pricingService } from "../../services/pricingService";
import type { MaterialDTO, PricingMetricsDTO } from "../../types/marcus";
import { MaterialStatusBadge } from "../../components/ui/StatusBadge";
import { PricingBadge } from "../../components/ui/PricingBadge";
import { ErrorState, LoadingState } from "../../components/ui/EmptyState";

function cleanTextoLargo(textoLargo?: string): string {
  if (!textoLargo) return "";
  const match = textoLargo.match(/texto\s+largo\s*:\s*([\s\S]+)/i);
  return (match ? match[1] : textoLargo).trim();
}

export default function DetailPage() {
  const { id } = useParams<{ id: string }>();
  const [material, setMaterial] = useState<MaterialDTO | null>(null);
  const [pricing, setPricing] = useState<PricingMetricsDTO | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    setError(null);
    Promise.all([
      catalogService.getById(id),
      pricingService.getMaterialPricing(id).catch(() => null),
    ])
      .then(([mat, price]) => {
        setMaterial(mat);
        setPricing(price);
      })
      .catch((err) =>
        setError(
          err instanceof Error ? err.message : "Material no encontrado."
        )
      )
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <LoadingState message="Cargando ficha del material..." />;
  if (error) return <ErrorState message={error} />;
  if (!material) return null;

  const attrEntries = Object.entries(material.atributos ?? {});
  const largoLimpio = cleanTextoLargo(material.texto_largo);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      <div>
        <Link to="/catalogo" className="btn btn-secondary btn-sm">
          <ArrowLeft size={14} /> Volver al catálogo
        </Link>
      </div>

      <section className="panel">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-start",
            gap: 16,
            flexWrap: "wrap",
          }}
        >
          <div style={{ flex: "1 1 420px", display: "flex", flexDirection: "column", gap: 12 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
              <span className="mono" style={{ fontSize: 16, fontWeight: 700, color: "var(--accent-primary)" }}>
                {material.codigo}
              </span>
              <MaterialStatusBadge status={material.estado} />
            </div>

            <div>
              <div
                style={{
                  fontSize: 11,
                  color: "var(--text-muted)",
                  textTransform: "uppercase",
                  letterSpacing: "0.04em",
                }}
              >
                Descripción corta
              </div>
              <h1 style={{ fontSize: 20, fontWeight: 700, margin: "4px 0 0", lineHeight: 1.35 }}>
                {material.texto_breve}
              </h1>
            </div>

            {largoLimpio && (
              <div style={{ borderTop: "1px solid var(--border-subtle)", paddingTop: 12 }}>
                <div
                  style={{
                    fontSize: 11,
                    color: "var(--text-muted)",
                    textTransform: "uppercase",
                    letterSpacing: "0.04em",
                  }}
                >
                  Descripción larga
                </div>
                <div
                  style={{
                    fontSize: 14,
                    color: "var(--text-primary)",
                    marginTop: 4,
                    lineHeight: 1.55,
                    whiteSpace: "pre-wrap",
                  }}
                >
                  {largoLimpio}
                </div>
              </div>
            )}

            {material.texto_normalizado && (
              <div style={{ borderTop: "1px solid var(--border-subtle)", paddingTop: 10 }}>
                <div
                  style={{
                    fontSize: 10,
                    color: "var(--text-muted)",
                    textTransform: "uppercase",
                    letterSpacing: "0.04em",
                  }}
                >
                  Texto normalizado (uso interno IA)
                </div>
                <div className="mono" style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 2 }}>
                  {material.texto_normalizado}
                </div>
              </div>
            )}
          </div>

          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <span className="badge badge-neutral">Unidad base: {material.unidad}</span>
            <span className="badge badge-ai">
              Categoría ID: {material.categoria_id ?? "Sin asignar"}
            </span>
          </div>
        </div>
      </section>

      <div className="grid-2">
        <section className="panel">
          <div className="panel-header">
            <h2 className="panel-title">
              <Layers size={16} color="var(--accent-primary)" />
              Atributos Técnicos
            </h2>
          </div>
          {attrEntries.length === 0 ? (
            <div style={{ fontSize: 13, color: "var(--text-secondary)" }}>
              Este material no tiene atributos técnicos registrados.
            </div>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Atributo</th>
                    <th>Valor</th>
                  </tr>
                </thead>
                <tbody>
                  {attrEntries.map(([k, v]) => (
                    <tr key={k}>
                      <td className="mono" style={{ color: "var(--text-secondary)" }}>
                        {k}
                      </td>
                      <td className="mono">{String(v)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="panel">
          <div className="panel-header">
            <h2 className="panel-title">
              <DollarSign size={16} color="var(--status-warning)" />
              Información Económica
            </h2>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <PricingBadge pricing={pricing} />

            {pricing && pricing.estado_historial !== "NO_PURCHASE_HISTORY" && (
              <div className="table-wrap">
                <table className="data-table">
                  <tbody>
                    <tr>
                      <td style={{ color: "var(--text-secondary)" }}>Último precio</td>
                      <td className="mono">
                        {pricing.ultimo_precio} {pricing.moneda}
                      </td>
                    </tr>
                    <tr>
                      <td style={{ color: "var(--text-secondary)" }}>Precio promedio</td>
                      <td className="mono">
                        {pricing.precio_promedio} {pricing.moneda}
                      </td>
                    </tr>
                    <tr>
                      <td style={{ color: "var(--text-secondary)" }}>Precio mediano</td>
                      <td className="mono">
                        {pricing.precio_mediano} {pricing.moneda}
                      </td>
                    </tr>
                    <tr>
                      <td style={{ color: "var(--text-secondary)" }}>Última compra</td>
                      <td className="mono">{pricing.fecha_ultima_compra ?? "—"}</td>
                    </tr>
                    <tr>
                      <td style={{ color: "var(--text-secondary)" }}>Unidad de compra</td>
                      <td className="mono">{pricing.unidad_compra ?? "—"}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}