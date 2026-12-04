"""Limpieza del dataset sucio hacia el dataset limpio.

Cada decisión queda en bitacoras/limpieza.log con la cuenta de filas afectadas.
"""
from pathlib import Path
import logging
import re
import unicodedata

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SUCIO = RAIZ / "datos" / "sucios" / "dataset_sucio_gaslp.csv"
LIMPIO = RAIZ / "datos" / "limpios" / "dataset_limpio_gaslp.csv"
LOG = RAIZ / "bitacoras" / "limpieza.log"

LIMPIO.parent.mkdir(parents=True, exist_ok=True)
LOG.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=LOG,
    level=logging.INFO,
    filemode="w",
    format="%(asctime)s | %(levelname)s | %(message)s",
)

# Catálogo de la Comarca: la llave es (estado, municipio) para no confundir
# Juárez de Coahuila con Juárez de Chihuahua.
COMARCA = {
    ("Coahuila", "Torreón"): 1,
    ("Durango", "Gómez Palacio"): 1,
    ("Durango", "Lerdo"): 1,
    ("Coahuila", "Matamoros"): 1,
    ("Coahuila", "San Pedro"): 1,
    ("Coahuila", "Francisco I. Madero"): 1,
    ("Durango", "Nazas"): 1,
}

ALIAS = {
    "torreon": "Torreón",
    "gomez palacio": "Gómez Palacio",
    "fco i madero": "Francisco I. Madero",
    "fco. i. madero": "Francisco I. Madero",
    "francisco i madero": "Francisco I. Madero",
    "san pedro": "San Pedro",
    "lerdo": "Lerdo",
    "matamoros": "Matamoros",
    "nazas": "Nazas",
    "cuencame": "Cuencamé",
    "pedriceña": "Cuencamé",
}

CENTINELAS = {"", "n/d", "sin dato", "na", "null", "nan", "-1", "s/d"}

# Catálogo de entidades: nombre canónico y clave única (evita que
# Chiapas y Chihuahua compartan "CHI" y que "COAHUILA" cuente como otro estado).
ESTADOS = {
    "aguascalientes": ("Aguascalientes", "AGS"),
    "baja california": ("Baja California", "BC"),
    "baja california sur": ("Baja California Sur", "BCS"),
    "campeche": ("Campeche", "CAMP"),
    "chiapas": ("Chiapas", "CHIS"),
    "chihuahua": ("Chihuahua", "CHIH"),
    "ciudad de mexico": ("Ciudad de México", "CDMX"),
    "coahuila": ("Coahuila", "COAH"),
    "colima": ("Colima", "COL"),
    "durango": ("Durango", "DGO"),
    "guanajuato": ("Guanajuato", "GTO"),
    "guerrero": ("Guerrero", "GRO"),
    "hidalgo": ("Hidalgo", "HGO"),
    "jalisco": ("Jalisco", "JAL"),
    "mexico": ("México", "MEX"),
    "michoacan": ("Michoacán", "MICH"),
    "morelos": ("Morelos", "MOR"),
    "nayarit": ("Nayarit", "NAY"),
    "nuevo leon": ("Nuevo León", "NL"),
    "oaxaca": ("Oaxaca", "OAX"),
    "puebla": ("Puebla", "PUE"),
    "queretaro": ("Querétaro", "QRO"),
    "quintana roo": ("Quintana Roo", "QROO"),
    "san luis potosi": ("San Luis Potosí", "SLP"),
    "sinaloa": ("Sinaloa", "SIN"),
    "sonora": ("Sonora", "SON"),
    "tabasco": ("Tabasco", "TAB"),
    "tamaulipas": ("Tamaulipas", "TAMPS"),
    "tlaxcala": ("Tlaxcala", "TLAX"),
    "veracruz": ("Veracruz", "VER"),
    "yucatan": ("Yucatán", "YUC"),
    "zacatecas": ("Zacatecas", "ZAC"),
}
CLAVES = {nombre: clave for nombre, clave in ESTADOS.values()}


def sin_acentos(texto: str) -> str:
    """Quita diacríticos solo para comparar, no para mostrar."""
    return "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )


def texto_limpio(valor) -> str:
    """D1: colapsa espacios y recorta bordes."""
    if pd.isna(valor):
        return ""
    return re.sub(r"\s+", " ", str(valor).replace("\u00a0", " ")).strip()


def llave(valor) -> str:
    return sin_acentos(texto_limpio(valor)).lower()


def a_numero(valor):
    """D4 / D5: quita separador de miles y resuelve centinelas como NaN."""
    texto = str(valor).strip().lower()
    if texto in CENTINELAS:
        return np.nan
    texto = texto.replace(",", "").replace(" ", "")
    try:
        return float(texto)
    except ValueError:
        return np.nan


if not SUCIO.exists():
    raise SystemExit(
        f"No se encontró {SUCIO}.\nCorre primero el script 01."
    )

df = pd.read_csv(SUCIO, dtype=str, keep_default_na=False)
logging.info("Carga: %s filas, %s columnas", len(df), len(df.columns))

# D1 / D2 / D3 / D8
df["estado"] = df["estado"].map(texto_limpio)
df["estado"] = df["estado"].map(lambda e: ESTADOS.get(llave(e), (e, None))[0])
df["municipio_original"] = df["municipio"].map(texto_limpio)
df["municipio"] = df["municipio_original"].map(llave).map(ALIAS)
df["municipio"] = df["municipio"].fillna(df["municipio_original"])
logging.info("Texto normalizado y alias geográficos resueltos")

# D4 / D5
df["volumen_vendido_kg"] = df["volumen_vendido_kg"].map(a_numero)
nulos_conv = df["volumen_vendido_kg"].isna().sum()
logging.info("Nulos tras conversión numérica: %s", nulos_conv)

# D6
antes = len(df)
df = df.sort_values("volumen_vendido_kg", na_position="last")
df = df.drop_duplicates(
    subset=["anio", "mes", "estado", "municipio"], keep="first")
logging.info("Duplicados eliminados: %s", antes - len(df))

# D7
df["fecha_captura"] = pd.to_datetime(
    df["fecha_captura"], format="mixed", dayfirst=True, errors="coerce")
logging.info("fecha_captura unificada. Inválidas: %s",
             df["fecha_captura"].isna().sum())

# D9
df["fuente"] = "CNE - datos abiertos (lp_dis_vol_cil)"
logging.info("Columna fuente homologada a valor único")

# D10
df["es_comarca"] = [
    COMARCA.get((estado, municipio), 0)
    for estado, municipio in zip(df["estado"], df["municipio"])
]
df["region"] = np.where(
    df["es_comarca"] == 1, "Comarca Lagunera", "Resto del país")
df["estado_clave"] = df["estado"].map(lambda e: CLAVES.get(e, e.upper()[:3]))
df["llave_municipio"] = (
    df["estado_clave"] + "-"
    + df["municipio"].str.upper().str.replace(" ", "_", regex=False)
)
df["reporte_cero"] = (df["volumen_vendido_kg"] == 0).astype(int)
logging.info("Banderas de comarca, región y llave compuesta creadas")
logging.info("Registros con reporte en cero: %s", df["reporte_cero"].sum())

# D11: imputación con mediana de la Comarca y bandera de trazabilidad
df["volumen_imputado"] = 0
mediana_comarca = df.loc[df["es_comarca"] == 1, "volumen_vendido_kg"].median()
faltantes = df["volumen_vendido_kg"].isna()
df.loc[faltantes, "volumen_vendido_kg"] = mediana_comarca
df.loc[faltantes, "volumen_imputado"] = 1
logging.warning(
    "Imputados %s registros con mediana de la Comarca (%.1f)",
    faltantes.sum(), mediana_comarca)
logging.warning(
    "Lerdo, Matamoros, Nazas, Monterrey y Guadalupe no existen en la fuente")

# Tipos finales
df["anio"] = df["anio"].astype(int)
df["mes"] = df["mes"].astype(int)
df["volumen_vendido_kg"] = df["volumen_vendido_kg"].round(2)

orden = [
    "id_reporte", "fecha_captura", "anio", "mes", "estado", "estado_clave",
    "municipio", "llave_municipio", "region", "es_comarca",
    "volumen_vendido_kg", "volumen_imputado", "reporte_cero",
    "fuente", "observaciones",
]
df = df[orden].sort_values(
    ["es_comarca", "volumen_vendido_kg"], ascending=[False, False]
).reset_index(drop=True)

df.to_csv(LIMPIO, index=False, encoding="utf-8-sig")
logging.info("Dataset limpio guardado: %s filas -> %s", len(df), LIMPIO)

print(f"OK: {len(df)} filas -> {LIMPIO}")
print(f"Bitácora: {LOG}")
