import React from 'react';
import { useParams, Link } from 'react-router-dom';

export const DetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();

  // Simulación de búsqueda en base vectorial
  const mockMaterial = {
    sapCode: id || '10002341',
    description: 'PERNO HEXAGONAL ACERO INOXIDABLE 1/2" X 2" GRADO 8 A325',
    category: 'Fijaciones y Tornillería Industrial',
    unit: 'UN (Unidad)',
    status: 'Validado',
    nlpScore: '99.4%',
    unspcode: '31161501',
    lastReview: '2026-03-15',
    reviewer: 'Ing. Arnaldo Silva (Data Steward)'
  };

  return (
    <div className="fade-in">
      <Link to="/catalogo" className="back-link">← Volver al Catálogo Maestro</Link>
      
      <div className="page-header">
        <h2>Ficha Técnica del Material Maestro</h2>
        <p>Gobernanza de Datos e Información de Similitud Vectorial de Catálogo Central.</p>
      </div>

      <div className="detail-card">
        <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '2px solid #e2e8f0', paddingBottom: '15px', marginBottom: '20px', flexWrap: 'wrap', gap: '10px' }}>
          <h3 style={{ color: '#1e3a8a', fontSize: '18px' }}>Código ERP/SAP: <span style={{ color: '#2563eb' }}>{mockMaterial.sapCode}</span></h3>
          <span className={`badge ${mockMaterial.status === 'Validado' ? 'badge-active' : 'badge-review'}`}>
            {mockMaterial.status}
          </span>
        </div>

        <div className="detail-grid">
          <div>
            <div className="info-group">
              <label>Confianza de Emparejamiento NLP</label>
              <p style={{ color: '#059669', fontWeight: 'bold', fontSize: '18px' }}>{mockMaterial.nlpScore}</p>
            </div>
            <div className="info-group">
              <label>Categoría del Catálogo</label>
              <p>{mockMaterial.category}</p>
            </div>
            <div className="info-group">
              <label>Código Estándar UNSPSC</label>
              <p>{mockMaterial.unspcode}</p>
            </div>
          </div>

          <div>
            <div className="info-group">
              <label>Descripción Técnica Normalizada Estándar</label>
              <p style={{ fontWeight: '600', color: '#0f172a', backgroundColor: '#f8fafc', padding: '12px', borderRadius: '6px', border: '1px solid #e2e8f0' }}>
                {mockMaterial.description}
              </p>
            </div>
            <div className="info-group" style={{ border: 'none' }}>
              <label>Última Auditoría de Duplicidad</label>
              <p style={{ fontSize: '13px', color: '#475569' }}>
                Procesado el {mockMaterial.lastReview} por {mockMaterial.reviewer}.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};