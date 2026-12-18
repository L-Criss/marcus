// frontend/src/features/pricing/PricingPage.tsx
import React, { useRef, useState } from "react";
import { DollarSign, Search, Upload } from "lucide-react";
import { pricingService } from "../../services/pricingService";
import type {
  BulkPurchaseUploadResultDTO,
  PricingMetricsDTO,
} from "../../types/marcus";
import { PricingBadge } from "../../components/ui/PricingBadge";

export default function PricingPage() {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] =
    useState<BulkPurchaseUploadResultDTO | null>(null);

  const [materialIdQuery, setMaterialIdQuery] = useState("");
  const [lookupLoading, setLookupLoading] = useState(false);
  const [lookupResult, setLookupResult] = useState<PricingMetricsDTO | null>(
    null
  );

  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setUploading(true);
    setError(null);
    setUploadResult(null);
    try {
      const res = await pricingService.uploadPurchaseHistoryFile(file);
      setUploadResult(res);
      setFile(null);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Error cargando el archivo de compras ERP."
      );
    } finally {
      setUploading(false);
    }
  };

  const handleLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    const id = materialIdQuery.trim();
    if (!id) return;
    setLookupLoading(true);
    setError(null);
    setLookupResult(null);
    try {
      const res = await pricingService.getMaterialPricing(id);
      setLookupResult(res);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No se pudo consultar el historial de precios para ese ID."
      );
    } finally {
      setLookupLoading(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      {error && <div className="alert alert-error">{error}</div>}

      <div className="grid-2">
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">
                <Upload size={16} color="var(--accent-primary)" />
                Carga Masiva de Compras ERP
              </h2>
              <p className="panel-subtitle">
                Formatos soportados: .csv, .xlsx (ordenes de compra históricas)
              </p>
            </div>
          </div>

          <form onSubmit={handleUpload} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div className="dropzone" onClick={() => inputRef.current?.click()}>
              <DollarSign size={24} color="var(--status-warning)" style={{ marginBottom: 6 }} />
              <div style={{ fontWeight: 600 }}>
                {file ? file.name : "Haz clic para seleccionar archivo CSV o Excel"}
              </div>
              <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 4 }}>
                {file
                  ? `${(file.size / 1024).toFixed(1)} KB`
                  : "Columnas típicas: codigo, precio, moneda, fecha_compra, unidad"}
              </div>
              <input
                ref={inputRef}
                type="file"
                accept=".csv,.xlsx,.xls"
                hidden
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              />
            </div>

            <button type="submit" className="btn btn-primary" disabled={!file || uploading}>
              <Upload size={15} />
              {uploading ? "Cargando registros..." : "Subir historial de compras"}
            </button>
          </form>

          {uploadResult && (
            <div className="alert alert-success" style={{ marginTop: 14, flexDirection: "column", gap: 6 }}>
              <div>
                <strong>Ingesta completada:</strong> {uploadResult.total_insertados} de{" "}
                {uploadResult.total_recibidos} registros insertados.
              </div>
              {uploadResult.codigos_no_encontrados.length > 0 && (
                <div style={{ fontSize: 12 }}>
                  Códigos no encontrados en el maestro ({uploadResult.codigos_no_encontrados.length}):{" "}
                  <span className="mono">
                    {uploadResult.codigos_no_encontrados.slice(0, 10).join(", ")}
                    {uploadResult.codigos_no_encontrados.length > 10 ? "..." : ""}
                  </span>
                </div>
              )}
            </div>
          )}
        </section>

        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">
                <Search size={16} color="var(--status-warning)" />
                Consulta Puntual por Material ID
              </h2>
              <p className="panel-subtitle">
                Verifica estado de historial, confianza y referencia de familia
              </p>
            </div>
          </div>

          <form onSubmit={handleLookup} style={{ display: "flex", gap: 10 }}>
            <input
              className="input mono"
              value={materialIdQuery}
              onChange={(e) => setMaterialIdQuery(e.target.value)}
              placeholder="Ej: 42"
            />
            <button type="submit" className="btn btn-secondary" disabled={lookupLoading}>
              <Search size={14} />
              {lookupLoading ? "Consultando..." : "Consultar"}
            </button>
          </form>

          {lookupResult && (
            <div style={{ marginTop: 16, display: "flex", flexDirection: "column", gap: 12 }}>
              <PricingBadge pricing={lookupResult} />
              <div className="table-wrap">
                <table className="data-table">
                  <tbody>
                    <tr>
                      <td style={{ color: "var(--text-secondary)" }}>Material ID</td>
                      <td className="mono">{lookupResult.material_id}</td>
                    </tr>
                    <tr>
                      <td style={{ color: "var(--text-secondary)" }}>Último precio</td>
                      <td className="mono">
                        {lookupResult.ultimo_precio != null
                          ? `${lookupResult.ultimo_precio} ${lookupResult.moneda ?? ""}`
                          : "—"}
                      </td>
                    </tr>
                    <tr>
                      <td style={{ color: "var(--text-secondary)" }}>Precio sugerido</td>
                      <td className="mono">
                        {lookupResult.precio_sugerido != null
                          ? `${lookupResult.precio_sugerido} ${lookupResult.moneda ?? ""}`
                          : "—"}
                      </td>
                    </tr>
                    <tr>
                      <td style={{ color: "var(--text-secondary)" }}>Total registros OC</td>
                      <td className="mono">{lookupResult.total_registros}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}