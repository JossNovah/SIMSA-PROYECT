# Estudio de mercado gas LP — Comarca Lagunera

Equipo de Análisis de Datos · 4 integrantes · Torreón, Coahuila

## Requisitos

- Python 3.11 o superior
- `pip install -r requirements.txt`

## Orden de ejecución

1. Copiar los cuatro CSV originales a `datos/crudos/`:
   `lp_dis_vol_cil_feb26.csv`, `lp_per_vig_feb26.csv`,
   `lp_per_tram_2025.csv` y `lp_alm_tar_2025.csv`
2. `python scripts/01_generar_dataset_sucio.py`
3. `python scripts/02_auditoria_dataset_sucio.py`
4. `python scripts/03_limpieza_dataset.py`
5. `python scripts/04_validacion_dataset_limpio.py`
6. `python scripts/05_limpieza_oferta.py`
7. `python scripts/06_validacion_oferta.py`
8. `python scripts/07_exportar_powerbi.py`
9. Cargar en Power BI los CSV de `listos_para_powerbi/`, abrir
   `powerbi/medidas.dax` y `powerbi/graficos.md` y construir el tablero

## Regla de oro

Ningún script escribe en `datos/crudos/`. El archivo original es intocable.

Toda corrección queda registrada en `bitacoras/limpieza.log` para que el proceso
sea auditable y reproducible.

## Salidas

- `datos/sucios/dataset_sucio_gaslp.csv` — dataset con once defectos documentados
- `datos/limpios/dataset_limpio_gaslp.csv` — dataset de demanda validado
- `datos/limpios/permisos_vigentes_limpio.csv`,
  `tramites_limpio.csv` y `tarifas_almacenamiento_limpio.csv` — oferta validada
- `listos_para_powerbi/*.csv` — los 8 CSV que se cargan en Power BI
