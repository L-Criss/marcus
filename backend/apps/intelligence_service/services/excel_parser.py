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

        desc_corta_col = next(
            (
                c
                for c in df.columns
                if any(
                    k in c
                    for k in [
                        "desc_corta",
                        "descripcion_corta",
                        "descripción corta",
                        "texto_breve",
                        "texto breve",
                        "breve",
                    ]
                )
            ),
            None,
        )
        desc_larga_col = next(
            (
                c
                for c in df.columns
                if any(
                    k in c
                    for k in [
                        "desc_larga",
                        "descripcion_larga",
                        "descripción larga",
                        "texto_largo",
                        "texto largo",
                        "larga",
                    ]
                )
            ),
            None,
        )
        codigo_l_col = next(
            (
                c
                for c in df.columns
                if any(k in c for k in ["codigo_l", "código_l", "codigo l"])
            ),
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

        item_id_col = next(
            (c for c in df.columns if c in ["item_id", "item", "nro", "linea"]),
            None,
        )
        qty_col = next(
            (c for c in df.columns if any(k in c for k in ["cant", "qty", "cantidad"])),
            None,
        )
        uom_col = next(
            (c for c in df.columns if any(k in c for k in ["unid", "uom", "und"])),
            None,
        )

        items: List[Dict[str, Any]] = []
        for idx, row in df.iterrows():
            corta = str(row[desc_col]).strip() if pd.notna(row[desc_col]) else ""
            larga = (
                str(row[desc_larga_col]).strip()
                if desc_larga_col and pd.notna(row[desc_larga_col])
                else ""
            )
            codigo_l = (
                str(row[codigo_l_col]).strip().upper()
                if codigo_l_col and pd.notna(row[codigo_l_col])
                else ""
            )
            if codigo_l.lower() == "nan":
                codigo_l = ""

            partes = [p for p in [corta, larga] if p]
            if codigo_l:
                partes.append(f"CODIGO_L: {codigo_l}")
            raw_text = " | ".join(partes)

            if raw_text:
                item_id_val = idx + 1
                if item_id_col and pd.notna(row[item_id_col]):
                    try:
                        item_id_val = int(float(row[item_id_col]))
                    except (TypeError, ValueError):
                        item_id_val = idx + 1

                qty_val = (
                    float(row[qty_col]) if qty_col and pd.notna(row[qty_col]) else 1.0
                )
                uom_val = (
                    str(row[uom_col]).strip().upper()
                    if uom_col and pd.notna(row[uom_col])
                    else "UND"
                )
                items.append(
                    {
                        "item_id": item_id_val,
                        "raw_text": raw_text,
                        "codigo_l": codigo_l or None,
                        "cantidad": qty_val,
                        "unidad": uom_val,
                    }
                )

        if not items:
            raise ValidationError(
                "El archivo Excel no contiene filas válidas de materiales."
            )

        return items