// frontend/src/features/pricing/PricingPage.tsx
import React, { useRef, useState } from "react";
import { Boxes, CheckCircle2, DollarSign, Search, Upload } from "lucide-react";
import { pricingService } from "../../services/pricingService";
import { catalogService } from "../../services/catalogService";
import {
  buildPricingCsvFile,
  extractUniqueMaterials,
  parseErpHistoryExcel,
  type ErpHistoryRow,
  type UniqueMaterialPayload,
} from "../../utils/erpExcelAdapter";
import type {
  BulkPurchaseUploadResultDTO,
  PricingMetricsDTO,
} from "../../types/marcus";
import { PricingBadge } from "../../components/ui/PricingBadge";

export default function PricingPage() {
  // Estado importador ERP unificado
  const [erpFile, setErpFile] = useState<File | null>(null);
  const [erpRows, setErpRows] = useState<ErpHistoryRow[]>([]);
  const [uniqueMaterials, setUniqueMaterials] = useState<UniqueMaterialPayload[]>([]);
  const [parsingErp, setParsingErp] = useState(false);

  const [syncingMaster, setSyncingMaster] = useState(false);
  const [masterSyncMsg, setMasterSyncMsg] = useState<string | null>(null);

  const [uploadingPurchases, setUploadingPurchases] = useState(false);
  const [uploadResult, setUploadResult] =
    useState<BulkPurchaseUploadResultDTO | null>(null);

  // Estado consulta puntual
  const [materialIdQuery, setMaterialIdQuery] = useState("");
  const [lookupLoading, setLookupLoading] = useState(false);
  const [lookupResult, setLookupResult] = useState<PricingMetricsDTO | null>(
    null
  );

  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const validPurchaseCount = erpRows.filter((r) => r.tiene_pedido).length;
  const skippedPurchaseCount = erpRows.length - validPurchaseCount;

  const handleSelectErpFile = async (selected: File | null) => {
    setError(null);
    setMasterSyncMsg(null);
    setUploadResult(null);
    setErpRows([]);
    setUniqueMaterials([]);
    setErpFile(selected);
    if (!selected) return;

    if (!selected.name.toLowerCase().endsWith(".xlsx")) {
      setError("Para la lectura automática ERP selecciona un archivo .xlsx.");
      return;
    }

    setParsingErp(true);
    try {
      const parsed = await parseErpHistoryExcel(selected);
      setErpRows(parsed);
      setUniqueMaterials(extractUniqueMaterials(parsed));
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No se pudo leer el archivo Excel ERP."
      );
    } finally {
      setParsingErp(false);
    }
  };

  const handleSyncMasterOnlyNew = async () => {
    if (uniqueMaterials.length === 0) return;
    setSyncingMaster(true);
    setError(null);
    setMasterSyncMsg(null);
    try {
      // Traer códigos existentes paginando de 200 en 200
      const existingCodes = new Set<string>();
      let offset = 0;
      const limit = 200;
      while (true) {
        const res = await catalogService.list({ limit, offset });
        for (const m of res.results) {
          existingCodes.add(String(m.codigo).trim());
        }
        if (offset + res.results.length >= res.total || res.results.length === 0) {
          break;
        }
        offset += limit;
      }

      const onlyNew = uniqueMaterials.filter(
        (m) => !existingCodes.has(m.codigo.trim())
      );

      if (onlyNew.length === 0) {
        setMasterSyncMsg(
          `Todos los ${uniqueMaterials.length} materiales únicos ya existen en la base de datos.`
        );
        return;
      }

      const created = await catalogService.bulkCreate(onlyNew);
      setMasterSyncMsg(
        `Master sincronizado: ${created.total_created} materiales nuevos creados (${
          uniqueMaterials.length - onlyNew.length
        } ya existían).`
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Error sincronizando materiales nuevos en el catálogo."
      );
    } finally {
      setSyncingMaster(false);
    }
  };

  const handleUploadNormalizedPurchases = async () => {
    if (validPurchaseCount === 0) {
      setError("No hay filas con Pedido de Compra y Precio > 0 para subir.");
      return;
    }
    setUploadingPurchases(true);
    setError(null);
    setUploadResult(null);
    try {
      const csvFile = buildPricingCsvFile(erpRows);
      const res = await pricingService.uploadPurchaseHistoryFile(csvFile);
      setUploadResult(res);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Error subiendo el historial de compras normalizado."
      );
    } finally {
      setUploadingPurchases(false);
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
      {masterSyncMsg && <div className="alert alert-success">{masterSyncMsg}</div>}

      <div className="grid-2">
        <section className="panel" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="panel-header" style={{ marginBottom: 0 }}>
            <div>
              <h2 className="panel-title">
                <Upload size={16} color="var(--accent-primary)" />
                Importador Unificado ERP (Master + Compras)
              </h2>
              <p className="panel-subtitle">
                Lee el historial SAP/ERP (.xlsx), extrae materiales únicos y normaliza las compras
              </p>
            </div>
          </div>

          <div className="dropzone" onClick={() => inputRef.current?.click()}>
            <DollarSign size={24} color="var(--status-warning)" style={{ marginBottom: 6 }} />
            <div style={{ fontWeight: 600 }}>
              {erpFile ? erpFile.name : "Haz clic para seleccionar historioal_compras.XLSX"}
            </div>
            <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 4 }}>
              {parsingErp
                ? "Analizando columnas del archivo..."
                : erpFile
                ? `${(erpFile.size / 1024).toFixed(1)} KB`
                : "Detecta automáticamente Material, Texto breve, Texto de Pedido, Centro, Almacén y Pedido"}
            </div>
            <input
              ref={inputRef}
              type="file"
              accept=".xlsx"
              hidden
              onChange={(e) => handleSelectErpFile(e.target.files?.[0] ?? null)}
            />
          </div>

          {erpRows.length > 0 && (
            <>
              <div className="grid-2" style={{ gap: 10 }}>
                <div className="panel-elevated">
                  <div style={{ fontSize: 11, color: "var(--text-muted)" }}>FILAS LEÍDAS</div>
                  <div className="mono" style={{ fontSize: 20, fontWeight: 700 }}>{erpRows.length}</div>
                </div>
                <div className="panel-elevated">
                  <div style={{ fontSize: 11, color: "var(--text-muted)" }}>MATERIALES ÚNICOS</div>
                  <div className="mono" style={{ fontSize: 20, fontWeight: 700, color: "var(--accent-primary)" }}>
                    {uniqueMaterials.length}
                  </div>
                </div>
                <div className="panel-elevated">
                  <div style={{ fontSize: 11, color: "var(--text-muted)" }}>COMPRAS VÁLIDAS</div>
                  <div className="mono" style={{ fontSize: 20, fontWeight: 700, color: "var(--status-success)" }}>
                    {validPurchaseCount}
                  </div>
                </div>
                <div className="panel-elevated">
                  <div style={{ fontSize: 11, color: "var(--text-muted)" }}>OMITIDAS (SIN PEDIDO)</div>
                  <div className="mono" style={{ fontSize: 20, fontWeight: 700, color: "var(--status-warning)" }}>
                    {skippedPurchaseCount}
                  </div>
                </div>
              </div>

              <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={syncingMaster}
                  onClick={handleSyncMasterOnlyNew}
                >
                  <Boxes size={15} />
                  {syncingMaster ? "Sincronizando..." : "1. Sincronizar Master (solo nuevos)"}
                </button>
                <button
                  type="button"
                  className="btn btn-primary"
                  disabled={uploadingPurchases || validPurchaseCount === 0}
                  onClick={handleUploadNormalizedPurchases}
                >
                  <CheckCircle2 size={15} />
                  {uploadingPurchases ? "Subiendo compras..." : "2. Subir Historial de Compras"}
                </button>
              </div>
            </>
          )}

          {uploadResult && (
            <div className="alert alert-success" style={{ flexDirection: "column", gap: 6 }}>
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