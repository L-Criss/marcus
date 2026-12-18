// frontend/src/services/learningService.ts
import { apiRequest } from "../api/client";
import type {
  ApproveCategoryPayload,
  ApproveCategoryResponse,
  CategoryProposalDTO,
  DatasetSummaryDTO,
  FeedbackSubmitPayload,
  FeedbackSubmitResponse,
} from "../types/marcus";

export const learningService = {
  submitFeedback(payload: FeedbackSubmitPayload) {
    return apiRequest<FeedbackSubmitResponse>("/learning/feedback/", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  compileDataset(version: string) {
    return apiRequest<DatasetSummaryDTO>("/learning/dataset/compile/", {
      method: "POST",
      body: JSON.stringify({ version }),
    });
  },

  discoverCategories() {
    return apiRequest<CategoryProposalDTO[]>("/learning/taxonomy/discover/", {
      timeoutMs: 90000,
    });
  },

  approveCategory(payload: ApproveCategoryPayload) {
    return apiRequest<ApproveCategoryResponse>("/learning/taxonomy/approve/", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};