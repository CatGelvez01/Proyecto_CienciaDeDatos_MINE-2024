# -*- coding: utf-8 -*-
"""
EDA v2 para 'Consolidado_TOTAL_54cols_v2.csv' (Peajes)
- Trata 'Extraido' como texto (no numérico)
- Sin heatmap; incluye pie de 12 meses (Ene–Dic)
- Métrica principal robusta:
    1) 'TOTAL SENTIDO 1 Y 2 CON EXCENTOS' si existe
    2) Suma de 'TOTAL CON EXCENTOS (S1)' + '(S2)' si ambas existen
    3) Mejor columna con 'TOTAL' por mayor suma
- Gráficas con etiquetas del eje X rotadas (para evitar superposición)
- Genera CSVs y PNGs en la carpeta 'Temporal'
"""

import os
import sys
import re
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ====== RUTAS (ajusta si cambian) ======
CSV_DIR = Path(r"C:\Users\Alejandro\OneDrive - Universidad de los Andes\10. Asistente_202520\Datos\Proyecto\Entrega1\UTPN\Trafico PMU\2025")
CSV_NAME = "Consolidado_TOTAL_54cols_v2.csv"
OUT_DIR  = Path(r"C:\Users\Alejandro\OneDrive - Universidad de los Andes\10. Asistente_202520\Datos\Proyecto\Entrega1\Temporal")

CSV_PATH = CSV_DIR / CSV_NAME
if not CSV_PATH.exists():
    matches = sorted(CSV_DIR.glob("Consolidado_TOTAL_54cols*.csv"))
    if not matches:
        print(f"[ERROR] No encuentro el CSV en: {CSV_DIR}\\{CSV_NAME}")
        sys.exit(1)
    CSV_PATH = matches[0]

OUT_DIR.mkdir(parents=True, exist_ok=True)

# ====== Utilidades ======
MESES_CANON = ["Enero","Febrero","Marzo","Abril","Mayo","Junio",
               "Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"]

def uniqueify_columns(cols: List[str]) -> Tuple[List[str], Dict[str, List[int]]]:
    """Asegura unicidad de nombres de columna agregando #2, #3 ... si hay duplicados."""
    counts: Dict[str, int] = {}
    pos: Dict[str, List[int]] = {}
    res = []
    for i, c in enumerate(cols):
        base = str(c)
        if base not in counts:
            counts[base] = 1
            res.append(base)
            pos.setdefault(base, []).append(i)
        else:
            counts[base] += 1
            new = f"{base}#{counts[base]}"
            res.append(new)
            pos.setdefault(base, []).append(i)
    return res, pos

def norm_base(name: str) -> str:
    """Normaliza nombres para comparación: mayúsculas, sin puntuación/espacios, unifica EXENT/EXCENT."""
    base = str(name).split("#")[0]
    base = base.replace("É","E").replace("Á","A").replace("Í","I").replace("Ó","O").replace("Ú","U").replace("Ñ","N")
    base = re.sub(r"[^A-Za-z0-9]+", "", base).upper()
    base = base.replace("EXENTOS", "EXCENTOS")  # unificación ortográfica
    return base

def coerce_numeric(df: pd.DataFrame, exclude: List[str]) -> pd.DataFrame:
    """Convierte a numérico todas las columnas excepto las de 'exclude'."""
    for c in df.columns:
        if c in exclude:
            continue
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df

def find_first_col(df: pd.DataFrame, targets: List[str]) -> str:
    """Devuelve la primera columna cuyo nombre normalizado esté en 'targets'."""
    for c in df.columns:
        if norm_base(c) in targets:
            return c
    return ""

def pick_main_metric(df: pd.DataFrame) -> Tuple[str, pd.DataFrame]:
    """
    Elige la métrica principal:
      1) 'TOTAL SENTIDO 1 Y 2 CON EXCENTOS'
      2) suma de 'TOTAL CON EXCENTOS (S1)' + '(S2)'
      3) mejor candidata con 'TOTAL' (mayor suma)
    Devuelve (nombre_columna|'<S1+S2>', tabla_debug)
    """
    pref_bases = [
        "TOTALSENTIDO1Y2CONEXCENTOS",
        "TOTALSENTIDO1Y2CONEXCENTOS."
    ]
    combined_col = find_first_col(df, pref_bases)

    s1_col = find_first_col(df, ["TOTALCONEXCENTOSS1","TOTALCONEXCENTOS(S1)","TOTALCONEXCENTOSS1."])
    s2_col = find_first_col(df, ["TOTALCONEXCENTOSS2","TOTALCONEXCENTOS(S2)","TOTALCONEXCENTOSS2."])

    rows = []
    if combined_col:
        series_num = pd.to_numeric(df[combined_col], errors="coerce")
        rows.append({"candidate": combined_col, "strategy": "combined_col",
                     "sum": float(series_num.sum(skipna=True)), "non_nulls": int(series_num.notna().sum())})

    if s1_col:
        s1_num = pd.to_numeric(df[s1_col], errors="coerce")
        rows.append({"candidate": s1_col, "strategy": "S1",
                     "sum": float(s1_num.sum(skipna=True)), "non_nulls": int(s1_num.notna().sum())})
    if s2_col:
        s2_num = pd.to_numeric(df[s2_col], errors="coerce")
        rows.append({"candidate": s2_col, "strategy": "S2",
                     "sum": float(s2_num.sum(skipna=True)), "non_nulls": int(s2_num.notna().sum())})

    # Otras candidatas que contengan TOTAL en el nombre
    for c in df.columns:
        if "TOTAL" in norm_base(c):
            s = pd.to_numeric(df[c], errors="coerce")
            rows.append({"candidate": c, "strategy": "any_total",
                         "sum": float(s.sum(skipna=True)), "non_nulls": int(s.notna().sum())})

    dbg = pd.DataFrame(rows).drop_duplicates(subset=["candidate"])
    dbg = dbg.sort_values(by=["strategy","sum","non_nulls"], ascending=[True, False, False])

    if combined_col:
        metric = combined_col
    elif s1_col and s2_col:
        metric = "<S1+S2>"
    else:
        any_tot = dbg[dbg["strategy"] == "any_total"]
        metric = any_tot.iloc[0]["candidate"] if not any_tot.empty else df.select_dtypes(include=[np.number]).columns[0]

    return metric, dbg

# ====== Gráficas (con rotación en eje X) ======
def safe_barh(names: List[str], values: List[float], title: str, outpng: Path,
              figsize=(10, 6), fontsize=9):
    data = [(str(n) if pd.notna(n) else "Desconocido",
             0.0 if (v is None or (isinstance(v, float) and np.isnan(v))) else float(v))
            for n, v in zip(names, values)]
    if not data:
        return
    names2, vals2 = zip(*data)
    plt.figure(figsize=figsize)
    y = np.arange(len(names2))
    plt.barh(y, vals2)
    plt.yticks(y, names2, fontsize=fontsize)
    plt.xlabel("Valor")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(outpng)
    plt.close()

def safe_bar(xnames: List[str], values: List[float], title: str, outpng: Path,
             rotation: int = 60, fontsize: int = 9, figsize=(11, 4)):
    vals = [0.0 if (v is None or (isinstance(v, float) and np.isnan(v))) else float(v) for v in values]
    plt.figure(figsize=figsize)
    x = np.arange(len(xnames))
    plt.bar(x, vals)
    plt.xticks(x, xnames, rotation=rotation, ha="right", fontsize=fontsize)
    plt.ylabel("Valor")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(outpng)
    plt.close()

def safe_hist(values: np.ndarray, title: str, outpng: Path, bins: int = 20,
              figsize=(8, 4)):
    arr = np.array(values, dtype=float)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        return
    plt.figure(figsize=figsize)
    plt.hist(arr, bins=bins)
    plt.title(title)
    plt.xlabel("Valor")
    plt.ylabel("Frecuencia")
    plt.tight_layout()
    plt.savefig(outpng)
    plt.close()

def safe_pie(labels: List[str], sizes: List[float], title: str, outpng: Path,
             figsize=(6, 6)):
    sizes2 = [0.0 if (s is None or (isinstance(s, float) and np.isnan(s))) else float(s) for s in sizes]
    pairs = [(lab, s) for lab, s in zip(labels, sizes2) if s > 0]
    if not pairs or sum(s for _, s in pairs) <= 0:
        return
    labs, vals = zip(*pairs)
    plt.figure(figsize=figsize)
    plt.pie(vals, labels=labs, autopct='%1.1f%%', startangle=90)
    plt.title(title)
    plt.tight_layout()
    plt.savefig(outpng)
    plt.close()

# ====== EDA ======
# 1) Cargar
df = pd.read_csv(CSV_PATH, encoding="utf-8-sig")
orig_cols = df.columns.tolist()

# 2) Unificar duplicados
new_cols, name_pos = uniqueify_columns(orig_cols)
df.columns = new_cols

# 3) Identificar columnas de texto (Peaje, Mes, Extraido) y limpiarlas
text_cols = []
for base in ["PEAJE","MES","EXTRAIDO"]:
    c = find_first_col(df, [base])
    if c:
        text_cols.append(c)
for c in text_cols:
    df[c] = df[c].astype("string").str.strip()

# 4) Convertir otras columnas a numéricas
df = coerce_numeric(df, exclude=text_cols)

# 5) Elegir métrica principal
metric, dbg = pick_main_metric(df)
dbg.to_csv(OUT_DIR / "DEBUG_metric_candidates_v2.csv", index=False, encoding="utf-8-sig")

# Construir serie de métrica principal por fila
if metric == "<S1+S2>":
    s1_name = find_first_col(df, ["TOTALCONEXCENTOSS1","TOTALCONEXCENTOS(S1)","TOTALCONEXCENTOSS1."])
    s2_name = find_first_col(df, ["TOTALCONEXCENTOSS2","TOTALCONEXCENTOS(S2)","TOTALCONEXCENTOSS2."])
    s1 = pd.to_numeric(df[s1_name], errors="coerce") if s1_name else pd.Series([np.nan]*len(df))
    s2 = pd.to_numeric(df[s2_name], errors="coerce") if s2_name else pd.Series([np.nan]*len(df))
    total_series = s1.fillna(0) + s2.fillna(0)
    metric_label = "TOTAL S1+S2 (con exentos)"
else:
    total_series = pd.to_numeric(df[metric], errors="coerce")
    metric_label = metric

# 6) Resúmenes
n_rows, n_cols = df.shape
dtype_counts = df.dtypes.value_counts().to_dict()

num_df = df.select_dtypes(include=[np.number])
num_df.describe(percentiles=[0.25,0.5,0.75]).T.to_csv(OUT_DIR / "desc_num_v2.csv", encoding="utf-8-sig")

col_summary = []
for c in df.columns:
    col_summary.append({
        "columna": c, "dtype": str(df.dtypes[c]),
        "nulos": int(df[c].isna().sum()),
        "unicos": int(df[c].nunique(dropna=True)),
    })
pd.DataFrame(col_summary).sort_values(["dtype","columna"]).to_csv(
    OUT_DIR / "col_summary_v2.csv", index=False, encoding="utf-8-sig"
)

# 7) Gráficas
# 7.1 Top 10 Peajes (barras horizontales)
peaje_col = find_first_col(df, ["PEAJE"])
if peaje_col:
    top_peajes = (total_series.groupby(df[peaje_col], dropna=False)
                  .sum(min_count=1).sort_values(ascending=False).head(10))
    safe_barh(top_peajes.index.tolist(), top_peajes.values.tolist(),
              f"Top 10 Peajes por {metric_label}",
              OUT_DIR / "top10_peajes_v2.png", figsize=(10, 6), fontsize=9)

# 7.2 Totales por mes (barras) + Pie (etiquetas rotadas)
mes_col = find_first_col(df, ["MES"])
if mes_col:
    meses_norm = (df[mes_col].astype("string").str.strip()
                  .str.lower().str.replace("setiembre","septiembre", regex=False)
                  .str.capitalize())
    tot_mes_raw = total_series.groupby(meses_norm, dropna=False).sum(min_count=1)
    serie = pd.Series([float(tot_mes_raw.get(m, 0.0)) for m in MESES_CANON], index=MESES_CANON)

    safe_bar(serie.index.tolist(), serie.values.tolist(),
             f"Totales por Mes ({metric_label})",
             OUT_DIR / "totales_por_mes_v2.png",
             rotation=60, fontsize=9, figsize=(11, 4))

    safe_pie(serie.index.tolist(), serie.values.tolist(),
             f"Distribución porcentual por mes ({metric_label})",
             OUT_DIR / "pie_meses_v2.png", figsize=(6, 6))

# 7.3 Histograma de la métrica principal
safe_hist(total_series.dropna().values.astype(float),
          f"Histograma de {metric_label}",
          OUT_DIR / "hist_total_v2.png", bins=20, figsize=(8, 4))

# 7.4 (Extra) S1 vs S2 por mes (barras apiladas) si existen ambas columnas
s1_name = find_first_col(df, ["TOTALCONEXCENTOSS1","TOTALCONEXCENTOS(S1)","TOTALCONEXCENTOSS1."])
s2_name = find_first_col(df, ["TOTALCONEXCENTOSS2","TOTALCONEXCENTOS(S2)","TOTALCONEXCENTOSS2."])
if mes_col and s1_name and s2_name:
    s1 = pd.to_numeric(df[s1_name], errors="coerce")
    s2 = pd.to_numeric(df[s2_name], errors="coerce")
    meses_norm = (df[mes_col].astype("string").str.strip()
                  .str.lower().str.replace("setiembre","septiembre", regex=False)
                  .str.capitalize())
    s1_mes = s1.groupby(meses_norm, dropna=False).sum(min_count=1)
    s2_mes = s2.groupby(meses_norm, dropna=False).sum(min_count=1)

    s1v = [float(s1_mes.get(m, 0.0)) for m in MESES_CANON]
    s2v = [float(s2_mes.get(m, 0.0)) for m in MESES_CANON]

    x = np.arange(len(MESES_CANON))
    plt.figure(figsize=(11, 4))
    plt.bar(x, s1v, label="S1")
    plt.bar(x, s2v, bottom=s1v, label="S2")
    plt.xticks(x, MESES_CANON, rotation=60, ha="right", fontsize=9)  # etiquetas rotadas
    plt.ylabel("Valor")
    plt.title("Totales por mes: S1 vs S2 (con exentos)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(OUT_DIR / "s1_vs_s2_por_mes_v2.png")
    plt.close()

# 8) Resumen TXT
with open(OUT_DIR / "EDA_Resumen_v2.txt", "w", encoding="utf-8") as f:
    f.write("== RESUMEN GENERAL ==\n")
    f.write(f"Filas: {n_rows}\nColumnas: {n_cols}\n\n")
    f.write("== TIPOS DE DATOS (conteo) ==\n")
    for k, v in dtype_counts.items():
        f.write(f"  {k}: {v}\n")
    f.write("\n== MÉTRICA PRINCIPAL ==\n")
    f.write(f"{metric_label}\n")
    f.write("\n== NOTAS ==\n")
    f.write("- 'Extraido' se trata como texto.\n")
    f.write("- La métrica principal prefiere 'TOTAL SENTIDO 1 Y 2 CON EXCENTOS'; si no existe usa S1+S2.\n")
    f.write("- Gráficas robustas a NaN (se reemplazan por 0 en barras/pie si aplica).\n")
    f.write("- Meses en orden Ene–Dic; 'Setiembre' → 'Septiembre'. Etiquetas del eje X rotadas.\n")
    f.write("- Revisa 'DEBUG_metric_candidates_v2.csv' para ver cómo se eligió la métrica principal.\n")

print(f"[OK] EDA v2 listo.\n- CSV: {CSV_PATH}\n- Salidas: {OUT_DIR}")
