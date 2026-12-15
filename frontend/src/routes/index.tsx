import React from 'react';
import { Routes, Route } from 'react-router-dom';
import { DashboardPage } from '../features/dashboard/DashboardPage';
import { CatalogPage } from '../features/catalog/CatalogPage';
import { BomUploadPage } from '../features/search/BomUploadPage';
import { DetailPage } from '../features/catalog/DetailPage';

export const AppRoutes: React.FC = () => {
  return (
    <Routes>
      <Route path="/" element={<DashboardPage />} />
      <Route path="/catalogo" element={<CatalogPage />} />
      <Route path="/bom" element={<BomUploadPage />} />
      <Route path="/material/:id" element={<DetailPage />} />
      <Route path="*" element={<div style={{ padding: '20px', textAlign: 'center' }}><h3>404 - Recurso No Encontrado</h3></div>} />
    </Routes>
  );
};