// frontend/src/context/CatalogUploadContext.tsx
import React, { createContext, useContext, useState } from "react";
import { catalogService } from "../services/catalogService";
import type { UniqueMaterialPayload } from "../utils/erpExcelAdapter";

const IMPORT_BATCH_SIZE = 100;

interface CatalogUploadState {
  syncing: boolean;
  progressPct: number;
  progressText: string;
  error: string | null;
  success: string | null;
  startUpload: (candidates: UniqueMaterialPayload[], onDone?: () => void) => Promise<void>;
  clearMessages: () => void;
}

const CatalogUploadContext = createContext<CatalogUploadState | null>(null);

export function CatalogUploadProvider({ children }: { children: React.ReactNode }) {
  const [syncing, setSyncing] = useState(false);
  const [progressPct, setProgressPct] = useState(0);
  const [progressText, setProgressText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const clearMessages = () => {
    setError(null);
    setSuccess(null);
    if (!syncing) {
      setProgressPct(0);
      setProgressText("");
    }
  };

  const startUpload = async (candidates: UniqueMaterialPayload[], onDone?: () => void) => {
    if (candidates.length === 0 || syncing) return;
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
      onDone?.();
    } catch (err) {
      setError(
        err instanceof Error
          ? `Error tras procesar ${processed} registros: ${err.message}`
          : `Error cargando materiales al catálogo (procesados: ${processed}).`
      );
      if (totalCreated > 0) {
        onDone?.();
      }
    } finally {
      setSyncing(false);
    }
  };

  return (
    <CatalogUploadContext.Provider
      value={{
        syncing,
        progressPct,
        progressText,
        error,
        success,
        startUpload,
        clearMessages,
      }}
    >
      {children}
    </CatalogUploadContext.Provider>
  );
}

export function useCatalogUpload() {
  const ctx = useContext(CatalogUploadContext);
  if (!ctx) {
    throw new Error("useCatalogUpload debe usarse dentro de CatalogUploadProvider");
  }
  return ctx;
}