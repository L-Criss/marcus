import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchDescription, setSearchDescription] = useState('');

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchDescription.trim()) {
      navigate(`/catalogo?search=${encodeURIComponent(searchDescription)}`);
    }
  };

  return (
    <div className="fade-in">
      <div className="welcome-section">
        <h2>Gestión Avanzada de Materiales Técnicos</h2>
        <p>Seleccione el método de validación para mitigar la duplicidad en el catálogo maestro.</p>
      </div>

      <div className="split-container">
        {/* Panel Izquierdo: NLP Input */}
        <div className="split-card">
          <div className="card-header">
            <div className="card-icon">🔍</div>
            <h3>Búsqueda Individual</h3>
            <p>Identifique materiales similares o existentes mediante lenguaje natural estructurado.</p>
          </div>
          
          <form onSubmit={handleSearchSubmit}>
            <div className="form-group">
              <label htmlFor="search-input">Descripción Técnica del Material</label>
              <textarea
                id="search-input"
                className="form-control"
                rows={4}
                placeholder="Ej. Perno hexagonal de acero inoxidable 1/2 pulgada grado 8 con recubrimiento galvanizado..."
                value={searchDescription}
                onChange={(e) => setSearchDescription(e.target.value)}
                required
              />
            </div>
            <button type="submit" className="btn btn-primary">Analizar Especificación</button>
            <span className="microcopy-hint">El motor NLP comparará el texto con la base vectorial histórica.</span>
          </form>
        </div>

        {/* Panel Derecho: Trigger de Procesamiento por Lotes */}
        <div className="split-card" style={{ borderTop: '3px solid #059669' }}>
          <div className="card-header">
            <div className="card-icon" style={{ color: '#059669' }}>📊</div>
            <h3>Carga Masiva de Listas (BOM)</h3>
            <p>Suba listas completas de materiales en formatos de ingeniería para estandarización en lote.</p>
          </div>
          
          <div className="form-group">
            <label>Archivo de Entrada (Excel / Lista de Materiales)</label>
            <div className="drop-zone" onClick={() => navigate('/bom')}>
              <span style={{ fontSize: '24px', color: '#059669' }}>📥</span>
              <div className="drop-zone-text">
                <strong>Arrastre su archivo Excel aquí</strong> u ordene la importación
              </div>
              <span style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginTop: '5px' }}>
                Formatos aceptados: .xlsx, .xls, .csv
              </span>
            </div>
          </div>
          
          <button type="button" onClick={() => navigate('/bom')} className="btn btn-magnified">
            Iniciar Importación de Listas
          </button>
          <span className="microcopy-hint">Recomendado para ingenieros de proyectos y especialistas de procura.</span>
        </div>
      </div>
    </div>
  );
};