# Lluvia y temperatura mensual por parroquia, desde 1981

## ¿Qué es?

Cuánto llueve y qué temperatura hace en el municipio Junín (Táchira, Venezuela) y en cada una de sus cuatro
parroquias, **mes a mes desde enero de 1981**. Trae dos cosas:

- **Una tabla** (`junin_clima_mensual.csv`) con la serie mensual de lluvia y temperatura de cada parroquia y
  del municipio completo: una fila por zona y por mes.
- **Un mapa** (`junin_clima_parroquias.geojson` y `.gpkg`) con el clima típico de cada parroquia en el
  período 1991-2020, la "normal climatológica" que usa la Organización Meteorológica Mundial: lluvia anual,
  lluvia de cada mes, mes más lluvioso y más seco, y temperaturas media, máxima y mínima.

La lluvia viene de **CHIRPS v2.0**, que combina imágenes de satélite con pluviómetros (celdas de unos 5,5 km).
La temperatura viene de **ERA5-Land**, el reanálisis del servicio de clima de Copernicus (unos 9 km),
calculada a la elevación media de cada parroquia.

## ¿Para qué sirve?

- Para conocer las temporadas de lluvia y comparar años secos y lluviosos.
- Para cruzar la lluvia con deslizamientos (`relieve/pendientes-copernicus-dem-osm`) o inundaciones
  (`riesgos/zonas-inundables-hand-osm`): por ejemplo, cuánto llovió el mes de un evento comparado con lo normal.
- Para trabajos escolares y universitarios sobre clima y cambio climático en el municipio.
- Como línea de base para un futuro sistema de alerta temprana, que necesitará saber cuánta lluvia es
  "mucha" en cada parroquia.

## Cómo se ve

Las parroquias en azul, sobre el contorno del municipio. Pulsa una parroquia para ver su clima típico.

## Cifras (normal 1991-2020)

| Zona | Elevación media | Lluvia anual | Temp. media | Máx. media | Mín. media | Mes más lluvioso | Mes más seco |
|---|---|---|---|---|---|---|---|
| Municipio Junín | 1.482 m | 1.232 mm | 18,5 °C | 22,9 °C | 14,8 °C | octubre | febrero |
| Parroquia Rubio | 1.075 m | 1.194 mm | 20,7 °C | 25,3 °C | 16,7 °C | noviembre | febrero |
| Parroquia La Petrólea | 1.805 m | 1.295 mm | 16,5 °C | 20,9 °C | 13,0 °C | octubre | febrero |
| Parroquia Quinimarí | 2.531 m | 1.345 mm | 12,8 °C | 16,6 °C | 9,9 °C | junio | enero |
| Parroquia Bramón | 1.551 m | 1.189 mm | 18,2 °C | 22,5 °C | 14,6 °C | octubre | febrero |

- La lluvia sigue dos temporadas: **seca de diciembre a marzo** (unos 40 a 70 mm al mes en el municipio) y
  **lluviosa de abril a noviembre**, con dos máximos, uno en junio (unos 140 mm) y otro en octubre y
  noviembre (unos 140 mm).
- Desde 1981, el año más lluvioso fue 2010 (1.844 mm en el municipio) y el más seco 2014 (821 mm).
- La temperatura media anual del municipio subió unos 0,14 °C por década entre 1981 y 2025, según ERA5-Land.

## Ficha

| | |
|---|---|
| **Fuente** | Lluvia: [CHIRPS v2.0](https://www.chc.ucsb.edu/data/chirps) mensual, Climate Hazards Center (UC Santa Barbara), dominio público. Temperatura: [ERA5-Land](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land) (Copernicus Climate Change Service / ECMWF), leído con la [API histórica de Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) (CC BY 4.0). Elevación: Copernicus DEM GLO-30. Parroquias: [OpenStreetMap](https://www.openstreetmap.org/relation/3324562) (`limites/parroquias-osm`). |
| **Licencia** | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), porque usa los polígonos de las parroquias de OpenStreetMap. Lleva además los avisos de CHIRPS, Copernicus y Open-Meteo. |
| **Cómo citarlo** | © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright Lluvia: CHIRPS v2.0, Climate Hazards Center, UC Santa Barbara (Funk et al., 2015). Temperatura: contains modified Copernicus Climate Change Service information 1981-2026 (ERA5-Land), obtenida con Open-Meteo.com (CC BY 4.0). Elevación: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. |
| **Referencia de CHIRPS** | Funk, C. et al. (2015). The climate hazards infrared precipitation with stations — a new environmental record for monitoring extremes. *Scientific Data* 2, 150066. https://doi.org/10.1038/sdata.2015.66 |
| **Período** | Lluvia: enero de 1981 a octubre de 2026. Temperatura: enero de 1981 a noviembre de 2026 (último mes completo). |
| **Sistema de referencia** | EPSG:4326 (WGS 84). |
| **Archivos** | `junin_clima_mensual.csv`, `junin_clima_parroquias.geojson`, `junin_clima_parroquias.gpkg` (capa `clima_parroquias`) |

## Columnas de la tabla mensual (`junin_clima_mensual.csv`)

| Columna | Qué significa |
|---|---|
| `zona`, `ubigeo` | Parroquia o municipio y su código INE (201400 = municipio completo) |
| `anio`, `mes` | Año y mes (1 a 12) |
| `lluvia_mm` | Lluvia del mes en milímetros, promedio de la zona; vacía si CHIRPS aún no publica ese mes |
| `temp_media_c`, `temp_max_c`, `temp_min_c` | Temperatura media del mes y promedio de las máximas y mínimas diarias, en °C; vacías si el mes no está completo |
| `licencia` | Licencia del dato |

## Columnas del mapa (`junin_clima_parroquias`)

`lluvia_anual_mm`, `lluvia_ene_mm` … `lluvia_dic_mm`, `mes_mas_lluvioso`, `mes_mas_seco`, `temp_media_c`,
`temp_max_c`, `temp_min_c` (todas del período 1991-2020), `elevacion_media_m`, `anio_mas_lluvioso` y
`anio_mas_seco` (años completos desde 1981). Su descripción completa está en `datapackage.json`.

## Cómo se obtuvo

Con el script [`scripts/generar_clima_parroquias.py`](../../../scripts/generar_clima_parroquias.py):

```powershell
pip install -r requirements.txt
python scripts/generar_clima_parroquias.py
```

1. **Lluvia.** Lee, mes a mes, solo la ventana de Junín de los mapas mensuales de CHIRPS que publica el
   Climate Hazards Center (archivos COG); si ese servidor no responde, usa el servidor ERDDAP de NOAA. Son 50
   celdas de 0,05°. La lluvia de cada parroquia es el promedio de las celdas, pesado por la parte de cada
   celda que cae dentro de ella (áreas medidas en EPSG:2201).
2. **Temperatura.** Calcula la elevación media de cada parroquia con el Copernicus DEM y pide a Open-Meteo la
   temperatura diaria de ERA5-Land en un punto de la parroquia, corregida a esa elevación. Luego promedia
   por mes (solo meses completos).
3. **Municipio.** Promedio de las cuatro parroquias, pesado por su área.
4. Guarda la tabla y el mapa. Los datos descargados quedan en la carpeta `_clima/` (no se sube a Git), así
   que una segunda corrida no vuelve a descargarlos; bórrala para actualizar.

> **Si usas Windows y tienes PostGIS instalado:** puede aparecer un error de PROJ (sistema de referencia) al
> correr el script, porque la variable `PROJ_LIB` apunta a una versión vieja. Para esa sesión de PowerShell,
> apúntala a la carpeta de rasterio:
> `$env:PROJ_LIB = python -c "import rasterio, os; print(os.path.join(os.path.dirname(rasterio.__file__), 'proj_data'))"; $env:PROJ_DATA = $env:PROJ_LIB`

## Limitaciones

- Son **estimaciones de modelos regionales**, no mediciones de una estación meteorológica en Junín. CHIRPS
  ve celdas de 5,5 km: un aguacero muy local sobre una sola quebrada puede no aparecer o quedar repartido.
- En montaña, CHIRPS tiende a subestimar la lluvia de las partes altas, y en Junín hay pocos pluviómetros
  que lo corrijan.
- La temperatura de ERA5-Land se corrige con la altura, pero es el valor de una zona, no de un punto: en
  Quinimarí la diferencia entre el fondo del valle y la cumbre es de más de 10 °C.
- Los meses más recientes pueden cambiar un poco cuando CHIRPS y ERA5-Land publican sus versiones definitivas.
