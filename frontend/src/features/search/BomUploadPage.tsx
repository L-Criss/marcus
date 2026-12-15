import React, { useState } from 'react';

interface PreviewItem {
  id: string;
  description: string;
  qty: string;
}

export const BomUploadPage: React.FC = () => {
  const [fileName, setFileName] = useState('BOM_Proyecto_Final.xlsx');
  const [progress, setProgress] = useState(75);
  const [previewRows] = useState<PreviewItem[]>([
    { id: '001', description: 'CODO DE ACERO AL CARBONO 90 DEG 2" SCH 40 ASTM A234 WPB', qty: '15 CND' },
    { id: '002', description: 'FLANGE CUELLO SOLDABLE 2" ANSI 150 RF RF A105', qty: '8 PZA' },
    { id: '003', description: 'EMPAQUETADURA GRAFITO CON INSERCION SS316 2" ESPESOR 1/8"', qty: '20 UN' },
    { id: '004', description: 'PERNO ESPARRAGO 5/8" X 4" LARGO CON DOS TUERCAS PESADAS A193 BR7', qty: '64 UN' },
  ]);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      setFileName(e.target.files[0].name);
      setProgress(100); // Forzar simulación completa
    }
  };

  return (
    <div className="fade-in">
      <div className="page-header">
        <h2>Procesamiento Masivo de Listas de Materiales (BOM)</h2>
        <p>Estandarice requisiciones completas de ingeniería mediante cotejo semántico automatizado.</p>
      </div>

      <div className="workspace-layout">
        {/* Panel Izquierdo de Configuración */}
        <div className="panel-left">
          <h3 style={{ fontSize: '16px', color: '#1e3a8a', marginBottom: '15px' }}>1. Cargar Archivo de Ingeniería</h3>
          
          <div className="upload-box" onClick={() => document.getElementById('file-upload-input')?.click()}>
            <span style={{ fontSize: '32px' }}>📊</span>
            <p style={{ fontSize: '14px', fontWeight: 'bold', marginTop: '10px', color: '#065f46' }}>Seleccionar Requisición Excel</p>
            <p style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>o arrastre el archivo directamente aquí</p>
            <input type="file" id="file-upload-input" style={{ display: 'none' }} accept=".xlsx, .xls, .csv" onChange={handleFileChange} />
          </div>

          <h4 style={{ fontSize: '13px', color: '#1e293b', fontWeight: 'bold' }}>Estructura requerida del documento:</h4>
          <ul className="instructions-list">
            <li>La primera columna debe contener el ítem o número correlativo.</li>
            <li>La columna principal debe llamarse <strong>"Descripción Técnica"</strong>.</li>
            <li>Opcional: incluir columnas de cantidad y unidad de medida.</li>
          </ul>

          <div style={{ marginTop: '25px' }}>
            <h4 style={{ fontSize: '13px', color: '#1e293b', fontWeight: 'bold', marginBottom: '5px' }}>Progreso del Análisis Vectorial:</h4>
            <div className="progress-container">
              <div className="progress-bar" style={{ width: `${progress}%` }}></div>
            </div>
            <div className="status-text">Procesando: {progress === 100 ? '100 de 100 filas validadas (100%)' : `75 de 100 filas validadas (${progress}%)`}</div>
          </div>
        </div>

        {/* Panel Derecho de Previsualización */}
        <div className="panel-right">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
            <h3 style={{ fontSize: '16px', color: '#1e3a8a' }}>2. Previsualización y Simulación de Mapeo</h3>
            <span style={{ fontSize: '11px', fontWeight: 'bold', color: '#059669', backgroundColor: '#d1fae5', padding: '4px 8px', borderRadius: '4px' }}>
              {fileName}
            </span>
          </div>

          <p style={{ fontSize: '13px', color: '#64748b', marginBottom: '15px' }}>
            Verifique las filas cargadas antes de procesar los resultados finales con el motor de Inteligencia Artificial.
          </p>

          <table className="preview-table">
            <thead>
              <tr>
                <th style={{ width: '10%', textAlign: 'left' }}>Ítem</th>
                <th style={{ width: '70%', textAlign: 'left' }}>Descripción Detectada del Material</th>
                <th style={{ width: '20%', textAlign: 'left' }}>Cant. / Unidad</th>
              </tr>
            </thead>
            <tbody>
              {previewRows.map((row) => (
                <tr key={row.id}>
                  <td>{row.id}</td>
                  <td>{row.description}</td>
                  <td>{row.qty}</td>
                </tr>
              ))}
            </tbody>
          </table>

          <div style={{ marginTop: '30px' }}>
            <button type="button" className="btn" style={{ backgroundColor: '#059669', color: '#ffffff' }}>
              Procesar y Resolver Similitudes Semánticas
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};