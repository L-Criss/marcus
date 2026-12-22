// frontend/src/features/search/BomUploadPage.tsx
import React, { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import type { MatchingStrategy } from "../../services/experimentService";
import {
  Check,
  Download,
  Eye,
  FileSpreadsheet,
  Plus,
  PlusCircle,
  RefreshCw,
  SlidersHorizontal,
  Sparkles,
  Trash2,
  Upload,
} from "lucide-react";
import { intelligenceService } from "../../services/intelligenceService";
import { learningService } from "../../services/learningService";
import { pricingService } from "../../services/pricingService";
import {
  businessRulesService,
  type BusinessRuleDTO,
} from "../../services/businessRulesService";
import {
  downloadBomTemplateExcel,
  exportMatchingResultsExcel,
  parseBomTemplateExcel,
  type BomTemplateRow,
  type ExportResultRow,
} from "../../utils/erpExcelAdapter";
import type {
  BomItemSummary,
  BulkBomAsyncResponse,
  BulkBomSyncResponse,
  PricingMetricsDTO,
  ScoredCandidateDTO,
  SingleAnalyzeResponse,
} from "../../types/marcus";
import { DecisionStatusBadge } from "../../components/ui/StatusBadge";
import { PricingBadge } from "../../components/ui/PricingBadge";
import { ScoreBar } from "../../components/ui/ScoreBar";
import { CandidateDetailDrawer } from "../../components/matching/CandidateDetailDrawer";
import {
  DecisionModal,
  type DecisionIntent,
} from "../../components/matching/DecisionModal";

function cleanTextoLargo(textoLargo?: string | null): string {
  if (!textoLargo) return "";
  const match = textoLargo.match(/texto\s+largo\s*:\s*([\s\S]+)/i);
  return (match ? match[1] : textoLargo).trim();
}

export default function BomUploadPage() {
  const [searchParams] = useSearchParams();
  const initialSessionId = searchParams.get("session");

  const [mode, setMode] = useState<"single" | "bulk">(
    initialSessionId ? "bulk" : "single"
  );

  // Filtros globales de matching (por defecto 8101 y A008)
  const [centroFilter, setCentroFilter] = useState("8101");
  const [almacenFilter, setAlmacenFilter] = useState("A008");
  const [incluirSinAlmacen, setIncluirSinAlmacen] = useState(true);

  // Top candidatos (por defecto 10)
  const [topLimit, setTopLimit] = useState(10);

  // Estrategia de matching (funnel_hybrid por defecto)
  const [strategy, setStrategy] = useState<MatchingStrategy>("funnel_hybrid");

  // Reglas de negocio (conectadas a /business-rules/)
  const [showRulesPanel, setShowRulesPanel] = useState(false);
  const [rules, setRules] = useState<BusinessRuleDTO[]>([]);
  const [selectedRuleIds, setSelectedRuleIds] = useState<number[]>([]);
  const [rulesLoading, setRulesLoading] = useState(false);
  const [creatingRule, setCreatingRule] = useState(false);
  const [newRuleName, setNewRuleName] = useState("");
  const [newRuleKey, setNewRuleKey] = useState("");
  const [newRuleDesc, setNewRuleDesc] = useState("");
  const [newRuleRegex, setNewRuleRegex] = useState("");
  const [newRuleMode, setNewRuleMode] = useState<"EXACT_CANONICAL" | "CONTAINS">(
    "EXACT_CANONICAL"
  );

  // Estado modo individual
  const [descripcion, setDescripcion] = useState("");
  const [singleResult, setSingleResult] = useState<SingleAnalyzeResponse | null>(
    null
  );
  const [singleLoading, setSingleLoading] = useState(false);
  const [pricingMap, setPricingMap] = useState<Record<number, PricingMetricsDTO>>(
    {}
  );

  // Estado modo masivo BOM
  const [file, setFile] = useState<File | null>(null);
  const [bomTemplateMeta, setBomTemplateMeta] = useState<
    Record<string, BomTemplateRow>
  >({});
  const [dragging, setDragging] = useState(false);
  const [bulkLoading, setBulkLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [sessionId, setSessionId] = useState<number | null>(
    initialSessionId ? Number(initialSessionId) : null
  );
  const [sessionFilename, setSessionFilename] = useState<string | null>(null);
  const [sessionStatus, setSessionStatus] = useState<string | null>(null);
  const [totalQueuedItems, setTotalQueuedItems] = useState<number>(0);
  const [progressPct, setProgressPct] = useState<number>(0);
  const [bulkAccepting, setBulkAccepting] = useState<boolean>(false);
  const [bomItems, setBomItems] = useState<BomItemSummary[]>([]);

  // Índice de candidato mostrado localmente por matching_item_id
  const [candidateIndexMap, setCandidateIndexMap] = useState<
    Record<number, number>
  >({});

  // Drawer y modal de decisión
  const [drawerItem, setDrawerItem] = useState<BomItemSummary | null>(null);
  const [decisionIntent, setDecisionIntent] = useState<DecisionIntent | null>(
    null
  );
  const [submittingDecision, setSubmittingDecision] = useState(false);

  const [error, setError] = useState<string | null>(null);
  const [feedbackBanner, setFeedbackBanner] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  // Cargar reglas de negocio al montar
  const loadRules = async () => {
    setRulesLoading(true);
    try {
      const list = await businessRulesService.listRules();
      setRules(list);
      setSelectedRuleIds(
        list.filter((r) => r.activa_por_defecto).map((r) => r.id)
      );
    } catch {
      // Si el endpoint no está disponible, no bloquea el flujo de matching
    } finally {
      setRulesLoading(false);
    }
  };

  useEffect(() => {
    loadRules();
  }, []);

  useEffect(() => {
    if (!initialSessionId) return;
    loadSessionDetail(Number(initialSessionId));
  }, [initialSessionId]);

  useEffect(() => {
    if (sessionStatus !== "PROCESSING" || !sessionId) return;
    const interval = window.setInterval(() => {
      intelligenceService
        .getSessionDetail(sessionId)
        .then((detail) => {
          setSessionStatus(detail.estado);
          setSessionFilename(detail.filename);
          if (detail.estado !== "PROCESSING") {
            setBomItems(detail.items);
            setCandidateIndexMap({});
          }
        })
        .catch(() => {
          // reintenta en el siguiente ciclo
        });
    }, 3000);
    return () => window.clearInterval(interval);
  }, [sessionStatus, sessionId]);

  useEffect(() => {
    if (sessionStatus !== "PROCESSING") {
      if (bomItems.length > 0) setProgressPct(100);
      return;
    }

    setProgressPct((prev) => (prev < 5 ? 5 : prev));
    const estimatedSeconds = Math.max(15, (totalQueuedItems || 10) * 2.5);
    const stepPerSecond = 90 / estimatedSeconds;

    const timer = window.setInterval(() => {
      setProgressPct((prev) => {
        if (prev >= 95) return 95;
        return Math.min(95, +(prev + stepPerSecond).toFixed(1));
      });
    }, 1000);

    return () => window.clearInterval(timer);
  }, [sessionStatus, totalQueuedItems, bomItems.length]);

  const handleToggleRule = (ruleId: number) => {
    setSelectedRuleIds((prev) =>
      prev.includes(ruleId)
        ? prev.filter((id) => id !== ruleId)
        : [...prev, ruleId]
    );
  };

  const handleCreateRule = async (e: React.FormEvent) => {
    e.preventDefault();
    const nombre = newRuleName.trim();
    const clave_columna = newRuleKey.trim().replace(/\s+/g, "_");
    if (!nombre || !clave_columna) {
      setError("Completa el nombre y la clave de columna de la regla.");
      return;
    }
    setCreatingRule(true);
    setError(null);
    setFeedbackBanner(null);
    try {
      const created = await businessRulesService.createRule({
        nombre,
        clave_columna,
        descripcion_ia: newRuleDesc.trim(),
        patron_regex_opcional: newRuleRegex.trim(),
        modo_coincidencia: newRuleMode,
        activa_por_defecto: true,
      });
      setRules((prev) => [...prev, created]);
      setSelectedRuleIds((prev) => [...prev, created.id]);
      setNewRuleName("");
      setNewRuleKey("");
      setNewRuleDesc("");
      setNewRuleRegex("");
      setFeedbackBanner(`Regla "${created.nombre}" creada y activada.`);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No se pudo crear la regla de negocio."
      );
    } finally {
      setCreatingRule(false);
    }
  };

  const handleDeleteRule = async (ruleId: number, nombre: string) => {
    setError(null);
    try {
      await businessRulesService.deleteRule(ruleId);
      setRules((prev) => prev.filter((r) => r.id !== ruleId));
      setSelectedRuleIds((prev) => prev.filter((id) => id !== ruleId));
      setFeedbackBanner(`Regla "${nombre}" eliminada.`);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No se pudo eliminar la regla de negocio."
      );
    }
  };

  const handleDownloadTemplate = () => {
    const activeRules = rules
      .filter((r) => selectedRuleIds.includes(r.id))
      .map((r) => ({ clave_columna: r.clave_columna, nombre: r.nombre }));
    downloadBomTemplateExcel(
      activeRules.length > 0
        ? activeRules
        : [{ clave_columna: "codigo_L", nombre: "Codigo L" }]
    );
  };

  const loadSessionDetail = async (id: number) => {
    setBulkLoading(true);
    setError(null);
    try {
      const detail = await intelligenceService.getSessionDetail(id);
      setSessionId(detail.session_id);
      setSessionFilename(detail.filename);
      setSessionStatus(detail.estado);
      setBomItems(detail.items);
      setCandidateIndexMap({});
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Error cargando la sesión BOM."
      );
    } finally {
      setBulkLoading(false);
    }
  };

  const handleAnalyzeSingle = async (e: React.FormEvent) => {
    e.preventDefault();
    const text = descripcion.trim();
    if (text.length < 3) {
      setError("Ingresa al menos una descripción técnica de 3 caracteres.");
      return;
    }
    setSingleLoading(true);
    setError(null);
    setFeedbackBanner(null);
    setPricingMap({});
    try {
      const res = await intelligenceService.analyzeSingle(text, topLimit, strategy, {
        centroFilter,
        almacenFilter,
        incluirSinAlmacen,
        selectedRuleIds,
      });

      // Consultar métricas económicas actualizadas en paralelo
      const entries = await Promise.all(
        res.resultados.map(async (cand) => {
          try {
            const metrics = await pricingService.getMaterialPricing(
              String(cand.material_id)
            );
            return [cand.material_id, metrics] as const;
          } catch {
            return null;
          }
        })
      );

      const nextMap: Record<number, PricingMetricsDTO> = {};
      for (const entry of entries) {
        if (entry) nextMap[entry[0]] = entry[1];
      }
      setPricingMap(nextMap);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Error analizando la descripción."
      );
    } finally {
      setSingleLoading(false);
    }
  };

  const validateAndSelectFile = async (selected: File | null) => {
    setError(null);
    setBomTemplateMeta({});
    if (!selected) {
      setFile(null);
      return;
    }
    const lower = selected.name.toLowerCase();
    if (!lower.endsWith(".xlsx") && !lower.endsWith(".xls")) {
      setError(
        "Formato no soportado. El backend BOM acepta archivos Excel (.xlsx, .xls)."
      );
      setFile(null);
      return;
    }
    setFile(selected);
    if (lower.endsWith(".xlsx")) {
      try {
        const parsed = await parseBomTemplateExcel(selected);
        const metaMap: Record<string, BomTemplateRow> = {};
        for (const r of parsed) {
          metaMap[String(r.item_id)] = r;
        }
        setBomTemplateMeta(metaMap);
      } catch {
        // Si no sigue la plantilla exacta, se enviará tal cual al backend
      }
    }
  };

  const handleUploadBom = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setBulkLoading(true);
    setError(null);
    setFeedbackBanner(null);
    try {
      const res = await intelligenceService.uploadBomExcel(file, false, strategy, {
        centroFilter,
        almacenFilter,
        incluirSinAlmacen,
        selectedRuleIds,
      });
      if ("estado" in res && res.estado === "PROCESSING") {
        const asyncRes = res as BulkBomAsyncResponse;
        setSessionId(asyncRes.session_id);
        setSessionFilename(asyncRes.filename);
        setSessionStatus("PROCESSING");
        setTotalQueuedItems(asyncRes.total_items);
        setProgressPct(5);
        setBomItems([]);
        setFeedbackBanner(null);
      } else {
        const syncRes = res as BulkBomSyncResponse;
        setSessionId(syncRes.session_id);
        setSessionFilename(syncRes.filename);
        setSessionStatus(syncRes.estado);
        const normalizedItems: BomItemSummary[] = syncRes.items.map((it) => ({
          matching_item_id: it.matching_item_id,
          item_id: it.item_id,
          input_text: it.input_text,
          cantidad: it.cantidad,
          categoria_identificada: it.categoria_identificada,
          atributos_extraidos: it.atributos_extraidos,
          estado_decision: it.estado_decision,
          requiere_nuevo_codigo: it.requiere_nuevo_codigo,
          candidates: [
            ...(it.best_match ? [it.best_match] : []),
            ...(it.other_candidates ?? []),
          ],
        }));
        setBomItems(normalizedItems);
        setCandidateIndexMap({});
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Error procesando archivo BOM."
      );
    } finally {
      setBulkLoading(false);
    }
  };

  const handleExportResults = async () => {
    if (bomItems.length === 0) return;
    setExporting(true);
    setError(null);
    try {
      const exportRows: ExportResultRow[] = bomItems.map((it) => {
        const idx = candidateIndexMap[it.matching_item_id] ?? 0;
        const cand = it.candidates[idx] ?? null;
        const meta = bomTemplateMeta[String(it.item_id)];
        return {
          item: it.item_id,
          codigo_L: meta?.codigo_L ?? "",
          desc_corta_bom: meta?.descripcion_corta ?? it.input_text,
          desc_larga_bom: cleanTextoLargo(meta?.descripcion_larga),
          codigo_asignado: cand?.codigo ?? "",
          desc_corta_maestro: cand?.texto_breve ?? "",
          desc_larga_maestro: cleanTextoLargo(cand?.texto_largo),
          unidad: cand?.unidad ?? meta?.unidad ?? "",
          precio_referencia: cand?.pricing_info?.precio_sugerido ?? "",
          moneda: cand?.pricing_info?.moneda ?? "",
          centro: centroFilter,
          almacen: almacenFilter,
        };
      });
      await exportMatchingResultsExcel(exportRows, {
        centro: centroFilter,
        almacen: almacenFilter,
        incluirSinAlmacen,
      });
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Error exportando el reporte Excel."
      );
    } finally {
      setExporting(false);
    }
  };

  const handleNextCandidate = (item: BomItemSummary) => {
    const current = candidateIndexMap[item.matching_item_id] ?? 0;
    if (current + 1 >= item.candidates.length) return;
    setCandidateIndexMap((prev) => ({
      ...prev,
      [item.matching_item_id]: current + 1,
    }));
  };

  const openDecisionForCandidate = (
    item: BomItemSummary,
    candidate: ScoredCandidateDTO,
    isTop1: boolean
  ) => {
    setDecisionIntent({
      mode: isTop1 ? "ACCEPT" : "CORRECT",
      matchingItemId: item.matching_item_id,
      queryTexto: item.input_text,
      categoriaSugerida: item.categoria_identificada,
      atributosSugeridos: item.atributos_extraidos ?? {},
      topCandidate: item.candidates[0] ?? null,
      selectedCandidate: candidate,
    });
  };

  const openDecisionForNewMaterial = (item: BomItemSummary) => {
    setDecisionIntent({
      mode: "NEW_MATERIAL",
      matchingItemId: item.matching_item_id,
      queryTexto: item.input_text,
      categoriaSugerida: item.categoria_identificada,
      atributosSugeridos: item.atributos_extraidos ?? {},
      topCandidate: item.candidates[0] ?? null,
      selectedCandidate: null,
    });
  };

  const handleConfirmDecision = async (extra: {
    nuevoCodigoProvisional?: string;
    nuevaUnidad?: string;
  }) => {
    if (!decisionIntent) return;
    setSubmittingDecision(true);
    setError(null);
    try {
      const isNew = decisionIntent.mode === "NEW_MATERIAL";
      const res = await learningService.submitFeedback({
        matching_item_id: decisionIntent.matchingItemId ?? null,
        query_texto: decisionIntent.queryTexto,
        categoria_sugerida: decisionIntent.categoriaSugerida,
        atributos_sugeridos: decisionIntent.atributosSugeridos,
        material_sugerido_id: decisionIntent.topCandidate?.material_id ?? null,
        material_seleccionado_id: isNew
          ? null
          : decisionIntent.selectedCandidate?.material_id ?? null,
        crear_nuevo_material: isNew,
        nuevo_codigo_provisional: extra.nuevoCodigoProvisional ?? null,
        nueva_unidad: extra.nuevaUnidad ?? "UND",
      });

      setFeedbackBanner(
        `Decisión registrada (${res.tipo_resolucion}) · Feedback #${res.feedback_id}.`
      );

      if (decisionIntent.matchingItemId) {
        const nextStatus = isNew ? "NEW_CODE_REQUIRED" : "MATCHED";
        setBomItems((prev) =>
          prev.map((it) =>
            it.matching_item_id === decisionIntent.matchingItemId
              ? {
                  ...it,
                  estado_decision: nextStatus,
                  material_seleccionado_id: res.material_final_id,
                }
              : it
          )
        );
        if (drawerItem?.matching_item_id === decisionIntent.matchingItemId) {
          setDrawerItem((prev) =>
            prev
              ? {
                  ...prev,
                  estado_decision: nextStatus,
                  material_seleccionado_id: res.material_final_id,
                }
              : null
          );
        }
      }

      setDecisionIntent(null);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No se pudo registrar la decisión en el backend."
      );
    } finally {
      setSubmittingDecision(false);
    }
  };

  const handleAcceptAllDisplayed = async () => {
    const eligibleItems = bomItems.filter((it) => {
      const idx = candidateIndexMap[it.matching_item_id] ?? 0;
      return it.estado_decision === "PENDING" && Boolean(it.candidates[idx]);
    });

    if (eligibleItems.length === 0) return;

    setBulkAccepting(true);
    setError(null);
    setFeedbackBanner(null);

    let okCount = 0;
    const acceptedIds: Record<number, number> = {};

    try {
      for (const item of eligibleItems) {
        const idx = candidateIndexMap[item.matching_item_id] ?? 0;
        const selectedCand = item.candidates[idx];
        const res = await learningService.submitFeedback({
          matching_item_id: item.matching_item_id,
          query_texto: item.input_text,
          categoria_sugerida: item.categoria_identificada,
          atributos_sugeridos: item.atributos_extraidos ?? {},
          material_sugerido_id: item.candidates[0]?.material_id ?? null,
          material_seleccionado_id: selectedCand.material_id,
          crear_nuevo_material: false,
          nuevo_codigo_provisional: null,
          nueva_unidad: selectedCand.unidad || "UND",
        });
        acceptedIds[item.matching_item_id] =
          res.material_final_id ?? selectedCand.material_id;
        okCount += 1;
      }

      setBomItems((prev) =>
        prev.map((it) =>
          acceptedIds[it.matching_item_id] !== undefined
            ? {
                ...it,
                estado_decision: "MATCHED",
                material_seleccionado_id: acceptedIds[it.matching_item_id],
              }
            : it
        )
      );

      setFeedbackBanner(
        `Se aceptaron masivamente ${okCount} ítem(s) con el candidato mostrado.`
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : `Se aceptaron ${okCount} ítem(s), pero ocurrió un error al continuar.`
      );
    } finally {
      setBulkAccepting(false);
    }
  };

  const pendingCount = bomItems.filter(
    (i) => i.estado_decision === "PENDING"
  ).length;
  const matchedCount = bomItems.filter(
    (i) => i.estado_decision === "MATCHED"
  ).length;
  const newCodeCount = bomItems.filter(
    (i) => i.estado_decision === "NEW_CODE_REQUIRED"
  ).length;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      <div style={{ width: 165 }}>
            <label className="form-label">Estrategia</label>
            <select
              className="select"
              value={strategy}
              onChange={(e) => setStrategy(e.target.value as MatchingStrategy)}
            >
              <option value="funnel_hybrid">Embudo Híbrido</option>
              <option value="qwen_direct">Qwen Directo</option>
            </select>
        </div>

      {/* Barra de tabs, filtros de Centro / Almacén y botón Reglas de Negocio */}
      <div
        className="panel"
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-end",
          flexWrap: "wrap",
          gap: 14,
        }}
      >
        <div className="tabs">
          <button
            type="button"
            className={`tab-btn ${mode === "single" ? "active" : ""}`}
            onClick={() => setMode("single")}
          >
            <Sparkles size={15} /> Matching Individual
          </button>
          <button
            type="button"
            className={`tab-btn ${mode === "bulk" ? "active" : ""}`}
            onClick={() => setMode("bulk")}
          >
            <FileSpreadsheet size={15} /> Carga Masiva BOM
          </button>
        </div>

        <div
          style={{
            display: "flex",
            gap: 10,
            alignItems: "flex-end",
            flexWrap: "wrap",
          }}
        >
          <div style={{ width: 110 }}>
            <label className="form-label">Centro</label>
            <input
              className="input mono"
              maxLength={4}
              value={centroFilter}
              onChange={(e) =>
                setCentroFilter(e.target.value.replace(/\D/g, "").slice(0, 4))
              }
              placeholder="8101"
            />
          </div>
          <div style={{ width: 110 }}>
            <label className="form-label">Almacén</label>
            <input
              className="input mono"
              maxLength={4}
              value={almacenFilter}
              onChange={(e) =>
                setAlmacenFilter(e.target.value.toUpperCase().slice(0, 4))
              }
              placeholder="A008"
            />
          </div>
          <label
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 7,
              fontSize: 12,
              color: "var(--text-secondary)",
              paddingBottom: 8,
              cursor: "pointer",
            }}
          >
            <input
              type="checkbox"
              checked={incluirSinAlmacen}
              onChange={(e) => setIncluirSinAlmacen(e.target.checked)}
            />
            Incluir sin almacén
          </label>
          <button
            type="button"
            className={`btn btn-sm ${
              showRulesPanel ? "btn-primary" : "btn-secondary"
            }`}
            style={{ marginBottom: 2 }}
            onClick={() => setShowRulesPanel((v) => !v)}
          >
            <SlidersHorizontal size={14} />
            Reglas de negocio ({selectedRuleIds.length})
          </button>
        </div>
      </div>

      {/* Panel desplegable de Reglas de Negocio */}
      {showRulesPanel && (
        <section
          className="panel"
          style={{
            display: "flex",
            flexDirection: "column",
            gap: 14,
            borderColor: "rgba(56, 189, 248, 0.35)",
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
            <div>
              <div style={{ fontWeight: 700, fontSize: 14 }}>
                Reglas de Negocio activas
              </div>
              <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                Las reglas marcadas se incluyen como columnas en la plantilla
                Excel BOM descargable.
              </div>
            </div>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={loadRules}
              disabled={rulesLoading}
            >
              <RefreshCw size={13} /> {rulesLoading ? "Cargando..." : "Recargar"}
            </button>
          </div>

          {rules.length === 0 ? (
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
              Aún no hay reglas de negocio registradas.
            </div>
          ) : (
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                gap: 8,
              }}
            >
              {rules.map((r) => {
                const checked = selectedRuleIds.includes(r.id);
                return (
                  <div
                    key={r.id}
                    className="panel-elevated"
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: 8,
                      padding: "6px 10px",
                      fontSize: 12,
                      borderColor: checked
                        ? "rgba(56, 189, 248, 0.5)"
                        : "var(--border-subtle)",
                    }}
                  >
                    <label
                      style={{
                        display: "inline-flex",
                        alignItems: "center",
                        gap: 6,
                        cursor: "pointer",
                      }}
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => handleToggleRule(r.id)}
                      />
                      <span style={{ fontWeight: 600 }}>{r.nombre}</span>
                      <span className="badge badge-neutral mono">
                        {r.clave_columna}
                      </span>
                    </label>
                    <button
                      type="button"
                      onClick={() => handleDeleteRule(r.id, r.nombre)}
                      title="Eliminar regla"
                      style={{
                        background: "transparent",
                        border: "none",
                        color: "var(--status-danger)",
                        cursor: "pointer",
                        padding: 2,
                        display: "inline-flex",
                      }}
                    >
                      <Trash2 size={13} />
                    </button>
                  </div>
                );
              })}
            </div>
          )}

          <form
            onSubmit={handleCreateRule}
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))",
              gap: 8,
              alignItems: "end",
              borderTop: "1px solid var(--border-subtle)",
              paddingTop: 12,
            }}
          >
            <div>
              <label className="form-label">Nombre de la regla</label>
              <input
                className="input"
                value={newRuleName}
                onChange={(e) => setNewRuleName(e.target.value)}
                placeholder="Ej: Código L"
              />
            </div>
            <div>
              <label className="form-label">Clave de columna</label>
              <input
                className="input mono"
                value={newRuleKey}
                onChange={(e) => setNewRuleKey(e.target.value)}
                placeholder="Ej: codigo_L"
              />
            </div>
            <div>
              <label className="form-label">Modo</label>
              <select
                className="select"
                value={newRuleMode}
                onChange={(e) =>
                  setNewRuleMode(
                    e.target.value as "EXACT_CANONICAL" | "CONTAINS"
                  )
                }
              >
                <option value="EXACT_CANONICAL">Exacto canónico</option>
                <option value="CONTAINS">Contiene</option>
              </select>
            </div>
            <div>
              <label className="form-label">Regex opcional</label>
              <input
                className="input mono"
                value={newRuleRegex}
                onChange={(e) => setNewRuleRegex(e.target.value)}
                placeholder="Ej: L-\d+-H\d+"
              />
            </div>
            <div>
              <label className="form-label">Descripción IA (opcional)</label>
              <input
                className="input"
                value={newRuleDesc}
                onChange={(e) => setNewRuleDesc(e.target.value)}
                placeholder="Guía breve"
              />
            </div>
            <button
              type="submit"
              className="btn btn-primary btn-sm"
              disabled={creatingRule}
              style={{ height: 38 }}
            >
              <Plus size={14} />
              {creatingRule ? "Guardando..." : "Agregar regla"}
            </button>
          </form>
        </section>
      )}

      {error && <div className="alert alert-error">{error}</div>}
      {feedbackBanner && (
        <div className="alert alert-success">{feedbackBanner}</div>
      )}

      {/* MODO INDIVIDUAL */}
      {mode === "single" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <section className="panel">
            <form
              onSubmit={handleAnalyzeSingle}
              style={{ display: "flex", flexDirection: "column", gap: 10 }}
            >
              <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                  }}
                >
                  <label className="form-label" style={{ marginBottom: 0 }}>
                    Descripción técnica del material (corta o larga)
                  </label>
                  <span
                    className="mono"
                    style={{
                      fontSize: 11,
                      color:
                        descripcion.length >= 1900
                          ? "var(--status-warning)"
                          : "var(--text-muted)",
                    }}
                  >
                    {descripcion.length} / 2000
                  </span>
                </div>
                <textarea
                  className="input"
                  rows={4}
                  maxLength={2000}
                  value={descripcion}
                  onChange={(e) => setDescripcion(e.target.value)}
                  placeholder='Ej: ESPARRAGO + 2T Ø 5/8" x 100MM ASTM A-193 Gr. B7 / A-194 Gr. 2H, o pega aquí la ficha técnica completa...'
                  style={{ resize: "vertical", minHeight: 96, lineHeight: 1.45 }}
                />
              </div>
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  flexWrap: "wrap",
                  gap: 10,
                }}
              >
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 8,
                    fontSize: 12,
                    color: "var(--text-secondary)",
                  }}
                >
                  <label htmlFor="top-limit">Top candidatos:</label>
                  <input
                    id="top-limit"
                    type="number"
                    min={1}
                    max={50}
                    className="input mono"
                    style={{ width: 72 }}
                    value={topLimit}
                    onChange={(e) =>
                      setTopLimit(
                        Math.max(1, Math.min(50, Number(e.target.value) || 10))
                      )
                    }
                  />
                </div>
                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={singleLoading}
                >
                  <Sparkles size={15} />
                  {singleLoading ? "Analizando..." : "Analizar material"}
                </button>
              </div>
            </form>
          </section>

          {singleResult && (
            <>
              <section className="panel">
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    flexWrap: "wrap",
                    gap: 10,
                  }}
                >
                  <div>
                    <div
                      style={{ fontSize: 12, color: "var(--text-secondary)" }}
                    >
                      Descripción normalizada
                    </div>
                    <div
                      className="mono"
                      style={{ fontWeight: 600, marginTop: 2 }}
                    >
                      {singleResult.consulta_normalizada}
                    </div>
                  </div>
                  <div
                    style={{
                      display: "flex",
                      gap: 8,
                      alignItems: "center",
                      flexWrap: "wrap",
                    }}
                  >
                    <span className="badge badge-ai">
                      Categoría: {singleResult.categoria_identificada}
                    </span>
                    <DecisionStatusBadge
                      status={singleResult.estado_decision}
                    />
                  </div>
                </div>
              </section>

              <div
                style={{ display: "flex", flexDirection: "column", gap: 12 }}
              >
                {singleResult.resultados.map((cand, idx) => {
                  const largoMaster = cleanTextoLargo(cand.texto_largo);
                  const p = pricingMap[cand.material_id] ?? cand.pricing_info;
                  const fmt = (val?: string | number | null) => {
                    if (val == null || val === "") return "—";
                    const num = Number(val);
                    if (Number.isNaN(num)) return String(val);
                    return `${num.toFixed(2)} ${p?.moneda ?? ""}`.trim();
                  };

                  return (
                    <div
                      key={cand.material_id}
                      className="panel"
                      style={{
                        borderColor:
                          idx === 0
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
                          gap: 12,
                          flexWrap: "wrap",
                        }}
                      >
                        <div style={{ flex: "1 1 320px" }}>
                          <div
                            style={{
                              display: "flex",
                              alignItems: "center",
                              gap: 8,
                            }}
                          >
                            <span className="badge badge-neutral">
                              #{idx + 1}
                            </span>
                            <span
                              className="mono"
                              style={{
                                color: "var(--accent-primary)",
                                fontWeight: 700,
                              }}
                            >
                              {cand.codigo}
                            </span>
                            {idx === 0 && (
                              <span className="badge badge-info">Top-1</span>
                            )}
                          </div>
                          <div style={{ marginTop: 4, fontWeight: 600 }}>
                            {cand.texto_breve}
                          </div>
                          {largoMaster && (
                            <div
                              style={{
                                marginTop: 4,
                                fontSize: 12,
                                color: "var(--text-secondary)",
                                lineHeight: 1.45,
                                whiteSpace: "pre-wrap",
                                borderLeft: "2px solid var(--border-subtle)",
                                paddingLeft: 8,
                              }}
                            >
                              {largoMaster}
                            </div>
                          )}
                        </div>
                        <div
                          className="mono"
                          style={{
                            fontSize: 22,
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

                      <div className="grid-2" style={{ gap: 10 }}>
                        <ScoreBar
                          label="Semántico"
                          value={cand.semantic_score}
                          accent="ai"
                        />
                        <ScoreBar
                          label="Compatibilidad técnica"
                          value={cand.attribute_score}
                        />
                        <ScoreBar
                          label="Reranking"
                          value={cand.rerank_score}
                          accent="primary"
                        />
                        <ScoreBar
                          label="Score final"
                          value={cand.final_score}
                        />
                      </div>

                      {/* Datos económicos: Mín / Prom / Máx */}
                      <div
                        style={{
                          display: "grid",
                          gridTemplateColumns: "repeat(3, minmax(0, 1fr))",
                          gap: 8,
                          fontSize: 12,
                        }}
                      >
                        <div
                          className="panel-elevated"
                          style={{ padding: "6px 10px" }}
                        >
                          <div
                            style={{ fontSize: 10, color: "var(--text-muted)" }}
                          >
                            COSTO MÍN.
                          </div>
                          <div
                            className="mono"
                            style={{
                              fontWeight: 600,
                              color: "var(--status-success)",
                            }}
                          >
                            {fmt(p?.referencia_familia?.precio_min_familia)}
                          </div>
                        </div>
                        <div
                          className="panel-elevated"
                          style={{ padding: "6px 10px" }}
                        >
                          <div
                            style={{ fontSize: 10, color: "var(--text-muted)" }}
                          >
                            COSTO PROM.
                          </div>
                          <div
                            className="mono"
                            style={{
                              fontWeight: 600,
                              color: "var(--accent-primary)",
                            }}
                          >
                            {fmt(
                              p?.precio_promedio ??
                                p?.precio_sugerido ??
                                p?.referencia_familia?.precio_mediano_familia
                            )}
                          </div>
                        </div>
                        <div
                          className="panel-elevated"
                          style={{ padding: "6px 10px" }}
                        >
                          <div
                            style={{ fontSize: 10, color: "var(--text-muted)" }}
                          >
                            COSTO MÁX.
                          </div>
                          <div
                            className="mono"
                            style={{
                              fontWeight: 600,
                              color: "var(--status-warning)",
                            }}
                          >
                            {fmt(p?.referencia_familia?.precio_max_familia)}
                          </div>
                        </div>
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
                        <PricingBadge pricing={p} />
                        <button
                          type="button"
                          className="btn btn-success btn-sm"
                          onClick={() =>
                            setDecisionIntent({
                              mode: idx === 0 ? "ACCEPT" : "CORRECT",
                              queryTexto: singleResult.consulta,
                              categoriaSugerida:
                                singleResult.categoria_identificada,
                              atributosSugeridos:
                                singleResult.atributos_extraidos ?? {},
                              topCandidate: singleResult.resultados[0] ?? null,
                              selectedCandidate: cand,
                            })
                          }
                        >
                          <Check size={14} />
                          {idx === 0
                            ? "Aceptar candidato"
                            : "Seleccionar corrección"}
                        </button>
                      </div>
                    </div>
                  );
                })}

                <div style={{ display: "flex", justifyContent: "flex-end" }}>
                  <button
                    type="button"
                    className="btn btn-danger btn-sm"
                    onClick={() =>
                      setDecisionIntent({
                        mode: "NEW_MATERIAL",
                        queryTexto: singleResult.consulta,
                        categoriaSugerida: singleResult.categoria_identificada,
                        atributosSugeridos:
                          singleResult.atributos_extraidos ?? {},
                        topCandidate: singleResult.resultados[0] ?? null,
                        selectedCandidate: null,
                      })
                    }
                  >
                    <PlusCircle size={14} />
                    Ninguno corresponde — Solicitar nuevo material
                  </button>
                </div>
              </div>
            </>
          )}
        </div>
      )}

      {/* MODO MASIVO BOM */}
      {mode === "bulk" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <section className="panel">
            <form
              onSubmit={handleUploadBom}
              style={{ display: "flex", flexDirection: "column", gap: 12 }}
            >
              <div
                className={`dropzone ${dragging ? "dragging" : ""}`}
                onClick={() => fileInputRef.current?.click()}
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragging(true);
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragging(false);
                  validateAndSelectFile(e.dataTransfer.files?.[0] ?? null);
                }}
              >
                <Upload
                  size={26}
                  color="var(--accent-primary)"
                  style={{ marginBottom: 8 }}
                />
                <div style={{ fontWeight: 600 }}>
                  {file
                    ? file.name
                    : "Arrastra tu archivo Excel BOM o haz clic para seleccionarlo"}
                </div>
                <div
                  style={{
                    fontSize: 12,
                    color: "var(--text-secondary)",
                    marginTop: 4,
                  }}
                >
                  Formatos soportados: .xlsx, .xls ·{" "}
                  {file
                    ? `${(file.size / 1024).toFixed(1)} KB`
                    : "Usa la plantilla Plantilla_BOM_MARCUS_ING.xlsx"}
                </div>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".xlsx,.xls"
                  hidden
                  onChange={(e) =>
                    validateAndSelectFile(e.target.files?.[0] ?? null)
                  }
                />
              </div>

              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  flexWrap: "wrap",
                  gap: 10,
                }}
              >
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={handleDownloadTemplate}
                >
                  <Download size={15} />
                  Descargar Plantilla_BOM_MARCUS_ING.xlsx
                </button>
                <div style={{ display: "flex", gap: 10 }}>
                  {bomItems.length > 0 && (
                    <button
                      type="button"
                      className="btn btn-success"
                      disabled={exporting}
                      onClick={handleExportResults}
                    >
                      <Download size={15} />
                      {exporting
                        ? "Generando Excel..."
                        : "Exportar resultados (.xlsx)"}
                    </button>
                  )}
                  <button
                    type="submit"
                    className="btn btn-primary"
                    disabled={!file || bulkLoading}
                  >
                    <FileSpreadsheet size={15} />
                    {bulkLoading ? "Procesando BOM..." : "Procesar BOM"}
                  </button>
                </div>
              </div>
            </form>
          </section>

          {sessionStatus === "PROCESSING" && (
            <div
              className="panel"
              style={{
                display: "flex",
                flexDirection: "column",
                gap: 10,
                borderColor: "rgba(56, 189, 248, 0.45)",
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
                <div style={{ fontSize: 13, fontWeight: 600 }}>
                  Procesando sesión #{sessionId} · {sessionFilename ?? "BOM"}
                  {totalQueuedItems > 0 ? ` (${totalQueuedItems} ítems)` : ""}
                </div>
                <span
                  className="mono"
                  style={{
                    fontSize: 14,
                    fontWeight: 700,
                    color: "var(--accent-primary)",
                  }}
                >
                  {Math.round(progressPct)}%
                </span>
              </div>

              <div
                style={{
                  width: "100%",
                  height: 10,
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
                    background:
                      "linear-gradient(90deg, var(--accent-primary), var(--accent-ai))",
                    transition: "width 0.8s ease",
                  }}
                />
              </div>

              <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                Ejecutando búsqueda en segundo plano...
              </div>
            </div>
          )}

          {bomItems.length > 0 && (
            <>
              <div className="grid-metrics">
                <div className="panel">
                  <div style={{ fontSize: 11, color: "var(--text-muted)" }}>
                    SESIÓN / ARCHIVO
                  </div>
                  <div style={{ fontWeight: 600, marginTop: 4 }}>
                    #{sessionId} · {sessionFilename ?? "BOM"}
                  </div>
                </div>
                <div className="panel">
                  <div style={{ fontSize: 11, color: "var(--text-muted)" }}>
                    TOTAL ÍTEMS
                  </div>
                  <div
                    className="mono"
                    style={{ fontSize: 22, fontWeight: 700 }}
                  >
                    {bomItems.length}
                  </div>
                </div>
                <div className="panel">
                  <div style={{ fontSize: 11, color: "var(--text-muted)" }}>
                    PENDIENTES
                  </div>
                  <div
                    className="mono"
                    style={{
                      fontSize: 22,
                      fontWeight: 700,
                      color: "var(--status-warning)",
                    }}
                  >
                    {pendingCount}
                  </div>
                </div>
                <div className="panel">
                  <div style={{ fontSize: 11, color: "var(--text-muted)" }}>
                    ASIGNADOS / ALTA NUEVA
                  </div>
                  <div
                    className="mono"
                    style={{
                      fontSize: 22,
                      fontWeight: 700,
                      color: "var(--status-success)",
                    }}
                  >
                    {matchedCount} /{" "}
                    <span style={{ color: "var(--status-danger)" }}>
                      {newCodeCount}
                    </span>
                  </div>
                </div>
              </div>

              {pendingCount > 0 && (
                <div
                  style={{
                    display: "flex",
                    justifyContent: "flex-end",
                    alignItems: "center",
                    gap: 10,
                  }}
                >
                  <button
                    type="button"
                    className="btn btn-success"
                    disabled={bulkAccepting}
                    onClick={handleAcceptAllDisplayed}
                  >
                    <Check size={15} />
                    {bulkAccepting
                      ? "Aceptando ítems..."
                      : `Aceptar todos los mostrados (${pendingCount})`}
                  </button>
                </div>
              )}

              <div className="panel" style={{ padding: 0, overflow: "hidden" }}>
                <div
                  className="table-wrap"
                  style={{ border: "none", borderRadius: 0 }}
                >
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Ítem</th>
                        <th>Descripción BOM (Corta / Larga)</th>
                        <th>Candidato Mostrado (Corta / Larga)</th>
                        <th>Score</th>
                        <th>Pricing</th>
                        <th>Revisión</th>
                        <th>Acciones</th>
                      </tr>
                    </thead>
                    <tbody>
                      {bomItems.map((item) => {
                        const idx =
                          candidateIndexMap[item.matching_item_id] ?? 0;
                        const currentCand = item.candidates[idx] ?? null;
                        const hasNext = idx + 1 < item.candidates.length;
                        const meta = bomTemplateMeta[String(item.item_id)];
                        const bomLargo = cleanTextoLargo(
                          meta?.descripcion_larga
                        );
                        const masterLargo = cleanTextoLargo(
                          currentCand?.texto_largo
                        );

                        return (
                          <tr key={item.matching_item_id}>
                            <td
                              className="mono"
                              style={{ verticalAlign: "top" }}
                            >
                              #{item.item_id}
                            </td>
                            <td style={{ maxWidth: 320, verticalAlign: "top" }}>
                              <div
                                style={{
                                  fontWeight: 600,
                                  fontSize: 13,
                                  lineHeight: 1.35,
                                }}
                              >
                                {meta?.descripcion_corta || item.input_text}
                              </div>
                              {bomLargo && (
                                <div
                                  style={{
                                    fontSize: 11.5,
                                    color: "var(--text-secondary)",
                                    marginTop: 4,
                                    lineHeight: 1.4,
                                    whiteSpace: "pre-wrap",
                                    borderLeft:
                                      "2px solid var(--border-subtle)",
                                    paddingLeft: 8,
                                  }}
                                >
                                  {bomLargo}
                                </div>
                              )}
                              {meta?.codigo_L && (
                                <div
                                  className="mono"
                                  style={{
                                    fontSize: 11,
                                    color: "var(--accent-ai)",
                                    marginTop: 4,
                                  }}
                                >
                                  Codigo_L: {meta.codigo_L}
                                </div>
                              )}
                            </td>
                            <td style={{ maxWidth: 340, verticalAlign: "top" }}>
                              {currentCand ? (
                                <>
                                  <div
                                    style={{
                                      display: "flex",
                                      alignItems: "center",
                                      gap: 6,
                                      flexWrap: "wrap",
                                    }}
                                  >
                                    <span
                                      className="mono"
                                      style={{
                                        color: "var(--accent-primary)",
                                        fontWeight: 700,
                                      }}
                                    >
                                      {currentCand.codigo}
                                    </span>
                                    <span className="badge badge-neutral">
                                      {idx + 1} de {item.candidates.length}
                                    </span>
                                  </div>
                                  <div
                                    style={{
                                      fontSize: 13,
                                      fontWeight: 600,
                                      color: "var(--text-primary)",
                                      marginTop: 4,
                                      lineHeight: 1.35,
                                    }}
                                  >
                                    {currentCand.texto_breve}
                                  </div>
                                  {masterLargo && (
                                    <div
                                      style={{
                                        fontSize: 11.5,
                                        color: "var(--text-secondary)",
                                        marginTop: 4,
                                        lineHeight: 1.4,
                                        whiteSpace: "pre-wrap",
                                        borderLeft:
                                          "2px solid var(--border-subtle)",
                                        paddingLeft: 8,
                                      }}
                                    >
                                      {masterLargo}
                                    </div>
                                  )}
                                </>
                              ) : (
                                <span style={{ color: "var(--text-muted)" }}>
                                  Sin candidatos
                                </span>
                              )}
                            </td>
                            <td
                              className="mono"
                              style={{
                                fontWeight: 700,
                                verticalAlign: "top",
                                color:
                                  currentCand && currentCand.final_score >= 0.72
                                    ? "var(--status-success)"
                                    : "var(--status-warning)",
                              }}
                            >
                              {currentCand
                                ? currentCand.final_score.toFixed(3)
                                : "—"}
                            </td>
                            <td style={{ verticalAlign: "top" }}>
                              {currentCand ? (
                                <PricingBadge
                                  pricing={currentCand.pricing_info}
                                  compact
                                />
                              ) : (
                                "—"
                              )}
                            </td>
                            <td style={{ verticalAlign: "top" }}>
                              <DecisionStatusBadge
                                status={item.estado_decision}
                              />
                            </td>
                            <td style={{ verticalAlign: "top" }}>
                              <div
                                style={{
                                  display: "flex",
                                  gap: 6,
                                  flexWrap: "wrap",
                                }}
                              >
                                <button
                                  type="button"
                                  className="btn btn-secondary btn-sm"
                                  disabled={!hasNext}
                                  onClick={() => handleNextCandidate(item)}
                                >
                                  <RefreshCw size={13} />
                                  Siguiente
                                </button>
                                <button
                                  type="button"
                                  className="btn btn-secondary btn-sm"
                                  onClick={() => setDrawerItem(item)}
                                >
                                  <Eye size={13} />
                                  Ver todos
                                </button>
                                {currentCand ? (
                                  <button
                                    type="button"
                                    className="btn btn-success btn-sm"
                                    onClick={() =>
                                      openDecisionForCandidate(
                                        item,
                                        currentCand,
                                        idx === 0
                                      )
                                    }
                                  >
                                    <Check size={13} />
                                    {idx === 0 ? "Aceptar" : "Elegir"}
                                  </button>
                                ) : (
                                  <button
                                    type="button"
                                    className="btn btn-danger btn-sm"
                                    onClick={() =>
                                      openDecisionForNewMaterial(item)
                                    }
                                  >
                                    <PlusCircle size={13} />
                                    Nuevo
                                  </button>
                                )}
                              </div>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}
        </div>
      )}

      {drawerItem && (
        <CandidateDetailDrawer
          item={drawerItem}
          onClose={() => setDrawerItem(null)}
          onSelectCandidate={(item, cand, isTop1) =>
            openDecisionForCandidate(item, cand, Boolean(isTop1))
          }
          onRequestNewMaterial={() => openDecisionForNewMaterial(drawerItem)}
        />
      )}

      {decisionIntent && (
        <DecisionModal
          intent={decisionIntent}
          submitting={submittingDecision}
          onCancel={() => setDecisionIntent(null)}
          onConfirm={handleConfirmDecision}
        />
      )}
    </div>
  );
}