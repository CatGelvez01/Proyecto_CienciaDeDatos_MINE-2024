# Entrega 1: Analisis exploratorio y EDA de Peajes

Este repositorio/documentación describe el flujo para **consolidar** los datos de **peajes** desde múltiples archivos Excel y realizar un **Análisis Exploratorio de Datos (EDA)** con versiones que separan **Sentido 1 (S1)** y **Sentido 2 (S2)**, y una columna de texto **`Extraido`**.

> Lenguaje: Python 3.10+ · Sistema de archivos de ejemplo en Windows (OneDrive).  
> Librerías: `pandas`, `openpyxl`, `xlrd`, `matplotlib`, `numpy`, (opcional) `jupyter`.

---

## 1) Preambulo 
El paso a paso que se espera el usuario ejecute es el siguiente:
- Se debe clonar el repositorio.
- Se debe descargar la base de datos (enlace en el archivo LinkDB)
- Se debe ejecutar el archivo consolidar_total54cols.py
- Se ejecutra posteriormente el archivo EDA_consolidado_peajesV2-ipynb

---

## 2) Estructura de carpetas (ejemplo)

- **Entrada** (Excels por mes/año):
  ```
  C:\Users\Alejandro\OneDrive - Universidad de los Andes\10. Asistente_202520\Datos\Proyecto\Entrega1\UTPN\Trafico PMU\2025\
  ```
- **Salida** (consolidados/figuras/tablas):
  ```
  C:\Users\Alejandro\OneDrive - Universidad de los Andes\10. Asistente_202520\Datos\Proyecto\Entrega1\Temporal2025\
  ```

Ajusta las rutas en los scripts según tu entorno.

---

## 3) Consolidación (v2): `consolidar_total_54cols.py`

### ¿Qué hace?
- Recorre **recursivamente** la carpeta de entrada y procesa cada Excel.
- Busca la hoja **`CONSOL MES`**.
- Ubica la **fila TOTAL** (acepta variantes como “TOTAL CON EXCENTOS”).
- Extrae:
  - **`Extraido`**: el **texto** de la celda de etiqueta (p. ej., “TOTAL …”).
  - La **cola numérica** desde el **primer valor convertible a número** hacia la derecha.
- Mapea **exactamente 51** valores numéricos (trunca/rellena con `NaN`) a estos encabezados:

**Esquema de salida (54 columnas):**

1. `Peaje` · 2. `Mes` · 3. `Extraido`  
**S1**: `1 (S1)`, `1 REV (S1)`, `1E (S1)`, `2 (S1)`, `2 REV (S1)`, `2E (S1)`, `3 (S1)`, `3 REV (S1)`,  
`4 (S1)`, `4 REV (S1)`, `5 (S1)`, `5 REV (S1)`, `6 (S1)`, `6 REV (S1)`, `7 (S1)`, `7 REV (S1)`,  
`E.A (S1)`, `E.G (S1)`, `E.R (S1)`, `E.C (S1)`, `TOTAL CON EXCENTOS (S1)`  
**S2**: `1 (S2)`, `1 REV (S2)`, `1E (S2)`, `2 (S2)`, `2 REV (S2)`, `2E (S2)`, `3 (S2)`, `3 REV (S2)`,  
`4 (S2)`, `4 REV (S2)`, `5 (S2)`, `5 REV (S2)`, `6 (S2)`, `6 REV (S2)`, `7 (S2)`, `7 REV (S2)`,  
`E.A (S2)`, `E.G (S2)`, `E.R (S2)`, `E.C (S2)`, `TOTAL CON EXCENTOS (S2)`  
**Totales/Exentos**: `TOTAL SENTIDO 1 Y 2 CON EXCENTOS`, `I`, `II`, `III`, `IV`, `V`, `VI`, `VII`, `TOTAL EXENTOS LEY 787.`

> **Salida**: `Consolidado_TOTAL_54cols_v2.xlsx` y `Consolidado_TOTAL_54cols_v2.csv` (en la carpeta de entrada por defecto).

### Ejecución (PowerShell/cmd)

```bash
python consolidar_total_54cols.py
```

> Si necesitas que el consolidado se guarde en otra carpeta, cambia las rutas de salida en el `__main__`.

---

## 4) EDA (v2) — Script: `eda_consolidado_peajes_v2.py`

### Funciones principales
- Trata `Peaje`, `Mes` y `Extraido` como **texto**.
- Convierte el resto a **numérico** (usando `errors="coerce"`).
- Selección **robusta** de **métrica principal** (para gráficos/agrupaciones):
  1. `TOTAL SENTIDO 1 Y 2 CON EXCENTOS` (si existe).
  2. Suma de `TOTAL CON EXCENTOS (S1)` + `TOTAL CON EXCENTOS (S2)`.
  3. En su defecto, la **mejor** columna que contenga `TOTAL` por **mayor suma**.
- **Gráficas**:
  - Top 10 peajes (barras **horizontales**).
  - Totales por mes (barras **verticales** con etiquetas **rotadas** a 60°).
  - Pie por distribución de meses (Ene–Dic).
  - Histograma de la métrica principal.
  - (Extra) Barras apiladas **S1 vs S2** por mes (si existen ambas columnas).
  - Boxplot con datos relevantes.
- **Salidas** (en `Temporal`):
  - Tablas: `col_summary_v2.csv`, `desc_num_v2.csv`, `DEBUG_metric_candidates_v2.csv`.
  - Imágenes: `top10_peajes_v2.png`, `totales_por_mes_v2.png`, `pie_meses_v2.png`, `hist_total_v2.png`, `s1_vs_s2_por_mes_v2.png`.
  - Resumen: `EDA_Resumen_v2.txt`.

---

## 5) EDA interactivo — Notebook: `EDA_consolidado_peajes_v2.ipynb`

- Notebook con celdas para **ejecutar por partes**: configuración, utilidades, carga, limpieza, selección de métrica, resúmenes y gráficos.  
- Permite **ajustar parámetros** (p. ej., ángulo de rotación de etiquetas, rutas de salida) y **ver gráficos inline**.

Abrir con:

```bash
jupyter notebook EDA_consolidado_peajes_v2.ipynb
```

---

## 6) Personalización aplicada

- **Rotación de etiquetas (meses)**: en las funciones de barra se usa `rotation=60` por defecto; cambia a `45/70` según legibilidad.
- **Métrica principal fija**: si deseas **forzar** una métrica (p. ej., `TOTAL EXENTOS LEY 787.`), puedes saltarte la lógica y elegir esa columna directamente.
- **Ortografía `exentos/excentos`**: la normalización interna equipara ambas para no fallar en la detección.
- **Meses**: se normaliza `Setiembre` → `Septiembre` y se ordena siempre `Enero`→`Diciembre`.

---

## 7) Solución de problemas (FAQ)

**Q1. “ValueError: cannot convert float NaN to integer”**  
A: Se origina al graficar listas con `NaN`. En los scripts los `NaN` se convierten a **0** para las barras y se **filtran** en el pie. Si persiste, revisa que la métrica elegida no quede **vacía** en todas las filas.

**Q2. “AttributeError: 'Series' object has no attribute 'strip'”**  
A: En pandas, usa **`.str.strip()`** (no `.strip()` directo). Ya está corregido en el EDA v2.

**Q3. “Las gráficas salen vacías”**  
A: Ocurre cuando la **métrica** seleccionada no tiene valores numéricos (todo `NaN`). Revisa `DEBUG_metric_candidates_v2.csv`. Si todas las sumas son 0, puede que el consolidado tenga la primera celda de “TOTAL” como texto y los números **corridos**; la v2 lo corrige extrayendo desde el **primer numérico**.

**Q4. ¿Cómo cambio rutas de entrada/salida?**  
A: Edita las variables `CSV_DIR`, `CSV_NAME` y `OUT_DIR` en el script/notebook.

---

## 8) Quickstart

1. **Consolidar**:
   ```bash
   python consolidar_total_54cols.py
   ```
2. **EDA (notebook)**:
   ```bash
   jupyter notebook EDA_consolidado_peajes_v2.ipynb
   ```

---

## 9) Archivos de referencia (en esta sesión)

- Notebook: **EDA_consolidado_peajes_v2.ipynb**.
- Este README.

---

## 10) Créditos

Proyecto para la clase de **Ciencia de Datos** — Universidad de los Andes.  
Automatización de consolidación y EDA de **peajes** (UTPN) con Python.
