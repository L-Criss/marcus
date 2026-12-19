// frontend/src/features/pricing/PricingPage.tsx
import React, { useRef, useState } from "react";
import { Boxes, CheckCircle2, DollarSign, Search, Sparkles, Upload } from "lucide-react";
import { pricingService } from "../../services/pricingService";
import { catalogService } from "../../services/catalogService";
import { intelligenceService } from "../../services/intelligenceService";
import {
  buildPricingCsvFile,
  extractUniqueMaterials,
  parseErpHistoryExcel,
  type ErpHistoryRow,
  type UniqueMaterialPayload,
} from "../../utils/erpExcelAdapter";
import type {
  BulkPurchaseUploadResultDTO,
  MaterialDTO,
  PricingMetricsDTO,
} from "../../types/marcus";
import { PricingBadge } from "../../components/ui/PricingBadge";
import { useCatalogUpload } from "../../context/CatalogUploadContext";

const PURCHASE_BATCH_SIZE = 500;

interface LookupCandidate {
  id: number;
  codigo: string;
  texto_breve: string;
  ai_score?: number;
}

export default function PricingPage() {
  const {
    syncing: syncingMaster,
    progressPct: masterPct,
    progressText: masterText,
    error: masterError,
    success: masterSuccess,
    startUpload: startMasterUpload,
    clearMessages: clearMasterMessages,
  } = useCatalogUpload();

  // Estado importador ERP unificado
  const [erpFile, setErpFile] = useState<File | null>(null);
  const [erpRows, setErpRows] = useState<ErpHistoryRow[]>([]);
  const [uniqueMaterials, setUniqueMaterials] = useState<UniqueMaterialPayload[]>([]);
  const [parsingErp, setParsingErp] = useState(false);

  // Estado barra de progreso para subida de compras (CSV por lotes)
  const [uploadingPurchases, setUploadingPurchases] = useState(false);
  const [purchasePct, setPurchasePct] = useState(0);
  const [purchaseText, setPurchaseText] = useState("");
  const [uploadResult, setUploadResult] =
    useState<BulkPurchaseUploadResultDTO | null>(null);

  // Estado consulta puntual por Código o Descripción (IA)
  const [lookupQuery, setLookupQuery] = useState("");
  const [useAiLookup, setUseAiLookup] = useState(false);
  const [lookupLoading, setLookupLoading] = useState(false);
  const [lookupCandidates, setLookupCandidates] = useState<LookupCandidate[]>([]);
  const [selectedMaterial, setSelectedMaterial] = useState<LookupCandidate | null>(null);
  const [lookupResult, setLookupResult] = useState<PricingMetricsDTO | null>(null);

  const [localError, setLocalError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const error = localError || masterError;
  const validPurchaseCount = erpRows.filter((r) => r.tiene_pedido).length;
  const skippedPurchaseCount = erpRows.length - validPurchaseCount;
  const isMasterCompleted = !syncingMaster && masterPct === 100 && uniqueMaterials.length > 0;
  const isPurchasesCompleted = !uploadingPurchases && purchasePct === 100 && uploadResult !== null;

  const handleSelectErpFile = async (selected: File | null) => {
    setLocalError(null);
    clearMasterMessages();
    setUploadResult(null);
    setPurchasePct(0);
    setPurchaseText("");
    setErpRows([]);
    setUniqueMaterials([]);
    setErpFile(selected);
    if (!selected) return;

    if (!selected.name.toLowerCase().endsWith(".xlsx")) {
      setLocalError("Para la lectura automática ERP selecciona un archivo .xlsx.");
      return;
    }

    setParsingErp(true);
    try {
      const parsed = await parseErpHistoryExcel(selected);
      setErpRows(parsed);
      setUniqueMaterials(extractUniqueMaterials(parsed));
    } catch (err) {
      setLocalError(
        err instanceof Error
          ? err.message
          : "No se pudo leer el archivo Excel ERP."
      );
    } finally {
      setParsingErp(false);
    }
  };

  const handleSyncMasterOnlyNew = () => {
    if (uniqueMaterials.length === 0) return;
    setLocalError(null);
    startMasterUpload(uniqueMaterials);
  };

  const handleUploadNormalizedPurchases = async () => {
    const validRows = erpRows.filter((r) => r.tiene_pedido);
    if (validRows.length === 0) {
      setLocalError("No hay filas con Pedido de Compra y Precio > 0 para subir.");
      return;
    }

    setUploadingPurchases(true);
    setLocalError(null);
    setUploadResult(null);
    setPurchasePct(0);
    setPurchaseText("Preparando lotes de historial de compras...");

    const totalBatches = Math.ceil(validRows.length / PURCHASE_BATCH_SIZE);
    let totalRecibidos = 0;
    let totalInsertados = 0;
    let processed = 0;
    const codigosNoEncontrados = new Set<string>();

    try {
      for (let i = 0; i < totalBatches; i++) {
        const chunk = validRows.slice(
          i * PURCHASE_BATCH_SIZE,
          (i + 1) * PURCHASE_BATCH_SIZE
        );
        setPurchaseText(
          `Subiendo compras lote ${i + 1} de ${totalBatches} (${processed} / ${validRows.length})...`
        );

        const csvFile = buildPricingCsvFile(chunk);
        const res = await pricingService.uploadPurchaseHistoryFile(csvFile);

        totalRecibidos += res.total_recibidos;
        totalInsertados += res.total_insertados;
        res.codigos_no_encontrados.forEach((c) => codigosNoEncontrados.add(c));

        processed += chunk.length;
        setPurchasePct(Math.round((processed / validRows.length) * 100));
      }

      setUploadResult({
        total_recibidos: totalRecibidos,
        total_insertados: totalInsertados,
        codigos_no_encontrados: Array.from(codigosNoEncontrados),
      });
      setPurchaseText("Historial de compras cargado al 100%.");
    } catch (err) {
      setLocalError(
        err instanceof Error
          ? `Error tras procesar ${processed} compras: ${err.message}`
          : "Error subiendo el historial de compras normalizado."
      );
    } finally {
      setUploadingPurchases(false);
    }
  };

  const fetchPricingForMaterial = async (mat: LookupCandidate) => {
    setSelectedMaterial(mat);
    setLookupLoading(true);
    setLocalError(null);
    setLookupResult(null);
    try {
      const res = await pricingService.getMaterialPricing(String(mat.id));
      setLookupResult(res);
    } catch (err) {
      setLocalError(
        err instanceof Error
          ? err.message
          : `No se pudo consultar el historial de precios para ${mat.codigo}.`
      );
    } finally {
      setLookupLoading(false);
    }
  };

  const handleLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    const q = lookupQuery.trim();
    if (!q) return;

    setLookupLoading(true);
    setLocalError(null);
    setLookupResult(null);
    setLookupCandidates([]);
    setSelectedMaterial(null);

    try {
      let candidates: LookupCandidate[] = [];

      if (useAiLookup && q.length >= 3) {
        const res = await intelligenceService.analyzeSingle(q, 5);
        candidates = res.resultados.map((cand) => ({
          id: cand.material_id,
          codigo: cand.codigo,
          texto_breve: cand.texto_breve,
          ai_score: cand.final_score,
        }));
      } else {
        const res = await catalogService.list({ q, limit: 5, offset: 0 });
        candidates = res.results.map((m: MaterialDTO) => ({
          id: m.id,
          codigo: m.codigo,
          texto_breve: m.texto_breve,
        }));
      }

      if (candidates.length === 0) {
        setLocalError(
          useAiLookup
            ? "La IA no encontró materiales similares para esa descripción."
            : "No se encontró ningún material con ese código o texto."
        );
        return;
      }

      setLookupCandidates(candidates);
      // Consultar automáticamente el primer resultado (o el único si es código exacto)
      await fetchPricingForMaterial(candidates[0]);
    } catch (err) {
      setLocalError(
        err instanceof Error
          ? err.message
          : "Error buscando el material para consultar su precio."
      );
    } finally {
      setLookupLoading(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      {error && <div className="alert alert-error">{error}</div>}
      {masterSuccess && <div className="alert alert-success">{masterSuccess}</div>}

      {syncingMaster && (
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
            <div style={{ fontSize: 13, fontWeight: 600 }}>{masterText}</div>
            <span
              className="mono"
              style={{ fontSize: 14, fontWeight: 700, color: "var(--status-success)" }}
            >
              {masterPct}%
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
                width: `${masterPct}%`,
                height: "100%",
                borderRadius: 999,
                background: "var(--status-success)",
                transition: "width 0.3s ease",
              }}
            />
          </div>
        </div>
      )}

      {uploadingPurchases && (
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
            <div style={{ fontSize: 13, fontWeight: 600 }}>{purchaseText}</div>
            <span
              className="mono"
              style={{ fontSize: 14, fontWeight: 700, color: "var(--accent-primary)" }}
            >
              {purchasePct}%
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
                width: `${purchasePct}%`,
                height: "100%",
                borderRadius: 999,
                background: "linear-gradient(90deg, var(--accent-primary), var(--accent-ai))",
                transition: "width 0.3s ease",
              }}
            />
          </div>
        </div>
      )}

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
                  disabled={syncingMaster || isMasterCompleted}
                  onClick={handleSyncMasterOnlyNew}
                >
                  <Boxes size={15} />
                  {syncingMaster
                    ? `Sincronizando (${masterPct}%)...`
                    : isMasterCompleted
                    ? "1. Master sincronizado (100%)"
                    : "1. Sincronizar Master (solo nuevos)"}
                </button>
                <button
                  type="button"
                  className="btn btn-primary"
                  disabled={uploadingPurchases || validPurchaseCount === 0 || isPurchasesCompleted}
                  onClick={handleUploadNormalizedPurchases}
                >
                  <CheckCircle2 size={15} />
                  {uploadingPurchases
                    ? `Subiendo (${purchasePct}%)...`
                    : isPurchasesCompleted
                    ? "2. Compras cargadas (100%)"
                    : "2. Subir Historial de Compras"}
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
                Consulta Puntual por Código o Descripción (IA)
              </h2>
              <p className="panel-subtitle">
                Verifica estado de historial, confianza y referencia de familia sin usar ID interno
              </p>
            </div>
          </div>

          <form onSubmit={handleLookup} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ display: "flex", gap: 10 }}>
              <input
                className="input"
                value={lookupQuery}
                onChange={(e) => setLookupQuery(e.target.value)}
                placeholder={
                  useAiLookup
                    ? "Ej: Espárrago 5/8 x 100mm ASTM A193 B7..."
                    : "Ej: MAT-001, VALVULA..."
                }
              />
              <button type="submit" className="btn btn-primary" disabled={lookupLoading}>
                {useAiLookup ? <Sparkles size={14} /> : <Search size={14} />}
                {lookupLoading ? "Consultando..." : "Consultar"}
              </button>
            </div>
            <label
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 6,
                fontSize: 12,
                color: useAiLookup ? "var(--accent-ai)" : "var(--text-secondary)",
                cursor: "pointer",
                fontWeight: useAiLookup ? 600 : 400,
                width: "fit-content",
              }}
            >
              <input
                type="checkbox"
                checked={useAiLookup}
                onChange={(e) => setUseAiLookup(e.target.checked)}
              />
              <Sparkles size={14} />
              Buscar por descripción usando IA
            </label>
          </form>

          {lookupCandidates.length > 1 && (
            <div style={{ marginTop: 12, display: "flex", flexDirection: "column", gap: 6 }}>
              <div style={{ fontSize: 11, color: "var(--text-muted)", fontWeight: 600 }}>
                COINCIDENCIAS ENCONTRADAS ({lookupCandidates.length}):
              </div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                {lookupCandidates.map((cand) => {
                  const active = selectedMaterial?.id === cand.id;
                  return (
                    <button
                      key={cand.id}
                      type="button"
                      className={`btn btn-sm ${active ? "btn-primary" : "btn-secondary"}`}
                      onClick={() => fetchPricingForMaterial(cand)}
                    >
                      <span className="mono">{cand.codigo}</span>
                      {cand.ai_score != null && (
                        <span style={{ opacity: 0.85 }}>({cand.ai_score.toFixed(2)})</span>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {lookupResult && selectedMaterial && (
            <div style={{ marginTop: 16, display: "flex", flexDirection: "column", gap: 12 }}>
              <div style={{ fontSize: 13 }}>
                <strong className="mono" style={{ color: "var(--accent-primary)" }}>
                  {selectedMaterial.codigo}
                </strong>{" "}
                — {selectedMaterial.texto_breve}
              </div>
              <PricingBadge pricing={lookupResult} />
              <div className="table-wrap">
                <table className="data-table">
                  <tbody>
                    <tr>
                      <td style={{ color: "var(--text-secondary)" }}>Código Material</td>
                      <td className="mono">{selectedMaterial.codigo}</td>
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