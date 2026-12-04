# Especificación del tablero

Todos los CSV se cargan desde `listos_para_powerbi/` (UTF-8).

## Modelo y relaciones

Demanda:

- `dim_municipio[llave_municipio]` 1 → * `fact_ventas[llave_municipio]`
- `dim_tiempo[fecha]` 1 → * `fact_ventas[fecha_captura]`. Marcar
  `dim_tiempo` como tabla de fechas.

Oferta:

- `dim_tipo_permiso[tipo_permiso]` 1 → * `dim_permiso[tipo_permiso]`
- `dim_tipo_permiso[tipo_permiso]` 1 → * `fact_tramites[tipo_permiso]`
- `dim_permiso[numero_permiso]` 1 → * `fact_permisos_vigentes[numero_permiso]`
- `dim_permiso[numero_permiso]` 1 → * `fact_tarifas[numero_permiso]`

No relacionar `fact_tramites` con `dim_permiso`: 212 trámites aún no tienen
número de permiso (`S/P`) y se crearía una ruta doble hacia `dim_tipo_permiso`.
La oferta no trae estado ni municipio, por eso no se relaciona con la demanda.

## Página 1 — Nacional

- Tarjetas: `[Volumen total (ton)]`, `[Municipios con reporte]`, `[HHI Comarca]`
- Barras horizontales: eje `dim_municipio[municipio]`, valor `[Volumen total (kg)]`, filtro Top N = 15
- Mapa: ubicación `municipio`, tamaño `[Volumen total (kg)]`
- Treemap: leyenda `estado`, valor `[Volumen total (kg)]`
- Tabla: `municipio`, `[Volumen total (kg)]`, `[Participación del municipio]`, `[Ranking municipio]`

## Página 2 — Comarca Lagunera

- Filtro de página: `dim_municipio[es_comarca] = 1`
- Barras: `municipio`, `[Volumen total (kg)]`
- Tarjetas: `[Promedio por municipio (kg)]`, `[Mediana por municipio (kg)]`, `[Desviación estándar (kg)]`, `[Coeficiente de variación]`
- Anillo: `municipio`, `[Participación del municipio]`
- Tabla de control: `volumen_imputado`, `reporte_cero`, conteos

## Página 3 — Media contra mediana

Líneas dobles por estado con `[Promedio por municipio (kg)]` y
`[Mediana por municipio (kg)]`. Ahí se ve dónde la media miente.

## Página 4 — Oferta

Tabla del padrón de permisos (`dim_permiso` con `fact_permisos_vigentes`):
`razon_social`, `tipo_permiso`, `inversion`, `capacidad`.
Barras por `dim_tipo_permiso[tipo_permiso]` con `[Permisos vigentes]` y
`[Trámites en curso]`. Dispersión inversión contra capacidad.
Tarjetas: `[Inversión total]`, `[Capacidad total (litros)]`,
`[Permisos sin inversión]`, `[Permisos vencidos al corte]`.
Tarifas: barras por `permisionario` con `[Tarifa promedio (pesos/litro)]`,
filtrando `periodicidad` para no mezclar cargos por servicio con cargos diarios.

Ojo: `inversion` está vacía en 3,595 permisos y `capacidad` en 167. Son
actividades sin infraestructura o sin dato; Power BI las deja fuera de las
sumas y promedios, no se imputaron.

## Formato

Fondo `#0F1B24`, acento `#F26B21`, texto `#F2F2F2`, borde izquierdo naranja
de 4 px en tarjetas.

## Nota de exposición

La moda de la Comarca no existe con cuatro valores distintos: la tarjeta de
moda va en la página nacional, no en la de la comarca.
