// frontend/src/components/catalog/CatalogImportPanel.tsx
import { useRef, useState } from "react";
import { Download, FileSpreadsheet, Upload, X } from "lucide-react";
import { catalogService } from "../../services/catalogService";
import {
  downloadCatalogTemplateExcel,
  extractUniqueMaterials,
  parseCatalogTemplateExcel,
  parseErpHistoryExcel,
  type UniqueMaterialPayload,
} from "../../utils/erpExcelAdapter";

interface CatalogImportPanelProps {
  onImported: () => void;
  onClose: () => void;
}

const IMPORT_BATCH_SIZE = 100;

export function CatalogImportPanel({ onImported, onClose }: CatalogImportPanelProps) {
  const [sourceMode, setSourceMode] = useState<"erp" | "template">("template");
  const [file, setFile] = useState<File | null>(null);
  const [candidates, setCandidates] = useState<UniqueMaterialPayload[]>([]);
  const [parsing, setParsing] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [progressPct, setProgressPct] = useState<number>(0);
  const [progressText, setProgressText] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const resetFile = () => {
    setFile(null);
    setCandidates([]);
    setProgressPct(0);
    setProgressText("");
    setError(null);
    setSuccess(null);
  };

  const handleSelectFile = async (selected: File | null) => {
    resetFile();
    setFile(selected);
    if (!selected) return;

    if (!selected.name.toLowerCase().endsWith(".xlsx")) {
      setError("Selecciona un archivo Excel válido (.xlsx).");
      return;
    }

    setParsing(true);
    try {
      if (sourceMode === "erp") {
        const erpRows = await parseErpHistoryExcel(selected);
        setCandidates(extractUniqueMaterials(erpRows));
      } else {
        const templateRows = await parseCatalogTemplateExcel(selected);
        setCandidates(templateRows);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo leer el archivo Excel.");
    } finally {
      setParsing(false);
    }
  };

  const handleSyncOnlyNew = async () => {
    if (candidates.length === 0) return;
    setSyncing(true);
    setError(null);
    setSuccess(null);
    setProgressPct(0);
    setProgressText("Verificando códigos existentes en el catálogo...");

    let totalCreated = 0;
    let processed = 0;

    try {
      // 1. Obtener códigos existentes en la BD
      const existingCodes = new Set<string>();
      let offset = 0;
      const limit = 200;
      while (true) {
        const res = await catalogService.list({ limit, offset });
        for (const m of res.results) {
          existingCodes.add(String(m.codigo).trim().toUpperCase());
        }
        if (offset + res.results.length >= res.total || res.results.length === 0) {
          break;
        }
        offset += limit;
      }

      // 2. Filtrar únicamente códigos que NO existen en BD
      const onlyNew = candidates.filter(
        (m) => !existingCodes.has(m.codigo.trim().toUpperCase())
      );

      if (onlyNew.length === 0) {
        setProgressPct(100);
        setProgressText("Validación completada.");
        setSuccess(
          `Sin cambios: los ${candidates.length} materiales únicos del archivo ya existen en el catálogo.`
        );
        return;
      }

      // 3. Subir por lotes (evita DATA_UPLOAD_MAX_MEMORY_SIZE y da progreso real)
      const totalBatches = Math.ceil(onlyNew.length / IMPORT_BATCH_SIZE);
      for (let i = 0; i < totalBatches; i++) {
        const start = i * IMPORT_BATCH_SIZE;
        const chunk = onlyNew.slice(start, start + IMPORT_BATCH_SIZE);

        setProgressText(
          `Cargando lote ${i + 1} de ${totalBatches} (${processed} / ${onlyNew.length} nuevos)...`
        );

        const res = await catalogService.bulkCreate(chunk);
        totalCreated += res.total_created;
        processed += chunk.length;

        const pct = Math.round((processed / onlyNew.length) * 100);
        setProgressPct(pct);
      }

      setProgressText(`Carga finalizada: ${totalCreated} materiales creados.`);
      setSuccess(
        `Catálogo actualizado: ${totalCreated} materiales nuevos creados (${
          candidates.length - onlyNew.length
        } ya existían).`
      );
      onImported();
    } catch (err) {
      setError(
        err instanceof Error
          ? `Error tras procesar ${processed} registros: ${err.message}`
          : `Error cargando materiales al catálogo (procesados: ${processed}).`
      );
      if (totalCreated > 0) {
        onImported();
      }
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div className="panel" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      <div className="panel-header" style={{ marginBottom: 0 }}>
        <div className="tabs">
          <button
            type="button"
            className={`tab-btn ${sourceMode === "template" ? "active" : ""}`}
            onClick={() => {
              setSourceMode("template");
              resetFile();
            }}
          >
            <FileSpreadsheet size={15} /> Formato Propio Catálogo
          </button>
          <button
            type="button"
            className={`tab-btn ${sourceMode === "erp" ? "active" : ""}`}
            onClick={() => {
              setSourceMode("erp");
              resetFile();
            }}
          >
            <Upload size={15} /> Desde Historial ERP
          </button>
        </div>
        <button type="button" className="btn btn-secondary btn-sm" onClick={onClose}>
          <X size={14} /> Cerrar
        </button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {success && <div className="alert alert-success">{success}</div>}

      <div className="dropzone" onClick={() => inputRef.current?.click()}>
        <Upload size={22} color="var(--accent-primary)" style={{ marginBottom: 6 }} />
        <div style={{ fontWeight: 600 }}>
          {file
            ? file.name
            : sourceMode === "template"
            ? "Selecciona Plantilla_Catalogo_MARCUS.xlsx"
            : "Selecciona historioal_compras.XLSX (extrae materiales únicos)"}
        </div>
        <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 4 }}>
          {parsing
            ? "Leyendo archivo..."
            : sourceMode === "template"
            ? "Columnas: codigo, texto_breve, texto_largo, unidad, centro_costos, numero_almacen"
            : "Se deduplican códigos y se omiten los que ya existan en la base de datos"}
        </div>
        <input
          ref={inputRef}
          type="file"
          accept=".xlsx"
          hidden
          onChange={(e) => handleSelectFile(e.target.files?.[0] ?? null)}
        />
      </div>

      {(syncing || progressPct > 0) && (
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            gap: 8,
            padding: "10px 12px",
            borderRadius: 8,
            border: "1px solid rgba(56, 189, 248, 0.35)",
            background: "rgba(56, 189, 248, 0.06)",
          }}
        >
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: 8,
            }}
          >
            <span style={{ fontSize: 12, fontWeight: 600 }}>{progressText}</span>
            <span
              className="mono"
              style={{ fontSize: 13, fontWeight: 700, color: "var(--accent-primary)" }}
            >
              {progressPct}%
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
                width: `${progressPct}%`,
                height: "100%",
                borderRadius: 999,
                background: "linear-gradient(90deg, var(--accent-primary), var(--accent-ai))",
                transition: "width 0.3s ease",
              }}
            />
          </div>
        </div>
      )}

      <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 10 }}>
        {sourceMode === "template" ? (
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => downloadCatalogTemplateExcel()}
          >
            <Download size={14} /> Descargar Plantilla_Catalogo_MARCUS.xlsx
          </button>
        ) : (
          <div style={{ fontSize: 12, color: "var(--text-secondary)", alignSelf: "center" }}>
            Solo carga el maestro de materiales (para precios usa el módulo Pricing).
          </div>
        )}

        <button
          type="button"
          className="btn btn-primary"
          disabled={candidates.length === 0 || syncing || parsing}
          onClick={handleSyncOnlyNew}
        >
          <Upload size={14} />
          {syncing
            ? `Cargando (${progressPct}%)...`
            : `Cargar solo nuevos (${candidates.length} únicos)`}
        </button>
      </div>
    </div>
  );
}