// frontend/src/services/knowledgeService.ts
import { apiRequest } from "../api/client";
import type { CategoryDTO, SynonymDTO } from "../types/marcus";

export const knowledgeService = {
  listCategories() {
    return apiRequest<CategoryDTO[]>("/knowledge/categories/");
  },

  createCategory(payload: {
    nombre: string;
    schema_atributos: Record<string, unknown>;
  }) {
    return apiRequest<CategoryDTO>("/knowledge/categories/", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  listSynonyms() {
    return apiRequest<SynonymDTO[]>("/knowledge/synonyms/");
  },

  createSynonym(payload: { termino: string; equivalente: string }) {
    return apiRequest<SynonymDTO>("/knowledge/synonyms/", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};