// frontend/src/routes/index.tsx
import React from "react";
import { Routes, Route } from "react-router-dom";

import DashboardPage from "../features/dashboard/DashboardPage";
import CatalogPage from "../features/catalog/CatalogPage";
import DetailPage from "../features/catalog/DetailPage";
import BomUploadPage from "../features/search/BomUploadPage";
import SessionsPage from "../features/sessions/SessionsPage";
import PricingPage from "../features/pricing/PricingPage";
import LearningPage from "../features/learning/LearningPage";
import KnowledgePage from "../features/knowledge/KnowledgePage";
import StrategyLabPage from "../features/experiments/StrategyLabPage";

export const AppRoutes: React.FC = () => (
  <Routes>
    <Route path="/" element={<DashboardPage />} />
    <Route path="/catalogo" element={<CatalogPage />} />
    <Route path="/material/:id" element={<DetailPage />} />
    <Route path="/bom" element={<BomUploadPage />} />
    <Route path="/sesiones" element={<SessionsPage />} />
    <Route path="/pricing" element={<PricingPage />} />
    <Route path="/learning" element={<LearningPage />} />
    <Route path="/knowledge" element={<KnowledgePage />} />
    <Route path="/experiments" element={<StrategyLabPage />} />

    <Route
      path="*"
      element={
        <div className="panel" style={{ textAlign: "center", padding: 36 }}>
          <h2 style={{ margin: 0 }}>404 — Recurso no encontrado</h2>
          <p style={{ color: "var(--text-secondary)" }}>
            La ruta solicitada no existe en MARCUS.
          </p>
        </div>
      }
    />
  </Routes>
);
