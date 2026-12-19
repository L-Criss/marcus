// frontend/src/App.tsx
import React from "react";
import { BrowserRouter } from "react-router-dom";
import { MainLayout } from "./layouts/MainLayout";
import { AppRoutes } from "./routes";
import { CatalogUploadProvider } from "./context/CatalogUploadContext"; // <-- Agregado

export const App: React.FC = () => (
  <BrowserRouter>
    <CatalogUploadProvider> {/* <-- Agregado */}
      <MainLayout>
        <AppRoutes />
      </MainLayout>
    </CatalogUploadProvider> {/* <-- Agregado */}
  </BrowserRouter>
);

export default App;