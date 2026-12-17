const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

export interface Material {
  id: number;
  nombre: string;
  categoria: string;
  densidad: number;
  resistencia_traccion: number;
  precio_estimado: number;
}

export const materialService = {
  // Obtener materiales con filtros opcionales para el catálogo
  getMateriales: async (search?: string, categoria?: string): Promise<Material[]> => {
    let url = `${API_BASE_URL}/materiales/`;
    const params = new URLSearchParams();
    
    if (search) params.append('search', search);
    if (categoria) params.append('categoria', categoria);
    if (params.toString()) url += `?${params.toString()}`;

    const response = await fetch(url);
    if (!response.ok) throw new Error('Error al conectar con el servidor.');
    return response.json();
  },

  // Subir archivo BOM (Bill of Materials) a Django
  uploadBom: async (file: File): Promise<{ procesados: number; materiales: Material[] }> => {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${API_BASE_URL}/bom/upload/`, {
      method: 'POST',
      body: formData, // Fetch añade automáticamente el Content-Type multipart/form-data
    });

    if (!response.ok) throw new Error('Error al procesar el archivo BOM.');
    return response.json();
  }
};