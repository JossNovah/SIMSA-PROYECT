"""Exporta el modelo estrella para Power BI.

Todo lo que se carga en Power BI queda en listos_para_powerbi/.
UTF-8 con BOM para que Excel y Power BI respeten los acentos.
"""
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
LIMPIOS = RAIZ / "datos" / "limpios"
LIMPIO = LIMPIOS / "dataset_limpio_gaslp.csv"
VIGENTES = LIMPIOS / "permisos_vigentes_limpio.csv"
TRAMITES = LIMPIOS / "tramites_limpio.csv"
TARIFAS = LIMPIOS / "tarifas_almacenamiento_limpio.csv"
SALIDA = RAIZ / "listos_para_powerbi"
SALIDA.mkdir(parents=True, exist_ok=True)

for ruta, paso in ((LIMPIO, "03"), (VIGENTES, "05"), (TRAMITES, "05"),
                   (TARIFAS, "05")):
    if not ruta.exists():
        raise SystemExit(
            f"No se encontró {ruta}.\nCorre primero el script {paso}."
        )

MESES = {1: "enero", 2: "febrero", 3: "marzo", 4: "abril", 5: "mayo",
         6: "junio", 7: "julio", 8: "agosto", 9: "septiembre",
         10: "octubre", 11: "noviembre", 12: "diciembre"}

# ---------------- Demanda: ventas de gas LP por municipio ----------------
df = pd.read_csv(LIMPIO, encoding="utf-8-sig")

hechos = df[[
    "id_reporte", "fecha_captura", "anio", "mes", "llave_municipio",
    "volumen_vendido_kg", "volumen_imputado", "reporte_cero",
]]
hechos.to_csv(SALIDA / "fact_ventas.csv", index=False, encoding="utf-8-sig")

dim_municipio = (
    df[["llave_municipio", "municipio", "estado", "estado_clave",
        "region", "es_comarca"]]
    .drop_duplicates(subset=["llave_municipio"])
    .sort_values("municipio")
)
dim_municipio.to_csv(SALIDA / "dim_municipio.csv",
                     index=False, encoding="utf-8-sig")

# Las fechas salen de los propios hechos para que la relación siempre cruce.
fechas = pd.to_datetime(df["fecha_captura"]).drop_duplicates().sort_values()
dim_tiempo = pd.DataFrame({
    "fecha": fechas.dt.strftime("%Y-%m-%d"),
    "anio": fechas.dt.year,
    "mes": fechas.dt.month,
    "nombre_mes": fechas.dt.month.map(MESES),
})
dim_tiempo.to_csv(SALIDA / "dim_tiempo.csv", index=False, encoding="utf-8-sig")

# ---------------- Oferta: permisos, trámites y tarifas ----------------
vig = pd.read_csv(VIGENTES, encoding="utf-8-sig")
tram = pd.read_csv(TRAMITES, encoding="utf-8-sig")
tar = pd.read_csv(TARIFAS, encoding="utf-8-sig")

dim_permiso = (
    vig[["numero_permiso", "razon_social", "tipo_permiso",
         "denominacion_permiso"]]
    .drop_duplicates(subset=["numero_permiso"])
    .sort_values("numero_permiso")
)
dim_permiso.to_csv(SALIDA / "dim_permiso.csv",
                   index=False, encoding="utf-8-sig")

dim_tipo_permiso = pd.DataFrame({
    "tipo_permiso": sorted(
        set(vig["tipo_permiso"]) | set(tram["tipo_permiso"]))
})
dim_tipo_permiso.to_csv(SALIDA / "dim_tipo_permiso.csv",
                        index=False, encoding="utf-8-sig")

fact_vigentes = vig[[
    "numero_permiso", "fecha_otorga", "fecha_inicio", "fecha_venc",
    "inversion", "capacidad", "unidad",
    "sin_inversion", "sin_capacidad", "vencido_al_corte",
]]
fact_vigentes.to_csv(SALIDA / "fact_permisos_vigentes.csv",
                     index=False, encoding="utf-8-sig")

fact_tramites = tram[[
    "id_tramite", "fecha_admon_tramite", "tipo_permiso", "tipo_solicitud",
    "tipo_solicitud_modificacion", "razon_social", "numero_permiso",
    "sin_numero_permiso", "solicitudes_identicas",
]]
fact_tramites.to_csv(SALIDA / "fact_tramites.csv",
                     index=False, encoding="utf-8-sig")

fact_tarifas = tar[[
    "id_tarifa", "numero_permiso", "tipo_cargo", "tarifa", "unidad",
    "unidad_base", "periodicidad", "tarifa_equiv_pesos_litro",
]]
fact_tarifas.to_csv(SALIDA / "fact_tarifas.csv",
                    index=False, encoding="utf-8-sig")

print(f"Modelo exportado en {SALIDA}")
print(f"fact_ventas: {len(hechos)} filas")
print(f"dim_municipio: {len(dim_municipio)} filas")
print(f"dim_tiempo: {len(dim_tiempo)} filas")
print(f"dim_permiso: {len(dim_permiso)} filas")
print(f"dim_tipo_permiso: {len(dim_tipo_permiso)} filas")
print(f"fact_permisos_vigentes: {len(fact_vigentes)} filas")
print(f"fact_tramites: {len(fact_tramites)} filas")
print(f"fact_tarifas: {len(fact_tarifas)} filas")
