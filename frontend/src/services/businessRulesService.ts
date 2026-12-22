// frontend/src/services/businessRulesService.ts
import { apiRequest } from "../api/client";

export interface BusinessRuleDTO {
  id: number;
  nombre: string;
  clave_columna: string;
  descripcion_ia: string;
  patron_regex_opcional: string;
  modo_coincidencia: "EXACT_CANONICAL" | "CONTAINS";
  prioridad: number;
  activa_por_defecto: boolean;
  activo: boolean;
}

export interface CreateBusinessRulePayload {
  nombre: string;
  clave_columna: string;
  descripcion_ia?: string;
  patron_regex_opcional?: string;
  modo_coincidencia?: "EXACT_CANONICAL" | "CONTAINS";
  prioridad?: number;
  activa_por_defecto?: boolean;
}

export const businessRulesService = {
  listRules() {
    return apiRequest<BusinessRuleDTO[]>("/business-rules/");
  },

  createRule(payload: CreateBusinessRulePayload) {
    return apiRequest<BusinessRuleDTO>("/business-rules/", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  deleteRule(ruleId: number) {
    return apiRequest<void>(`/business-rules/${ruleId}/`, {
      method: "DELETE",
    });
  },
};