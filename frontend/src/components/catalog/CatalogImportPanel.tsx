// frontend/src/components/catalog/CatalogImportPanel.tsx
import { useRef, useState } from "react";
import { Download, FileSpreadsheet, Upload, X } from "lucide-react";
import {
  downloadCatalogTemplateExcel,
  extractUniqueMaterials,
  parseCatalogTemplateExcel,
  parseErpHistoryExcel,
  type UniqueMaterialPayload,
} from "../../utils/erpExcelAdapter";
import { useCatalogUpload } from "../../context/CatalogUploadContext";

interface CatalogImportPanelProps {
  onImported: () => void;
  onClose: () => void;
}

export function CatalogImportPanel({ onImported, onClose }: CatalogImportPanelProps) {
  const {
    syncing,
    progressPct,
    progressText,
    error: uploadError,
    success: uploadSuccess,
    startUpload,
    clearMessages,
  } = useCatalogUpload();

  const [sourceMode, setSourceMode] = useState<"erp" | "template">("template");
  const [file, setFile] = useState<File | null>(null);
  const [candidates, setCandidates] = useState<UniqueMaterialPayload[]>([]);
  const [parsing, setParsing] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const error = localError || uploadError;
  const isUploadCompleted = !syncing && progressPct === 100;

  const resetFile = () => {
    setFile(null);
    setCandidates([]);
    setLocalError(null);
    clearMessages();
  };

  const handleSelectFile = async (selected: File | null) => {
    resetFile();
    setFile(selected);
    if (!selected) return;

    if (!selected.name.toLowerCase().endsWith(".xlsx")) {
      setLocalError("Selecciona un archivo Excel válido (.xlsx).");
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
      setLocalError(err instanceof Error ? err.message : "No se pudo leer el archivo Excel.");
    } finally {
      setParsing(false);
    }
  };

  const handleSyncOnlyNew = () => {
    if (candidates.length === 0) return;
    setLocalError(null);
    startUpload(candidates, onImported);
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
      {uploadSuccess && <div className="alert alert-success">{uploadSuccess}</div>}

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

      {syncing && (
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
          disabled={candidates.length === 0 || syncing || parsing || isUploadCompleted}
          onClick={handleSyncOnlyNew}
        >
          <Upload size={14} />
          {syncing
            ? `Cargando (${progressPct}%)...`
            : isUploadCompleted
            ? "Carga completada (100%)"
            : `Cargar solo nuevos (${candidates.length} únicos)`}
        </button>
      </div>
    </div>
  );
}