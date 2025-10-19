# -*- coding: utf-8 -*-
"""
Consolidado de filas 'TOTAL' con nuevo esquema y columna 'Extraido'.

Encabezados finales (54):
Peaje, Mes, Extraido,
1 (S1), 1 REV (S1), 1E (S1), 2 (S1), 2 REV (S1), 2E (S1), 3 (S1), 3 REV (S1),
4 (S1), 4 REV (S1), 5 (S1), 5 REV (S1), 6 (S1), 6 REV (S1), 7 (S1), 7 REV (S1),
E.A (S1), E.G (S1), E.R (S1), E.C (S1), TOTAL CON EXCENTOS (S1),
1 (S2), 1 REV (S2), 1E (S2), 2 (S2), 2 REV (S2), 2E (S2), 3 (S2), 3 REV (S2),
4 (S2), 4 REV (S2), 5 (S2), 5 REV (S2), 6 (S2), 6 REV (S2), 7 (S2), 7 REV (S2),
E.A (S2), E.G (S2), E.R (S2), E.C (S2), TOTAL CON EXCENTOS (S2),
TOTAL SENTIDO 1 Y 2 CON EXCENTOS, I, II, III, IV, V, VI, VII, TOTAL EXENTOS LEY 787.

Requisitos: pip install pandas openpyxl xlrd
"""

import re
from pathlib import Path
from typing import Optional, List, Tuple

import pandas as pd

# === Configura esta ruta a tu carpeta raíz que contiene los Excels por mes ===
ROOT_DIR = Path(r"C:\Users\Alejandro\OneDrive - Universidad de los Andes\10. Asistente_202520\Datos\Proyecto\Entrega1\UTPN\Trafico PMU\2025")

# ---------- Esquema de salida ----------
HEADERS_AFTER = [
    # S1
    "1 (S1)", "1 REV (S1)", "1E (S1)", "2 (S1)", "2 REV (S1)", "2E (S1)",
    "3 (S1)", "3 REV (S1)", "4 (S1)", "4 REV (S1)", "5 (S1)", "5 REV (S1)",
    "6 (S1)", "6 REV (S1)", "7 (S1)", "7 REV (S1)",
    "E.A (S1)", "E.G (S1)", "E.R (S1)", "E.C (S1)", "TOTAL CON EXCENTOS (S1)",
    # S2
    "1 (S2)", "1 REV (S2)", "1E (S2)", "2 (S2)", "2 REV (S2)", "2E (S2)",
    "3 (S2)", "3 REV (S2)", "4 (S2)", "4 REV (S2)", "5 (S2)", "5 REV (S2)",
    "6 (S2)", "6 REV (S2)", "7 (S2)", "7 REV (S2)",
    "E.A (S2)", "E.G (S2)", "E.R (S2)", "E.C (S2)", "TOTAL CON EXCENTOS (S2)",
    # Totales y exentos
    "TOTAL SENTIDO 1 Y 2 CON EXCENTOS",
    "I", "II", "III", "IV", "V", "VI", "VII",
    "TOTAL EXENTOS LEY 787."
]
assert len(HEADERS_AFTER) == 51  # 51 valores + 3 columnas iniciales = 54

SCHEMA = ["Peaje", "Mes", "Extraido"] + HEADERS_AFTER

# ---------- Utilidades ----------
MESES_ES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "setiembre", "octubre",
    "noviembre", "diciembre"
]

def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip().lower()

def guess_mes_from_path(path: Path) -> Optional[str]:
    cadena = _norm(str(path))
    for mes in MESES_ES:
        if re.search(rf"\b{mes}\b", cadena):
            return mes.capitalize()
    return None

def clean_peaje_from_filename(filename: str) -> str:
    base = Path(filename).stem
    base = re.sub(r"(?i)\b(peaje|reporte|consol|consolidado|informe|datos|trafico|tráfico)\b", "", base)
    base = re.sub(r"[_\-\.]+", " ", base)
    base = re.sub(r"\s+", " ", base).strip()
    return base.title() if base else Path(filename).stem.title()

def pick_consol_mes_sheet(xls: pd.ExcelFile) -> Optional[str]:
    for sh in xls.sheet_names:
        key = _norm(sh).replace(" ", "")
        if key == "consolmes" or re.sub(r"[\s\._\-]+", "", key) == "consolmes":
            return sh
    return None

def find_total_row(df: pd.DataFrame) -> Optional[pd.DataFrame]:
    if df is None or df.empty:
        return None
    mask_any = pd.Series(False, index=df.index)
    for col in df.columns:
        try:
            col_str = df[col].astype(str).str.upper()
            mask_any = mask_any | col_str.str.contains(r"\bTOTAL\b", na=False, regex=True)
        except Exception:
            continue
    rows = df[mask_any]
    return rows.tail(1) if not rows.empty else None

def extract_label_and_numeric_tail(row_vals: List) -> Tuple[str, List]:
    """
    Toma los valores crudos de la fila TOTAL y devuelve:
    - label: el primer texto que contenga 'TOTAL' (o 'TOTAL' si no hay)
    - numeric_tail: los valores desde el primer elemento numérico en adelante,
      convertidos con to_numeric (NaN si no es convertible). Longitud variable.
    """
    label = "TOTAL"
    for v in row_vals:
        vs = str(v)
        if re.search(r"\btotal\b", vs, flags=re.I):
            label = vs.strip()
            break

    # buscar primer índice numérico
    start_idx = 0
    for i, v in enumerate(row_vals):
        nv = pd.to_numeric(pd.Series([v]), errors="coerce").iloc[0]
        if pd.notna(nv):
            start_idx = i
            break

    tail = [pd.to_numeric(x, errors="coerce") for x in row_vals[start_idx:]]
    return label, tail

# ---------- Proceso principal ----------
def procesar_root_con_esquema(root: Path) -> Tuple[pd.DataFrame, List[str]]:
    logs, registros = [], []
    excel_exts = {".xlsx", ".xls", ".xlsm"}
    files = [p for p in root.rglob("*") if p.suffix.lower() in excel_exts and not p.name.startswith("~$")]
    if not files:
        logs.append(f"[AVISO] No hay archivos Excel en: {root}")
        return pd.DataFrame(columns=SCHEMA), logs

    for f in files:
        try:
            mes = guess_mes_from_path(f) or "Desconocido"
            peaje = clean_peaje_from_filename(f.name)

            xls = pd.ExcelFile(f)
            sh = pick_consol_mes_sheet(xls)
            if not sh:
                logs.append(f"[OMITIDO] Sin hoja 'CONSOL MES' en: {f.name}")
                continue

            # Lecturas para estimar header
            df0 = pd.read_excel(f, sheet_name=sh, header=None)
            nonnull = df0.notnull().sum(axis=1)
            header_guess = None
            for idx in nonnull[nonnull == nonnull.max()].index.tolist():
                row = df0.iloc[idx].astype(str).str.lower().tolist()
                if any(re.search(r"(categoria|categoría|veh|clase|sentido|total)", v) for v in row):
                    header_guess = idx
                    break
            df = pd.read_excel(f, sheet_name=sh, header=(header_guess if header_guess is not None else 0))

            total_row = find_total_row(df) or find_total_row(df0)
            if total_row is None:
                logs.append(f"[OMITIDO] Sin fila 'TOTAL' en {f.name}")
                continue

            row_vals = total_row.iloc[0].tolist()
            label, num_tail = extract_label_and_numeric_tail(row_vals)

            # normalizar longitud: necesitamos EXACTAMENTE 51 valores
            if len(num_tail) >= 51:
                vals_51 = num_tail[:51]
            else:
                vals_51 = num_tail + [pd.NA] * (51 - len(num_tail))

            rec = {"Peaje": peaje, "Mes": mes, "Extraido": label}
            rec.update({c: v for c, v in zip(HEADERS_AFTER, vals_51)})

            registros.append(pd.DataFrame([rec], columns=SCHEMA))

        except Exception as e:
            logs.append(f"[ERROR] {f.name}: {e}")

    if not registros:
        logs.append("[AVISO] No se consolidó ninguna fila TOTAL.")
        return pd.DataFrame(columns=SCHEMA), logs

    return pd.concat(registros, ignore_index=True), logs

if __name__ == "__main__":
    df_out, logs = procesar_root_con_esquema(ROOT_DIR)

    # Guarda en la misma raíz (ajusta si prefieres otra carpeta)
    out_xlsx = ROOT_DIR / "Consolidado_TOTAL_54cols_v2.xlsx"
    out_csv  = ROOT_DIR / "Consolidado_TOTAL_54cols_v2.csv"

    if logs:
        print("\n".join(logs))

    if not df_out.empty:
        df_out.to_excel(out_xlsx, index=False)
        df_out.to_csv(out_csv, index=False, encoding="utf-8-sig")
        print(f"[OK] Guardado:\n - {out_xlsx}\n - {out_csv}")
    else:
        print("[FIN] No hubo datos para exportar.")


