import React, { useState, useEffect } from 'react';
import { Link, useSearchParams } from 'react-router-dom';

export interface MaterialItem {
  sapCode: string;
  description: string;
  category: string;
  unit: string;
  status: 'Validado' | 'En Revisión';
}

export const CatalogPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [filterText, setFilterText] = useState(searchParams.get('search') || '');

  const [materials] = useState<MaterialItem[]>([
    { sapCode: '10002341', description: 'PERNO HEXAGONAL ACERO INOXIDABLE 1/2" X 2" GRADO 8 A325', category: 'Fijaciones', unit: 'UN', status: 'Validado' },
    { sapCode: '10002342', description: 'PERNO HEXAGONAL ACERO INOXIDABLE 1/2" X 3" GRADO 8 A325', category: 'Fijaciones', unit: 'UN', status: 'Validado' },
    { sapCode: '10005891', description: 'VALVULA DE BOLA 2" PASO TOTAL BRIDADA ANSI 150 ACERO AL CARBONO', category: 'Válvulas', unit: 'PZA', status: 'Validado' },
    { sapCode: '10007412', description: 'EMPAQUETADURA ESPIRALADA 2" ANSI 150 FLEXITALLIC', category: 'Sellados', unit: 'UN', status: 'En Revisión' },
    { sapCode: '10009534', description: 'TUBO ACERO AL CARBONO 4" SCH 40 SIN COSTURA ASTM A106 GR.B', category: 'Tuberías', unit: 'MTR', status: 'Validado' }
  ]);

  useEffect(() => {
    const query = searchParams.get('search');
    if (query) setFilterText(query);
  }, [searchParams]);

  const filteredMaterials = materials.filter(item => 
    item.description.toLowerCase().includes(filterText.toLowerCase()) ||
    item.sapCode.includes(filterText) ||
    item.category.toLowerCase().includes(filterText.toLowerCase())
  );

  const handleFilterChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setFilterText(val);
    if (val) {
      setSearchParams({ search: val });
    } else {
      searchParams.delete('search');
      setSearchParams(searchParams);
    }
  };

  return (
    <div className="fade-in">
      <div className="page-header">
        <h2>Catálogo Histórico de Materiales Técnicos</h2>
        <p>Repositorio central de datos maestros estandarizados para consulta y gobernanza industrial.</p>
      </div>

      <div className="catalog-filter-box">
        <div className="filter-layout">
          <div className="filter-cell filter-input-wrapper">
            <input 
              type="text" 
              className="form-control" 
              placeholder="Filtrar por código SAP, palabras clave de descripción o categoría técnica..."
              value={filterText}
              onChange={handleFilterChange}
            />
          </div>
        </div>
      </div>

      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th style={{ width: '15%' }}>Código SAP</th>
              <th style={{ width: '45%' }}>Descripción Técnica Estandarizada</th>
              <th style={{ width: '15%' }}>Categoría</th>
              <th style={{ width: '10%' }}>Unidad</th>
              <th style={{ width: '15%' }}>Estado GID</th>
            </tr>
          </thead>
          <tbody>
            {filteredMaterials.length > 0 ? (
              filteredMaterials.map((material) => (
                <tr key={material.sapCode}>
                  <td>
                    <Link to={`/material/${material.sapCode}`} style={{ color: '#2563eb', fontWeight: 'bold', textDecoration: 'none' }}>
                      {material.sapCode}
                    </Link>
                  </td>
                  <td>{material.description}</td>
                  <td>{material.category}</td>
                  <td>{material.unit}</td>
                  <td>
                    <span className={`badge ${material.status === 'Validado' ? 'badge-active' : 'badge-review'}`}>
                      {material.status}
                    </span>
                  </td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={5} style={{ textAlign: 'center', color: '#64748b', padding: '30px' }}>
                  No se encontraron registros que coincidan con la búsqueda.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};