"""Valida el dataset limpio. Si algo falla, truena aquí y no en Power BI."""
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
LIMPIO = RAIZ / "datos" / "limpios" / "dataset_limpio_gaslp.csv"

if not LIMPIO.exists():
    raise SystemExit(
        f"No se encontró {LIMPIO}.\nCorre primero el script 03."
    )

df = pd.read_csv(LIMPIO, encoding="utf-8-sig", parse_dates=["fecha_captura"])

pruebas = {
    "sin nulos en volumen": df["volumen_vendido_kg"].isna().sum() == 0,
    "sin valores negativos": (df["volumen_vendido_kg"] < 0).sum() == 0,
    "sin duplicados de llave": df.duplicated(
        subset=["anio", "mes", "estado", "municipio"]).sum() == 0,
    "estado sin espacios al borde": (
        df["estado"] != df["estado"].str.strip()).sum() == 0,
    "comarca con 7 municipios": df.loc[
        df["es_comarca"] == 1, "municipio"].nunique() == 7,
    "llave de municipio única": df["llave_municipio"].is_unique,
    "fecha_captura es datetime": pd.api.types.is_datetime64_any_dtype(
        df["fecha_captura"]),
    "al menos 32 entidades": df["estado"].nunique() >= 32,
}

for nombre, resultado in pruebas.items():
    print(("OK    " if resultado else "FALLA ") + nombre)

assert all(pruebas.values()), "Hay pruebas fallidas, revisa bitacoras/limpieza.log"

print("\nSubconjunto de la Comarca:")
print(df.loc[df["es_comarca"] == 1,
             ["municipio", "volumen_vendido_kg", "volumen_imputado"]]
      .to_string(index=False))

print("\nTodas las pruebas pasaron.")
