"""Audita el dataset sucio. No corrige nada: solo mide y deja constancia.

Es la evidencia del diagnóstico previo a la limpieza.
"""
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SUCIO = RAIZ / "datos" / "sucios" / "dataset_sucio_gaslp.csv"
REPORTE = RAIZ / "bitacoras" / "auditoria_sucio.txt"
REPORTE.parent.mkdir(parents=True, exist_ok=True)

if not SUCIO.exists():
    raise SystemExit(
        f"No se encontró {SUCIO}.\nCorre primero el script 01."
    )

df = pd.read_csv(SUCIO, dtype=str, keep_default_na=False)

lineas = [
    f"Filas totales: {len(df)}",
    f"Columnas: {list(df.columns)}",
    "",
    "--- Nulos y centinelas por columna ---",
]

for col in df.columns:
    vacios = (df[col].str.strip() == "").sum()
    centinelas = df[col].str.strip().str.lower().isin(
        ["n/d", "sin dato", "-1", "na", "null"]).sum()
    lineas.append(f"{col}: vacios={vacios}  centinelas={centinelas}")

llave = (
    df["anio"].str.strip() + "|" + df["mes"].str.strip() + "|"
    + df["estado"].str.strip().str.lower() + "|"
    + df["municipio"].str.strip().str.lower()
)

lineas += [
    "",
    "--- Integridad de llave ---",
    f"Duplicados por llave (anio, mes, estado, municipio): {llave.duplicated().sum()}",
    "",
    "--- Formatos de fecha ---",
    df["fecha_captura"].str.contains("/").map(
        {True: "dd/mm/aaaa", False: "aaaa-mm-dd"}).value_counts().to_string(),
    "",
    "--- Espacios sobrantes ---",
    f"Municipios con espacio al borde: {(df['municipio'] != df['municipio'].str.strip()).sum()}",
    f"Estados con espacio al borde: {(df['estado'] != df['estado'].str.strip()).sum()}",
    "",
    "--- Categórica fuente ---",
    f"Valores distintos: {sorted(df['fuente'].unique())}",
]

texto = "\n".join(lineas)
REPORTE.write_text(texto, encoding="utf-8")
print(texto)
print(f"\nReporte guardado en {REPORTE}")
