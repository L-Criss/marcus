#apps/search_service/services.py
import pandas as pd
from io import BytesIO
from typing import List, Dict, Any
from shared.exceptions import ValidationError

class ExcelParserService:
    @staticmethod
    def parse_bom_file(file_bytes: bytes) -> List[Dict[str, Any]]:
        """
        Extrae ítems y cantidades de un archivo Excel de ingeniería (BOM),
        buscando dinámicamente columnas de descripción y cantidad.
        """
        try:
            df = pd.read_excel(BytesIO(file_bytes))
        except Exception as e:
            raise ValidationError(f"Error al leer el archivo Excel: {str(e)}")

        # Normalizar encabezados
        df.columns = [str(col).strip().lower() for col in df.columns]

        # Identificar columna de descripción (ej: 'descripcion', 'texto', 'material')
        desc_col = next((c for c in df.columns if any(k in c for k in ['desc', 'texto', 'material', 'item'])), None)
        if not desc_col:
            raise ValidationError("No se encontró una columna de descripción ('descripción', 'texto' o 'material') en el archivo Excel.")

        # Identificar columna de cantidad (opcional, default: 1.0)
        qty_col = next((c for c in df.columns if any(k in c for k in ['cant', 'qty', 'cantidad'])), None)

        items = []
        for idx, row in df.iterrows():
            if pd.notna(row[desc_col]):
                qty_val = float(row[qty_col]) if qty_col and pd.notna(row[qty_col]) else 1.0
                items.append({
                    "item_id": idx + 1,
                    "raw_text": str(row[desc_col]).strip(),
                    "cantidad": qty_val
                })
        
        return items