from pathlib import Path
from typing import List, Dict
import re

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo


OUTPUT_DIR = Path("data/outputs")


# =========================
# UTILIDADES
# =========================

def slugify(texto: str) -> str:
    texto = (texto or "").lower().strip()
    texto = texto.replace("á", "a").replace("é", "e").replace("í", "i")
    texto = texto.replace("ó", "o").replace("ú", "u").replace("ñ", "n")
    texto = re.sub(r"[^a-z0-9]+", "_", texto)
    return re.sub(r"_+", "_", texto).strip("_") or "archivo"


def limpiar_nombre_hoja(nombre: str) -> str:
    nombre = str(nombre or "Hoja")
    nombre = re.sub(r'[:\\/*?\[\]]', '', nombre)
    return nombre[:31]


def extraer_rating_numerico(texto):
    if not texto:
        return None

    match = re.search(r"(\d+(\.\d+)?)", texto)
    if match:
        return float(match.group(1))
    return None


def calcular_prioridad(rating):
    if rating is None:
        return "BAJA"
    if rating >= 4.5:
        return "ALTA"
    if rating >= 4.0:
        return "MEDIA"
    return "BAJA"


def calcular_estado(telefono, whatsapp):
    if whatsapp:
        return "WhatsApp disponible"
    if telefono:
        return "Contactable"
    return "Sin teléfono"


def mensaje_sugerido(categoria, ciudad):
    return (
        f"Hola, buen día. Vi su negocio en Google Maps en la categoría {categoria} "
        f"en {ciudad}. Me gustaría compartirle una propuesta para atraer más clientes. "
        f"¿Puedo enviarle información?"
    )


# =========================
# WORKBOOK
# =========================

def crear_o_cargar(ruta):
    if ruta.exists():
        return load_workbook(ruta)
    wb = Workbook()
    wb.active.title = "LEEME"
    return wb


def estilizar(ws):
    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(color="FFFFFF", bold=True)

    for col in range(1, ws.max_column + 1):
        c = ws.cell(row=1, column=col)
        c.fill = header_fill
        c.font = header_font
        c.alignment = Alignment(horizontal="center")

    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False

    # ancho columnas
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)

        for cell in col:
            val = str(cell.value) if cell.value else ""
            max_len = max(max_len, len(val))

        ws.column_dimensions[col_letter].width = min(max_len + 2, 40)


def crear_leeme(wb, categoria):
    if "LEEME" in wb.sheetnames:
        ws = wb["LEEME"]
        ws.delete_rows(1, ws.max_row)
    else:
        ws = wb.create_sheet("LEEME", 0)

    contenido = [
        ["PRODUCTO", f"Leads de {categoria.title()} en México"],
        ["", ""],
        ["CONTENIDO", "Base de datos lista para contacto"],
        ["WHATSAPP", "Links clickeables incluidos"],
        ["TOP", "Leads filtrados de mayor calidad"],
        ["USO", "Contactar de forma profesional"],
    ]

    for fila in contenido:
        ws.append(fila)

    ws["A1"].font = Font(bold=True, size=13)
    ws.column_dimensions["A"].width = 25
    ws.column_dimensions["B"].width = 90


# =========================
# NORMALIZACIÓN
# =========================

def normalizar(negocio, ciudad, categoria):

    telefono = negocio.get("telefono")
    whatsapp = negocio.get("whatsapp")

    if telefono and not whatsapp:
        nums = re.sub(r"\D", "", telefono)
        if len(nums) == 10:
            whatsapp = f"https://wa.me/52{nums}"

    rating_text = negocio.get("rating")
    rating_num = extraer_rating_numerico(rating_text)

    return {
        "Nombre": negocio.get("nombre"),
        "Teléfono": telefono,
        "WhatsApp": whatsapp,
        "Dirección": negocio.get("direccion"),
        "Ciudad": ciudad,
        "Rating": rating_num,
        "Estado": calcular_estado(telefono, whatsapp),
        "Prioridad": calcular_prioridad(rating_num),
        "Mensaje sugerido": mensaje_sugerido(categoria, ciudad)
    }


# =========================
# HOJAS
# =========================

HEADERS = [
    "Nombre",
    "Teléfono",
    "WhatsApp",
    "Dirección",
    "Ciudad",
    "Rating",
    "Estado",
    "Prioridad",
    "Mensaje sugerido"
]


def escribir_hoja(wb, nombre, filas):

    nombre = limpiar_nombre_hoja(nombre)

    if nombre in wb.sheetnames:
        ws = wb[nombre]
        ws.delete_rows(1, ws.max_row)
    else:
        ws = wb.create_sheet(nombre)

    ws.append(HEADERS)

    for f in filas:
        ws.append([f.get(h) for h in HEADERS])

    # links
    for r in range(2, ws.max_row + 1):
        c = ws[f"C{r}"]
        if c.value:
            c.hyperlink = c.value
            c.value = "Abrir WhatsApp"

    estilizar(ws)


def reconstruir_todos(wb):

    if "TODOS" in wb.sheetnames:
        ws = wb["TODOS"]
        ws.delete_rows(1, ws.max_row)
    else:
        ws = wb.create_sheet("TODOS", 1)

    ws.append(HEADERS)

    for name in wb.sheetnames:
        if name in ["LEEME", "TODOS", "TOP"]:
            continue

        hoja = wb[name]

        for row in hoja.iter_rows(min_row=2, values_only=True):
            if any(row):
                ws.append(row)

    estilizar(ws)


def crear_top(wb):

    if "TOP" in wb.sheetnames:
        ws = wb["TOP"]
        ws.delete_rows(1, ws.max_row)
    else:
        ws = wb.create_sheet("TOP", 2)

    ws.append(HEADERS)

    base = wb["TODOS"]

    for row in base.iter_rows(min_row=2, values_only=True):
        telefono = row[1]
        whatsapp = row[2]
        rating = row[5]

        if telefono and whatsapp and rating and rating >= 4.2:
            ws.append(row)

    estilizar(ws)


# =========================
# MAIN EXPORT
# =========================

def guardar_excel(negocios, ciudad, categoria):

    if not negocios:
        print("⚠️ Sin datos")
        return

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    ruta = OUTPUT_DIR / f"leads_{slugify(categoria)}_mexico.xlsx"

    wb = crear_o_cargar(ruta)

    crear_leeme(wb, categoria)

    filas = [normalizar(n, ciudad, categoria) for n in negocios]

    escribir_hoja(wb, ciudad.upper(), filas)

    reconstruir_todos(wb)

    crear_top(wb)

    wb.save(ruta)

    print(f"💾 Excel actualizado: {ruta}")