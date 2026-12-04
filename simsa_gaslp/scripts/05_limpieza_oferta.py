"""Limpieza de los tres archivos de oferta de la CNE: permisos vigentes,
permisos en trámite y tarifas de almacenamiento.

Cada decisión queda en bitacoras/limpieza_oferta.log con la cuenta de filas
afectadas. Nada se escribe en datos/crudos/.
"""
from pathlib import Path
import logging
import re
import unicodedata

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
CRUDOS = RAIZ / "datos" / "crudos"
LIMPIOS = RAIZ / "datos" / "limpios"
LOG = RAIZ / "bitacoras" / "limpieza_oferta.log"

VIGENTES = CRUDOS / "lp_per_vig_feb26.csv"
TRAMITES = CRUDOS / "lp_per_tram_2025.csv"
TARIFAS = CRUDOS / "lp_alm_tar_2025.csv"

LIMPIOS.mkdir(parents=True, exist_ok=True)
LOG.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=LOG,
    level=logging.INFO,
    filemode="w",
    format="%(asctime)s | %(levelname)s | %(message)s",
)

faltan = [p.name for p in (VIGENTES, TRAMITES, TARIFAS) if not p.exists()]
if faltan:
    raise SystemExit(
        f"No se encontraron {faltan} en {CRUDOS}.\n"
        "Copia los cuatro CSV originales dentro de datos/crudos/ antes de correr."
    )

# Unidades de las tarifas: nombre estándar y litros que equivale cada una.
# Barril = 158.987294928 L. Las unidades de masa (kg, tonelada) no se
# convierten porque dependen de la densidad del gas y no hay dato en la fuente.
BASES = {
    "litro": ("Litro", 1.0),
    "m3": ("Metro cúbico", 1000.0),
    "barril": ("Barril", 158.987294928),
    "kilogramo": ("Kilogramo", np.nan),
    "tonelada": ("Tonelada", np.nan),
}
PERIODOS = {"": "Por servicio", "dia": "Diaria", "mes": "Mensual"}


def sin_acentos(texto: str) -> str:
    """Quita diacríticos solo para comparar, no para mostrar."""
    return "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )


def texto_limpio(valor) -> str:
    """Colapsa espacios, quita espacios duros y recorta bordes."""
    if pd.isna(valor):
        return ""
    return re.sub(r"\s+", " ", str(valor).replace("\u00a0", " ")).strip()


def llave(valor) -> str:
    return sin_acentos(texto_limpio(valor)).lower()


def _moda(serie: pd.Series) -> str:
    """Variante más frecuente; si hay empate, prefiere la que no es MAYÚSCULAS."""
    cuentas = serie.value_counts()
    empatadas = cuentas[cuentas == cuentas.max()].index
    return sorted(empatadas, key=lambda t: (t.isupper(), t))[0]


def unificar_variantes(serie: pd.Series) -> pd.Series:
    """Misma razón social escrita distinto (mayúsculas, espacios) -> una sola."""
    return serie.groupby(serie.map(llave)).transform(_moda)


def leer(ruta: Path) -> pd.DataFrame:
    df = pd.read_csv(ruta, dtype=str, keep_default_na=False,
                     encoding="utf-8-sig")
    for col in df.columns:
        df[col] = df[col].map(texto_limpio)
    return df


# ------------------------------------------------------------------
# PERMISOS VIGENTES
# ------------------------------------------------------------------
v = leer(VIGENTES)
logging.info("Vigentes. Carga: %s filas, %s columnas", len(v), len(v.columns))

antes = v["razon_social"].copy()
v["razon_social"] = unificar_variantes(v["razon_social"])
logging.info("Vigentes. razon_social unificada: %s filas cambiadas",
             (antes != v["razon_social"]).sum())

# inversion y capacidad llegan como texto; "Ver nota" y vacíos pasan a nulo.
for col in ("inversion", "capacidad"):
    crudo = v[col].copy()
    v[col] = pd.to_numeric(crudo.str.replace(",", "", regex=False),
                           errors="coerce")
    no_num = ((crudo != "") & v[col].isna()).sum()
    logging.info("Vigentes. %s: %s nulos (%s eran texto, p. ej. 'Ver nota')",
                 col, v[col].isna().sum(), no_num)

v["sin_inversion"] = v["inversion"].isna().astype(int)
v["sin_capacidad"] = v["capacidad"].isna().astype(int)
v["unidad"] = v["unidad"].replace({"Ver nota": "No aplica"})
logging.warning(
    "Vigentes. inversion vacía en %s filas: son actividades sin "
    "infraestructura o sin dato; NO se imputa, queda nula con bandera",
    v["sin_inversion"].sum())

for col in ("fecha_otorga", "fecha_inicio", "fecha_venc",
            "fecha_validacion", "fecha_actualizacion"):
    v[col] = pd.to_datetime(v[col], format="%Y-%m-%d", errors="coerce")
    logging.info("Vigentes. %s: %s fechas inválidas", col, v[col].isna().sum())

v["fecha_inicio_anterior_otorga"] = (
    v["fecha_inicio"] < v["fecha_otorga"]).astype(int)
v["vencido_al_corte"] = (v["fecha_venc"] < v["fecha_actualizacion"]).astype(int)
logging.warning("Vigentes. Inicio anterior al otorgamiento: %s fila(s)",
                v["fecha_inicio_anterior_otorga"].sum())
logging.warning("Vigentes. Permisos con vencimiento anterior al corte: %s",
                v["vencido_al_corte"].sum())

antes = len(v)
v = v.drop_duplicates(subset=["numero_permiso"], keep="first")
logging.info("Vigentes. Duplicados por numero_permiso eliminados: %s",
             antes - len(v))

v["anio"] = v["anio"].astype(int)
orden_v = [
    "numero_permiso", "razon_social", "tipo_permiso", "denominacion_permiso",
    "fecha_otorga", "fecha_inicio", "fecha_venc",
    "inversion", "capacidad", "unidad",
    "sin_inversion", "sin_capacidad",
    "fecha_inicio_anterior_otorga", "vencido_al_corte",
    "fecha_validacion", "fecha_actualizacion", "anio", "nota",
]
v = v[orden_v].sort_values("numero_permiso").reset_index(drop=True)
v.to_csv(LIMPIOS / "permisos_vigentes_limpio.csv",
         index=False, encoding="utf-8-sig")
logging.info("Vigentes. Guardado: %s filas", len(v))

# ------------------------------------------------------------------
# PERMISOS EN TRÁMITE
# ------------------------------------------------------------------
t = leer(TRAMITES)
filas_crudas_t = len(t)
logging.info("Trámites. Carga: %s filas, %s columnas", len(t), len(t.columns))

antes = t["razon_social"].copy()
t["razon_social"] = unificar_variantes(t["razon_social"])
logging.info("Trámites. razon_social unificada: %s filas cambiadas",
             (antes != t["razon_social"]).sum())

# La descripción del permiso se homologa contra la de permisos vigentes
# y de ahí se toma el tipo general (Expendio, Distribución, etc.).
canon = (v.drop_duplicates("denominacion_permiso")
          .assign(k=lambda d: d["denominacion_permiso"].map(llave))
          .set_index("k"))
t["_k"] = t["tipo_permiso"].map(llave)
t["denominacion_permiso"] = t["_k"].map(canon["denominacion_permiso"]) \
    .fillna(t["tipo_permiso"])
t["tipo_permiso"] = t["_k"].map(canon["tipo_permiso"]).fillna("Sin clasificar")
t = t.drop(columns="_k")
logging.info("Trámites. Sin clasificar tras homologar: %s",
             (t["tipo_permiso"] == "Sin clasificar").sum())

t["fecha_admon_tramite"] = pd.to_datetime(
    t["fecha_admon_tramite"], format="%Y-%m-%d", errors="coerce")
logging.info("Trámites. fecha_admon_tramite: %s fechas inválidas",
             t["fecha_admon_tramite"].isna().sum())

# Filas idénticas: se deja una y se conserva cuántas había, para no perder
# el conteo original (puede haber solicitudes distintas con los mismos datos).
columnas_t = list(t.columns)
t["solicitudes_identicas"] = t.groupby(columnas_t)["estatus"].transform("size")
antes = len(t)
t = t.drop_duplicates(subset=columnas_t, keep="first")
logging.warning(
    "Trámites. Filas idénticas colapsadas: %s (el conteo original se "
    "conserva en solicitudes_identicas; suma=%s)",
    antes - len(t), t["solicitudes_identicas"].sum())

t["sin_numero_permiso"] = (t["numero_permiso"] == "S/P").astype(int)
t = t.sort_values(
    ["fecha_admon_tramite", "razon_social", "tipo_solicitud",
     "numero_permiso", "denominacion_permiso"], kind="stable"
).reset_index(drop=True)
t.insert(0, "id_tramite", np.arange(1, len(t) + 1))
orden_t = [
    "id_tramite", "fecha_admon_tramite", "estatus", "tipo_solicitud",
    "razon_social", "numero_permiso", "sin_numero_permiso", "tipo_permiso",
    "denominacion_permiso", "tipo_solicitud_modificacion",
    "solicitudes_identicas",
]
t = t[orden_t]
t.to_csv(LIMPIOS / "tramites_limpio.csv", index=False, encoding="utf-8-sig")
logging.info("Trámites. Guardado: %s filas (crudas: %s)", len(t), filas_crudas_t)

# ------------------------------------------------------------------
# TARIFAS DE ALMACENAMIENTO
# ------------------------------------------------------------------
a = leer(TARIFAS)
logging.info("Tarifas. Carga: %s filas, %s columnas", len(a), len(a.columns))

a["permisionario"] = unificar_variantes(a["permisionario"])
a["tarifa"] = pd.to_numeric(a["tarifa"].str.replace(",", "", regex=False),
                            errors="coerce")
logging.info("Tarifas. tarifa nula tras conversión: %s", a["tarifa"].isna().sum())

partes = a["unidad"].map(lambda u: u.split("/"))
a["unidad_base"] = partes.map(
    lambda p: BASES.get(llave(p[1]), (p[1], np.nan))[0] if len(p) > 1 else "")
a["_litros"] = partes.map(
    lambda p: BASES.get(llave(p[1]), (None, np.nan))[1] if len(p) > 1 else np.nan)
a["periodicidad"] = partes.map(
    lambda p: PERIODOS.get(llave(p[2]) if len(p) > 2 else "", "Otra"))
a["tarifa_equiv_pesos_litro"] = (a["tarifa"] / a["_litros"]).round(6)
logging.info("Tarifas. Unidades distintas en origen: %s -> %s bases x %s periodos",
             a["unidad"].nunique(), a["unidad_base"].nunique(),
             a["periodicidad"].nunique())
logging.warning(
    "Tarifas. %s filas en kg o tonelada no tienen equivalente en litros "
    "(falta densidad); quedan nulas en tarifa_equiv_pesos_litro",
    a["tarifa_equiv_pesos_litro"].isna().sum())

a = a.rename(columns={"id": "id_tarifa", "no_permiso": "numero_permiso"})
a["id_tarifa"] = a["id_tarifa"].astype(int)
a["anio"] = a["anio"].astype(int)
antes = len(a)
a = a.drop_duplicates(subset=["id_tarifa"], keep="first")
logging.info("Tarifas. Duplicados por id eliminados: %s", antes - len(a))

en_vigentes = a["numero_permiso"].isin(v["numero_permiso"]).sum()
logging.info("Tarifas. Filas cuyo permiso existe en vigentes: %s de %s",
             en_vigentes, len(a))

orden_a = [
    "id_tarifa", "numero_permiso", "permisionario", "anio", "tipo_servicio",
    "tipo_cargo", "tarifa", "unidad", "unidad_base", "periodicidad",
    "tarifa_equiv_pesos_litro",
]
a = a[orden_a].sort_values("id_tarifa").reset_index(drop=True)
a.to_csv(LIMPIOS / "tarifas_almacenamiento_limpio.csv",
         index=False, encoding="utf-8-sig")
logging.info("Tarifas. Guardado: %s filas", len(a))

print(f"OK vigentes: {len(v)} filas -> permisos_vigentes_limpio.csv")
print(f"OK trámites: {len(t)} filas ({filas_crudas_t} crudas) -> tramites_limpio.csv")
print(f"OK tarifas:  {len(a)} filas -> tarifas_almacenamiento_limpio.csv")
print(f"Bitácora: {LOG}")
