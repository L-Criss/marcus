// frontend/src/utils/erpExcelAdapter.ts
import ExcelJS from "exceljs";

export interface ErpHistoryRow {
  codigo: string;
  texto_breve: string;
  texto_largo: string;
  unidad: string;
  centro: string;
  almacen: string; // siempre en mayúscula o ""
  tiene_pedido: boolean;
  precio_unitario: number;
  moneda: string;
  cantidad: number;
  fecha_compra: string;
  proveedor: string;
}

export interface UniqueMaterialPayload {
  codigo: string;
  texto_breve: string;
  texto_largo: string;
  unidad: string;
  numero_almacen: string;
  centro_costos: string;
  estado: "ACTIVE";
}

export interface BomTemplateRow {
  item_id: string | number;
  descripcion_corta: string;
  descripcion_larga: string;
  codigo_L: string;
  cantidad: number;
  unidad: string;
  descripcion_combinada: string;
}

export interface ExportResultRow {
  item: string | number;
  codigo_L: string;
  desc_corta_bom: string;
  desc_larga_bom: string;
  codigo_asignado: string;
  desc_corta_maestro: string;
  desc_larga_maestro: string;
  unidad: string;
  precio_referencia: number | string | null;
  moneda: string;
  centro: string;
  almacen: string;
}

// --- Helpers internos ---
function cellToString(val: ExcelJS.CellValue): string {
  if (val == null) return "";
  if (typeof val === "object") {
    if ("text" in val && typeof val.text === "string") return val.text.trim();
    if ("result" in val && val.result != null) return String(val.result).trim();
    if (val instanceof Date) return val.toISOString().slice(0, 10);
  }
  return String(val).trim();
}

function cellToNumber(val: ExcelJS.CellValue): number {
  if (val == null) return 0;
  if (typeof val === "number") return Number.isFinite(val) ? val : 0;
  const parsed = Number(cellToString(val).replace(/,/g, ""));
  return Number.isFinite(parsed) ? parsed : 0;
}

async function fetchImageAsBase64(url: string): Promise<string | null> {
  try {
    const res = await fetch(url);
    if (!res.ok) return null;
    const blob = await res.blob();
    return await new Promise((resolve) => {
      const reader = new FileReader();
      reader.onloadend = () => resolve(String(reader.result));
      reader.onerror = () => resolve(null);
      reader.readAsDataURL(blob);
    });
  } catch {
    return null;
  }
}

function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

// --- 1. Unir descripciones para matching ---
export function buildCombinedDescription(
  descCorta?: string,
  descLarga?: string,
  codigoL?: string
): string {
  const parts = [descCorta, descLarga, codigoL]
    .map((p) => (p ?? "").trim())
    .filter((p) => p.length > 0);

  // Evitar duplicados exactos si corta y larga coinciden
  const unique: string[] = [];
  for (const part of parts) {
    if (!unique.some((u) => u.toLowerCase() === part.toLowerCase())) {
      unique.push(part);
    }
  }
  return unique.join(" | ");
}

// --- 2. Leer Excel ERP (historioal_compras.XLSX) ---
export async function parseErpHistoryExcel(file: File): Promise<ErpHistoryRow[]> {
  const buffer = await file.arrayBuffer();
  const wb = new ExcelJS.Workbook();
  await wb.xlsx.load(buffer);

  const ws = wb.worksheets[0];
  if (!ws) throw new Error("El archivo Excel no contiene hojas.");

  const headers: Record<string, number> = {};
  ws.getRow(1).eachCell((cell, colNumber) => {
    headers[cellToString(cell.value)] = colNumber;
  });

  const col = (name: string) => headers[name] ?? -1;
  const rows: ErpHistoryRow[] = [];

  for (let r = 2; r <= ws.rowCount; r++) {
    const row = ws.getRow(r);
    const codigo = col("Material") > 0 ? cellToString(row.getCell(col("Material")).value) : "";
    if (!codigo) continue;

    const texto_breve =
      col("Texto breve de material") > 0
        ? cellToString(row.getCell(col("Texto breve de material")).value)
        : "";
    const texto_largo =
      col("Texto de Pedido de Material") > 0
        ? cellToString(row.getCell(col("Texto de Pedido de Material")).value)
        : "";
    const unidad =
      col("UM de Solped") > 0 ? cellToString(row.getCell(col("UM de Solped")).value) : "UND";
    const centro =
      col("Centro") > 0 ? cellToString(row.getCell(col("Centro")).value) : "";
    const almacen =
      col("Almacén") > 0
        ? cellToString(row.getCell(col("Almacén")).value).toUpperCase()
        : "";

    const pedidoCompra =
      col("Pedido de Compra") > 0
        ? cellToString(row.getCell(col("Pedido de Compra")).value)
        : "";
    const precioPedido =
      col("Precio Pedido") > 0 ? cellToNumber(row.getCell(col("Precio Pedido")).value) : 0;
    const monedaPedido =
      col("Moneda Pedido") > 0 ? cellToString(row.getCell(col("Moneda Pedido")).value) : "";
    const monedaSolped =
      col("Moneda Solped") > 0 ? cellToString(row.getCell(col("Moneda Solped")).value) : "USD";

    rows.push({
      codigo,
      texto_breve,
      texto_largo,
      unidad: unidad || "UND",
      centro,
      almacen,
      tiene_pedido: pedidoCompra.length > 0 && precioPedido > 0,
      precio_unitario: precioPedido,
      moneda: monedaPedido || monedaSolped || "USD",
      cantidad:
        col("Cant Pedido") > 0 ? cellToNumber(row.getCell(col("Cant Pedido")).value) : 0,
      fecha_compra:
        col("Fe.Pedido") > 0 ? cellToString(row.getCell(col("Fe.Pedido")).value) : "",
      proveedor:
        col("Nombre de Proveedor") > 0
          ? cellToString(row.getCell(col("Nombre de Proveedor")).value)
          : "",
    });
  }

  return rows;
}

// --- 3. Extraer materiales únicos para /catalog/materials/bulk/ ---
export function extractUniqueMaterials(rows: ErpHistoryRow[]): UniqueMaterialPayload[] {
  const map = new Map<string, UniqueMaterialPayload>();

  for (const r of rows) {
    const existing = map.get(r.codigo);
    if (!existing) {
      map.set(r.codigo, {
        codigo: r.codigo,
        texto_breve: r.texto_breve,
        texto_largo: r.texto_largo,
        unidad: r.unidad,
        numero_almacen: r.almacen,
        centro_costos: r.centro,
        estado: "ACTIVE",
      });
    } else {
      // Conservar la descripción más completa y almacén si estaba vacío
      if (r.texto_largo.length > existing.texto_largo.length) {
        existing.texto_largo = r.texto_largo;
      }
      if (!existing.numero_almacen && r.almacen) {
        existing.numero_almacen = r.almacen;
      }
    }
  }

  return Array.from(map.values());
}

// --- 4. Generar CSV limpio para /pricing/purchases/bulk/ ---
export function buildPricingCsvFile(rows: ErpHistoryRow[]): File {
  const validRows = rows.filter((r) => r.tiene_pedido);
  const header = "codigo_material,precio_unitario,moneda,cantidad,unidad_compra,fecha,proveedor";
  const esc = (v: string | number) => `"${String(v ?? "").replace(/"/g, '""')}"`;

  const lines = validRows.map((r) =>
    [
      esc(r.codigo),
      r.precio_unitario,
      esc(r.moneda),
      r.cantidad,
      esc(r.unidad),
      esc(r.fecha_compra),
      esc(r.proveedor),
    ].join(",")
  );

  const csvContent = [header, ...lines].join("\n");
  return new File([csvContent], "compras_erp_normalizado.csv", { type: "text/csv" });
}

// --- 5. Descargar Plantilla_BOM_MARCUS_ING.xlsx ---
export interface BusinessRuleColumn {
  clave_columna: string;
  nombre: string;
}

export async function downloadBomTemplateExcel(
  selectedRules: BusinessRuleColumn[] = [{ clave_columna: "codigo_L", nombre: "Codigo L" }]
) {
  const wb = new ExcelJS.Workbook();
  const ws = wb.addWorksheet("BOM_ING");

  ws.columns = [
    { header: "item_id", key: "item_id", width: 12 },
    { header: "descripcion_corta", key: "descripcion_corta", width: 38 },
    { header: "descripcion_larga", key: "descripcion_larga", width: 52 },
    ...selectedRules.map((r) => ({
      header: r.clave_columna,
      key: r.clave_columna,
      width: 20,
    })),
    { header: "cantidad", key: "cantidad", width: 12 },
    { header: "unidad", key: "unidad", width: 12 },
  ];

  const headerRow = ws.getRow(1);
  headerRow.font = { bold: true, color: { argb: "FFFFFFFF" } };
  headerRow.fill = {
    type: "pattern",
    pattern: "solid",
    fgColor: { argb: "FF0F172A" },
  };
  headerRow.alignment = { vertical: "middle", horizontal: "center" };
  headerRow.height = 24;

  const sampleRow: Record<string, string | number> = {
    item_id: 1,
    descripcion_corta: 'SOCKOLET SW. 3000LB, MSS-SP-97, MAT. AC. CARBONO, ASTM A-105, 2"x3/4"',
    descripcion_larga: "",
    cantidad: 10,
    unidad: "UND",
  };
  selectedRules.forEach((r) => {
    sampleRow[r.clave_columna] = r.clave_columna === "codigo_L" ? "L-343-H2" : "";
  });
  ws.addRow(sampleRow);

  const lastColLetter = ws.getColumn(ws.columns.length).letter;
  ws.autoFilter = `A1:${lastColLetter}1`;

  const buffer = await wb.xlsx.writeBuffer();
  downloadBlob(
    new Blob([buffer], {
      type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }),
    "Plantilla_BOM_MARCUS_ING.xlsx"
  );
}

// --- 6. Leer Plantilla_BOM_MARCUS_ING.xlsx ---
export async function parseBomTemplateExcel(file: File): Promise<BomTemplateRow[]> {
  const buffer = await file.arrayBuffer();
  const wb = new ExcelJS.Workbook();
  await wb.xlsx.load(buffer);

  const ws = wb.worksheets[0];
  if (!ws) throw new Error("El archivo Excel BOM no contiene hojas.");

  const headers: Record<string, number> = {};
  ws.getRow(1).eachCell((cell, colNumber) => {
    headers[cellToString(cell.value).toLowerCase()] = colNumber;
  });

  const col = (...names: string[]) => {
    for (const name of names) {
      const idx = headers[name.toLowerCase()];
      if (idx && idx > 0) return idx;
    }
    return -1;
  };

  const rows: BomTemplateRow[] = [];

  for (let r = 2; r <= ws.rowCount; r++) {
    const row = ws.getRow(r);
    const cCorta = col("descripcion_corta", "desc_corta");
    const cLarga = col("descripcion_larga", "descripcion_larga (opcional)", "desc_larga");
    const cCodigoL = col("codigo_l", "codigo_l (opcional)", "codigo l");
    const cItemId = col("item_id", "item");
    const cCantidad = col("cantidad", "cant");
    const cUnidad = col("unidad", "uom");

    const descCorta = cCorta > 0 ? cellToString(row.getCell(cCorta).value) : "";
    const descLarga = cLarga > 0 ? cellToString(row.getCell(cLarga).value) : "";
    const codigoL = cCodigoL > 0 ? cellToString(row.getCell(cCodigoL).value) : "";

    if (!descCorta && !descLarga && !codigoL) continue;

    rows.push({
      item_id: cItemId > 0 ? cellToString(row.getCell(cItemId).value) || r - 1 : r - 1,
      descripcion_corta: descCorta,
      descripcion_larga: descLarga,
      codigo_L: codigoL,
      cantidad: cCantidad > 0 ? cellToNumber(row.getCell(cCantidad).value) : 1,
      unidad: cUnidad > 0 ? cellToString(row.getCell(cUnidad).value) || "UND" : "UND",
      descripcion_combinada: buildCombinedDescription(descCorta, descLarga, codigoL),
    });
  }

  return rows;
}

// --- 7. Exportar Resultados Excel con logos REPSOL (izq) y SGS (der) ---
export async function exportMatchingResultsExcel(
  rows: ExportResultRow[],
  meta: { centro: string; almacen: string; incluirSinAlmacen: boolean }
) {
  const wb = new ExcelJS.Workbook();
  const ws = wb.addWorksheet("Resultados_Matching");

  // Cargar logos desde /public
  const [repsolB64, sgsB64] = await Promise.all([
    fetchImageAsBase64("/REPSOL.png"),
    fetchImageAsBase64("/SGS.png"),
  ]);

  // Espacio para encabezado corporativo (filas 1 a 4)
  ws.getRow(1).height = 24;
  ws.getRow(2).height = 22;
  ws.getRow(3).height = 20;
  ws.getRow(4).height = 10;

  if (repsolB64) {
    const repsolId = wb.addImage({ base64: repsolB64, extension: "png" });
    ws.addImage(repsolId, {
      tl: { col: 0, row: 0 },
      ext: { width: 150, height: 55 },
    });
  }

  if (sgsB64) {
    const sgsId = wb.addImage({ base64: sgsB64, extension: "png" });
    ws.addImage(sgsId, {
      tl: { col: 10, row: 0 },
      ext: { width: 130, height: 55 },
    });
  }

  // Título centrado
  ws.mergeCells("C1:J2");
  const titleCell = ws.getCell("C1");
  titleCell.value = "REPORTE DE MATCHING DE MATERIALES — MARCUS";
  titleCell.font = { bold: true, size: 14, color: { argb: "FF0F172A" } };
  titleCell.alignment = { vertical: "middle", horizontal: "center" };

  ws.mergeCells("C3:J3");
  const subCell = ws.getCell("C3");
  subCell.value = `Fecha: ${new Date().toLocaleDateString()}  |  Centro: ${
    meta.centro || "Todos"
  }  |  Almacén: ${meta.almacen || "Todos"}  |  Incluye sin almacén: ${
    meta.incluirSinAlmacen ? "Sí" : "No"
  }`;
  subCell.font = { size: 10, color: { argb: "FF475569" } };
  subCell.alignment = { vertical: "middle", horizontal: "center" };

  // Las 12 columnas exactas solicitadas
  const columns = [
    { header: "Item", key: "item", width: 10 },
    { header: "Codigo_L", key: "codigo_L", width: 16 },
    { header: "Desc. Corta BOM", key: "desc_corta_bom", width: 32 },
    { header: "Desc. Larga BOM", key: "desc_larga_bom", width: 42 },
    { header: "Código Asignado", key: "codigo_asignado", width: 18 },
    { header: "Desc. Corta Maestro", key: "desc_corta_maestro", width: 32 },
    { header: "Desc. Larga Maestro", key: "desc_larga_maestro", width: 42 },
    { header: "Unidad", key: "unidad", width: 10 },
    { header: "Precio Referencia", key: "precio_referencia", width: 18 },
    { header: "Moneda", key: "moneda", width: 10 },
    { header: "Centro", key: "centro", width: 10 },
    { header: "Almacén", key: "almacen", width: 12 },
  ];

  // Escribir encabezados en fila 5
  const headerRow = ws.getRow(5);
  columns.forEach((col, i) => {
    const cell = headerRow.getCell(i + 1);
    cell.value = col.header;
    cell.font = { bold: true, color: { argb: "FFFFFFFF" }, size: 10 };
    cell.fill = {
      type: "pattern",
      pattern: "solid",
      fgColor: { argb: "FF1E293B" },
    };
    cell.alignment = { vertical: "middle", horizontal: "center", wrapText: true };
    ws.getColumn(i + 1).width = col.width;
  });
  headerRow.height = 26;

  // Escribir filas de datos desde fila 6
  rows.forEach((r, idx) => {
    const row = ws.getRow(6 + idx);
    const values = [
      r.item,
      r.codigo_L,
      r.desc_corta_bom,
      r.desc_larga_bom,
      r.codigo_asignado,
      r.desc_corta_maestro,
      r.desc_larga_maestro,
      r.unidad,
      r.precio_referencia ?? "",
      r.moneda,
      r.centro,
      r.almacen,
    ];
    values.forEach((v, i) => {
      const cell = row.getCell(i + 1);
      cell.value = v;
      cell.alignment = { vertical: "top", wrapText: true };
      cell.border = {
        bottom: { style: "thin", color: { argb: "FFE2E8F0" } },
      };
      if (idx % 2 === 1) {
        cell.fill = {
          type: "pattern",
          pattern: "solid",
          fgColor: { argb: "FFF8FAFC" },
        };
      }
    });
  });

  ws.autoFilter = "A5:L5";

  const buffer = await wb.xlsx.writeBuffer();
  downloadBlob(
    new Blob([buffer], {
      type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }),
    `Reporte_Matching_MARCUS_${new Date().toISOString().slice(0, 10)}.xlsx`
  );
}

// --- 8. Descargar Plantilla_Catalogo_MARCUS.xlsx (formato propio del maestro) ---
export async function downloadCatalogTemplateExcel() {
  const wb = new ExcelJS.Workbook();
  const ws = wb.addWorksheet("Catalogo_Master");

  ws.columns = [
    { header: "codigo", key: "codigo", width: 18 },
    { header: "texto_breve", key: "texto_breve", width: 40 },
    { header: "texto_largo", key: "texto_largo", width: 55 },
    { header: "unidad", key: "unidad", width: 12 },
    { header: "centro_costos", key: "centro_costos", width: 15 },
    { header: "numero_almacen", key: "numero_almacen", width: 16 },
  ];

  const headerRow = ws.getRow(1);
  headerRow.font = { bold: true, color: { argb: "FFFFFFFF" } };
  headerRow.fill = {
    type: "pattern",
    pattern: "solid",
    fgColor: { argb: "FF0F172A" },
  };
  headerRow.alignment = { vertical: "middle", horizontal: "center" };
  headerRow.height = 24;

  ws.addRow({
    codigo: "2000068992",
    texto_breve: 'ESPARRAGO 5/8"X100MM A193-B7+ 2T A194-2H',
    texto_largo: 'ESPARRAGO + 2T Ø 5/8" x 100MM ASTM A-193 Gr. B7 / ASTM A-194 Gr. 2H',
    unidad: "UND",
    centro_costos: "8101",
    numero_almacen: "A008",
  });

  ws.autoFilter = "A1:F1";

  const buffer = await wb.xlsx.writeBuffer();
  downloadBlob(
    new Blob([buffer], {
      type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }),
    "Plantilla_Catalogo_MARCUS.xlsx"
  );
}

// --- 9. Leer Plantilla_Catalogo_MARCUS.xlsx ---
export async function parseCatalogTemplateExcel(
  file: File
): Promise<UniqueMaterialPayload[]> {
  const buffer = await file.arrayBuffer();
  const wb = new ExcelJS.Workbook();
  await wb.xlsx.load(buffer);

  const ws = wb.worksheets[0];
  if (!ws) throw new Error("El archivo Excel de catálogo no contiene hojas.");

  const headers: Record<string, number> = {};
  ws.getRow(1).eachCell((cell, colNumber) => {
    headers[cellToString(cell.value).toLowerCase()] = colNumber;
  });

  const col = (name: string) => headers[name.toLowerCase()] ?? -1;
  if (col("codigo") < 0 || col("texto_breve") < 0) {
    throw new Error(
      "La plantilla debe contener al menos las columnas 'codigo' y 'texto_breve'."
    );
  }

  const map = new Map<string, UniqueMaterialPayload>();

  for (let r = 2; r <= ws.rowCount; r++) {
    const row = ws.getRow(r);
    const codigo = cellToString(row.getCell(col("codigo")).value);
    const texto_breve = cellToString(row.getCell(col("texto_breve")).value);
    if (!codigo || !texto_breve) continue;

    const texto_largo =
      col("texto_largo") > 0
        ? cellToString(row.getCell(col("texto_largo")).value)
        : "";
    const unidad =
      col("unidad") > 0
        ? cellToString(row.getCell(col("unidad")).value).toUpperCase() || "UND"
        : "UND";
    const centro =
      col("centro_costos") > 0
        ? cellToString(row.getCell(col("centro_costos")).value)
        : "";
    const almacen =
      col("numero_almacen") > 0
        ? cellToString(row.getCell(col("numero_almacen")).value).toUpperCase()
        : "";

    // Deduplicar si el Excel repite un código internamente
    if (!map.has(codigo)) {
      map.set(codigo, {
        codigo,
        texto_breve,
        texto_largo,
        unidad,
        centro_costos: centro,
        numero_almacen: almacen,
        estado: "ACTIVE",
      });
    }
  }

  return Array.from(map.values());
}