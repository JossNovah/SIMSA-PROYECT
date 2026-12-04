"""Genera el dataset sucio a partir del CSV original de la CNE.

Cada defecto inyectado tiene código (D1 a D11) y semilla fija, para que el
resultado sea reproducible por cualquier integrante del equipo.
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
ORIGEN = RAIZ / "datos" / "crudos" / "lp_dis_vol_cil_feb26.csv"
DESTINO = RAIZ / "datos" / "sucios" / "dataset_sucio_gaslp.csv"
DESTINO.parent.mkdir(parents=True, exist_ok=True)

SEMILLA = 20260228
rng = np.random.default_rng(SEMILLA)

# D2 / D3 / D8: variantes de nombre observadas en captura de campo
VARIANTES = {
    "Torreón": ["torreon", "Torreon", "TORREÓN", " torreón "],
    "Gómez Palacio": ["Gomez Palacio", "GOMEZ PALACIO", "gomez palacio "],
    "Francisco I. Madero": ["Fco I Madero", "Fco. I. Madero", "francisco i madero"],
    "San Pedro": ["SAN PEDRO", "san pedro", "San Pedro "],
    "Lerdo": ["lerdo", "LERDO", " lerdo "],
    "Matamoros": ["matamoros", "MATAMOROS"],
    "Nazas": ["nazas", "NAZAS"],
}

# D9: la misma fuente escrita de cinco formas
FUENTES_SUCIAS = ["CNE", "cne", "Cne", "CNE ", "CNE - datos abiertos"]

# D11: municipios que la fuente nacional no trae y que sí son del estudio
FALTANTES = [
    ("Durango", "Lerdo"),
    ("Coahuila", "Matamoros"),
    ("Durango", "Nazas"),
    ("Nuevo León", "Monterrey"),
    ("Nuevo León", "Guadalupe"),
]

if not ORIGEN.exists():
    raise SystemExit(
        f"No se encontró {ORIGEN}.\n"
        "Copia lp_dis_vol_cil_feb26.csv dentro de datos/crudos/ antes de correr."
    )


def ensuciar_texto(valor: str) -> str:
    """D1 / D2: mete espacios al borde o pasa a mayúsculas al azar."""
    if not isinstance(valor, str) or rng.random() > 0.08:
        return valor
    return f" {valor} " if rng.random() < 0.5 else valor.upper()


def con_miles(valor):
    """D4: convierte 965683.0 en '965,683.00' y la columna se vuelve texto."""
    try:
        return f"{float(valor):,.2f}"
    except (TypeError, ValueError):
        return valor


df = pd.read_csv(ORIGEN, encoding="utf-8-sig")
df.columns = [c.strip().lower() for c in df.columns]
df["volumen_vendido_kg"] = df["volumen_vendido_kg"].astype(object)

# D7: dos formatos de fecha conviviendo en la misma columna
fechas_iso = "2026-02-28"
fechas_mx = "28/02/2026"
df.insert(0, "id_reporte", np.arange(1, len(df) + 1))
df.insert(1, "fecha_captura",
          np.where(rng.random(len(df)) < 0.5, fechas_mx, fechas_iso))

# D2 / D3 / D8: sustitución de un tercio de las filas de la Comarca
for canonico, opciones in VARIANTES.items():
    mascara = df["municipio"] == canonico
    if not mascara.any():
        continue
    idx = df[mascara].index
    elegidos = rng.choice(idx, size=max(1, len(idx) // 3), replace=False)
    for i in elegidos:
        df.loc[i, "municipio"] = rng.choice(opciones)

# D1: espacios en la entidad
df["estado"] = df["estado"].apply(ensuciar_texto)

# D5: centinela de texto en lugar de nulo
idx_centinela = df.sample(frac=0.012, random_state=SEMILLA).index
df.loc[idx_centinela, "volumen_vendido_kg"] = "N/D"

# D4: separador de miles
idx_miles = df.sample(frac=0.05, random_state=SEMILLA + 1).index
df.loc[idx_miles, "volumen_vendido_kg"] = (
    df.loc[idx_miles, "volumen_vendido_kg"].apply(con_miles)
)

# D9: columna categórica inconsistente
df["fuente"] = rng.choice(FUENTES_SUCIAS, size=len(df))
df["observaciones"] = rng.choice(["", "reportado", "sin reporte"], size=len(df))

# D11: altas sin dato de los municipios ausentes en la fuente
nuevos = pd.DataFrame({
    "id_reporte": np.arange(len(df) + 1, len(df) + 1 + len(FALTANTES)),
    "fecha_captura": [fechas_mx] * len(FALTANTES),
    "anio": 2026,
    "mes": 2,
    "estado": [e for e, _ in FALTANTES],
    "municipio": [m for _, m in FALTANTES],
    "volumen_vendido_kg": ["sin dato", "", -1, "N/D", ""],
    "fuente": "CNE",
    "observaciones": "sin registro en la fuente nacional",
})
df = pd.concat([df, nuevos], ignore_index=True)

# D6: duplicados exactos, a propósito sobre filas de la Comarca
dups = df[df["municipio"].str.strip().str.lower().isin(
    ["torreón", "torreon", "gómez palacio", "gomez palacio", "san pedro"]
)].sample(n=12, replace=True, random_state=SEMILLA + 2)
df = pd.concat([df, dups], ignore_index=True)

# D10: se baraja y se reasigna id, sin bandera geográfica todavía
df = df.sample(frac=1, random_state=SEMILLA + 3).reset_index(drop=True)
df["id_reporte"] = np.arange(1, len(df) + 1)

df.to_csv(DESTINO, index=False, encoding="utf-8")

print(f"Dataset sucio generado: {len(df)} filas")
print(f"Ruta: {DESTINO}")
print("Defectos inyectados: D1 a D11 (ver docstring)")
print(df.dtypes.to_string())
