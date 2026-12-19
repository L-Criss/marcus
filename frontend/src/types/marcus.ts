// frontend/src/types/marcus.ts

// --- CATALOG ---
export type MaterialStatus = "DRAFT" | "ACTIVE" | "DEPRECATED";

export interface MaterialDTO {
  id: number;
  codigo: string;
  texto_breve: string;
  texto_largo?: string;
  texto_normalizado: string;
  unidad: string;
  categoria_id: number | null;
  estado: MaterialStatus;
  atributos: Record<string, unknown>;
}

export interface MaterialListResponse {
  total: number;
  limit: number;
  offset: number;
  results: MaterialDTO[];
}

export interface MaterialCreatePayload {
  codigo: string;
  texto_breve: string;
  texto_largo?: string;
  unidad: string;
  categoria_id?: number | null;
  estado?: MaterialStatus;
  atributos?: Record<string, unknown>;
}

export interface MaterialUpdatePayload {
  texto_breve?: string;
  texto_largo?: string;
  unidad?: string;
  categoria_id?: number | null;
  estado?: MaterialStatus;
  atributos?: Record<string, unknown>;
}

// --- KNOWLEDGE ---
export interface CategoryDTO {
  id: number;
  nombre: string;
  schema_atributos: Record<string, unknown>;
}

export interface SynonymDTO {
  id?: number;
  termino: string;
  equivalente: string;
}

// --- PRICING ---
export type PricingHistoryStatus =
  | "AVAILABLE_HIGH_CONFIDENCE"
  | "AVAILABLE_LOW_CONFIDENCE"
  | "NO_PURCHASE_HISTORY";

export interface FamilyReferenceRangeDTO {
  categoria_id: number;
  precio_min_familia: string | number;
  precio_mediano_familia: string | number;
  precio_max_familia: string | number;
  total_muestras_familia: number;
}

export interface PricingMetricsDTO {
  material_id: number;
  estado_historial: PricingHistoryStatus;
  ultimo_precio?: string | number | null;
  precio_promedio?: string | number | null;
  precio_mediano?: string | number | null;
  precio_sugerido?: string | number | null;
  moneda?: string | null;
  unidad_compra?: string | null;
  fecha_ultima_compra?: string | null;
  nivel_confianza: number;
  total_registros: number;
  referencia_familia?: FamilyReferenceRangeDTO | null;
  detalle_economico?: {
    mensaje?: string;
    penaliza_ranking_tecnico?: boolean;
    [key: string]: unknown;
  };
}

export interface BulkPurchaseUploadResultDTO {
  total_recibidos: number;
  total_insertados: number;
  codigos_no_encontrados: string[];
}

// --- INTELLIGENCE ---
export type SessionType = "SINGLE" | "BOM_EXCEL";
export type SessionStatus =
  | "PROCESSING"
  | "READY_FOR_REVIEW"
  | "FAILED"
  | "CLOSED";
export type ItemDecisionStatus =
  | "PENDING"
  | "MATCHED"
  | "NEW_CODE_REQUIRED";

export interface ScoredCandidateDTO {
  material_id: number;
  codigo: string;
  texto_breve: string;
  texto_largo?: string | null;
  unidad: string;
  ranking?: number;
  semantic_score: number;
  attribute_score: number;
  rerank_score: number;
  final_score: number;
  pricing_info?: PricingMetricsDTO | null;
}

export interface SingleAnalyzeResponse {
  session_id: number;
  consulta: string;
  consulta_normalizada: string;
  categoria_identificada: string;
  atributos_extraidos: Record<string, unknown>;
  estado_decision: ItemDecisionStatus;
  requiere_nuevo_codigo: boolean;
  resultados: ScoredCandidateDTO[];
}

export interface BomItemSummary {
  matching_item_id: number;
  item_id: number;
  input_text: string;
  normalized_text?: string;
  cantidad: number;
  categoria_identificada: string;
  atributos_extraidos: Record<string, unknown>;
  estado_decision: ItemDecisionStatus;
  requiere_nuevo_codigo?: boolean;
  material_seleccionado_id?: number | null;
  candidates: ScoredCandidateDTO[];
}

export interface BulkBomSyncResponse {
  session_id: number;
  estado: SessionStatus;
  filename: string;
  total_processed: number;
  items: Array<{
    matching_item_id: number;
    item_id: number;
    input_text: string;
    cantidad: number;
    categoria_identificada: string;
    atributos_extraidos: Record<string, unknown>;
    estado_decision: ItemDecisionStatus;
    requiere_nuevo_codigo: boolean;
    best_match: ScoredCandidateDTO | null;
    other_candidates: ScoredCandidateDTO[];
  }>;
}

export interface BulkBomAsyncResponse {
  session_id: number;
  estado: "PROCESSING";
  filename: string;
  total_items: number;
  detail: string;
}

export interface SessionListItem {
  session_id: number;
  tipo: SessionType;
  filename: string | null;
  estado: SessionStatus;
  error_detalle: string;
  total_items: number;
  fecha_creacion: string;
}

export interface SessionListResponse {
  total: number;
  limit: number;
  offset: number;
  results: SessionListItem[];
}

export interface SessionDetailResponse {
  session_id: number;
  tipo: SessionType;
  filename: string | null;
  estado: SessionStatus;
  fecha_creacion: string;
  items: BomItemSummary[];
}

// --- LEARNING ---
export type ResolutionType = "ACCEPTED" | "CORRECTED" | "NEW_MATERIAL";

export interface FeedbackSubmitPayload {
  matching_item_id?: number | null;
  query_texto: string;
  categoria_sugerida: string;
  atributos_sugeridos?: Record<string, unknown>;
  atributos_corregidos?: Record<string, unknown> | null;
  material_sugerido_id?: number | null;
  material_seleccionado_id?: number | null;
  crear_nuevo_material?: boolean;
  nuevo_codigo_provisional?: string | null;
  nueva_unidad?: string;
}

export interface FeedbackSubmitResponse {
  feedback_id: number;
  tipo_resolucion: ResolutionType;
  material_final_id: number | null;
}

export interface DatasetSummaryDTO {
  version: string;
  tipo_modelo: string;
  total_ejemplos: number;
}

export interface CategoryProposalDTO {
  suggested_category_name: string;
  suggested_attributes: string[];
  sample_texts: string[];
  total_items: number;
  material_ids: number[];
}

export interface ApproveCategoryPayload {
  suggested_name: string;
  suggested_attributes: string[];
  material_ids: number[];
}

export interface ApproveCategoryResponse {
  status: string;
  categoria_id: number;
  materiales_actualizados: number;
}

// --- ANALYTICS ---
export interface GlobalDashboardMetrics {
  catalog_summary: {
    total_materiales_registrados: number;
    materiales_borrador_pendientes: number;
    total_categorias_activas: number;
    data_quality_index: number;
  };
  pricing_coverage: {
    total_transacciones_procesadas: number;
    materiales_con_historial_compras: number;
    cobertura_historial_porcentaje: number;
  };
  matching_quality: {
    total_decisiones_auditadas: number;
    aceptaciones_directas: number;
    precision_top1_porcentaje: number;
  };
}