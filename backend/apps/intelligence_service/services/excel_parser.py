# backend/apps/intelligence_service/services/excel_parser.py
from io import BytesIO
from typing import List, Dict, Any
import pandas as pd
from shared.exceptions import ValidationError


class ExcelParserService:
    @staticmethod
    def parse_bom_file(file_bytes: bytes) -> List[Dict[str, Any]]:
        try:
            df = pd.read_excel(BytesIO(file_bytes))
        except Exception as e:
            raise ValidationError(f"Error al leer el archivo Excel: {str(e)}")

        df.columns = [str(col).strip().lower() for col in df.columns]

        # Priorizar columnas reales de descripción antes de caer en 'item'
        desc_corta_col = next(
            (c for c in df.columns if any(k in c for k in ["desc_corta", "descripcion_corta", "descripción corta", "texto_breve", "texto breve", "breve"])),
            None,
        )
        desc_larga_col = next(
            (c for c in df.columns if any(k in c for k in ["desc_larga", "descripcion_larga", "descripción larga", "texto_largo", "texto largo", "larga"])),
            None,
        )
        desc_col = desc_corta_col or next(
            (c for c in df.columns if any(k in c for k in ["desc", "texto", "material"])),
            None,
        )
        if not desc_col:
            raise ValidationError(
                "No se encontró una columna de descripción ('descripción', 'texto' o 'material') en el archivo Excel."
            )

        qty_col = next((c for c in df.columns if any(k in c for k in ["cant", "qty", "cantidad"])), None)
        uom_col = next((c for c in df.columns if any(k in c for k in ["unid", "uom", "und"])), None)

        items: List[Dict[str, Any]] = []
        for idx, row in df.iterrows():
            corta = str(row[desc_col]).strip() if pd.notna(row[desc_col]) else ""
            larga = str(row[desc_larga_col]).strip() if desc_larga_col and pd.notna(row[desc_larga_col]) else ""
            raw_text = f"{corta} | {larga}".strip(" |") if (corta or larga) else ""

            if raw_text:
                qty_val = float(row[qty_col]) if qty_col and pd.notna(row[qty_col]) else 1.0
                uom_val = str(row[uom_col]).strip().upper() if uom_col and pd.notna(row[uom_col]) else "UND"
                items.append(
                    {
                        "item_id": idx + 1,
                        "raw_text": raw_text,
                        "cantidad": qty_val,
                        "unidad": uom_val,
                    }
                )

        if not items:
            raise ValidationError("El archivo Excel no contiene filas válidas de materiales.")

        return items