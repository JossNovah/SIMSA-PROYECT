"""Valida los tres archivos limpios de oferta. Si algo falla, truena aquí
y no en Power BI."""
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
LIMPIOS = RAIZ / "datos" / "limpios"
CRUDOS = RAIZ / "datos" / "crudos"

RUTAS = {
    "vigentes": LIMPIOS / "permisos_vigentes_limpio.csv",
    "tramites": LIMPIOS / "tramites_limpio.csv",
    "tarifas": LIMPIOS / "tarifas_almacenamiento_limpio.csv",
}
for ruta in RUTAS.values():
    if not ruta.exists():
        raise SystemExit(
            f"No se encontró {ruta}.\nCorre primero el script 05."
        )

v = pd.read_csv(
    RUTAS["vigentes"], encoding="utf-8-sig",
    parse_dates=["fecha_otorga", "fecha_inicio", "fecha_venc",
                 "fecha_validacion", "fecha_actualizacion"])
t = pd.read_csv(RUTAS["tramites"], encoding="utf-8-sig",
                parse_dates=["fecha_admon_tramite"])
a = pd.read_csv(RUTAS["tarifas"], encoding="utf-8-sig")
filas_crudas_t = len(pd.read_csv(CRUDOS / "lp_per_tram_2025.csv",
                                 encoding="utf-8-sig"))

pruebas = {
    "vigentes: numero_permiso único": v["numero_permiso"].is_unique,
    "vigentes: sin nulos en llaves": v[
        ["numero_permiso", "razon_social", "tipo_permiso"]].isna().sum().sum() == 0,
    "vigentes: fechas son datetime": all(
        pd.api.types.is_datetime64_any_dtype(v[c]) for c in
        ["fecha_otorga", "fecha_inicio", "fecha_venc"]),
    "vigentes: sin fechas inválidas": v[
        ["fecha_otorga", "fecha_inicio", "fecha_venc"]].isna().sum().sum() == 0,
    "vigentes: vencimiento no anterior al inicio": (
        v["fecha_venc"] < v["fecha_inicio"]).sum() == 0,
    "vigentes: inversion numérica y positiva": (
        pd.api.types.is_float_dtype(v["inversion"])
        and (v["inversion"].dropna() > 0).all()),
    "vigentes: capacidad numérica y positiva": (
        pd.api.types.is_float_dtype(v["capacidad"])
        and (v["capacidad"].dropna() > 0).all()),
    "vigentes: banderas coinciden con nulos": (
        (v["sin_inversion"] == v["inversion"].isna().astype(int)).all()
        and (v["sin_capacidad"] == v["capacidad"].isna().astype(int)).all()),
    "vigentes: sin variantes de razón social": (
        v["razon_social"].nunique() == v["razon_social"].str.lower().nunique()),
    "vigentes: 5 tipos de permiso": v["tipo_permiso"].nunique() == 5,
    "trámites: id_tramite único": t["id_tramite"].is_unique,
    "trámites: fechas son datetime y válidas": (
        pd.api.types.is_datetime64_any_dtype(t["fecha_admon_tramite"])
        and t["fecha_admon_tramite"].isna().sum() == 0),
    "trámites: sin filas idénticas": t.drop(
        columns=["id_tramite", "solicitudes_identicas"]).duplicated().sum() == 0,
    "trámites: no se perdió ninguna solicitud": (
        t["solicitudes_identicas"].sum() == filas_crudas_t),
    "trámites: todo clasificado": (t["tipo_permiso"] != "Sin clasificar").all(),
    "tarifas: id_tarifa único": a["id_tarifa"].is_unique,
    "tarifas: tarifa numérica y positiva": (
        pd.api.types.is_float_dtype(a["tarifa"]) and (a["tarifa"] > 0).all()),
    "tarifas: todos los permisos existen en vigentes": a[
        "numero_permiso"].isin(v["numero_permiso"]).all(),
    "tarifas: unidad base y periodicidad completas": (
        (a["unidad_base"].str.strip() != "").all()
        and (a["periodicidad"] != "Otra").all()),
}

for nombre, resultado in pruebas.items():
    print(("OK    " if resultado else "FALLA ") + nombre)

assert all(pruebas.values()), "Hay pruebas fallidas, revisa bitacoras/limpieza_oferta.log"

print("\nAvisos (no son errores, son datos de la fuente):")
con_numero = t[t["sin_numero_permiso"] == 0]
huerfanos = (~con_numero["numero_permiso"].isin(v["numero_permiso"])).sum()
print(f"- Trámites con número de permiso que no está en vigentes: {huerfanos}")
print(f"- Trámites sin número de permiso (S/P): {int(t['sin_numero_permiso'].sum())}")
print(f"- Permisos vigentes sin monto de inversión: {int(v['sin_inversion'].sum())}")
print(f"- Permisos vigentes sin capacidad: {int(v['sin_capacidad'].sum())}")
print(f"- Permisos vencidos al corte: {int(v['vencido_al_corte'].sum())}")
print(f"- Permisos con inicio anterior al otorgamiento: "
      f"{int(v['fecha_inicio_anterior_otorga'].sum())}")

print("\nTodas las pruebas pasaron.")
