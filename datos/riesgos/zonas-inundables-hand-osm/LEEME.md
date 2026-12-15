# Zonas inundables aproximadas (estimación con HAND)

> **Importante: esto es una estimación hecha por computadora, NO un mapa oficial de riesgo.** No considera
> cuánta agua lleva cada río, ni la lluvia, ni puentes, muros, canalizaciones o rellenos. No la uses para
> decidir sobre una vivienda o un terreno concreto sin un estudio hidráulico y una visita de campo. Para
> información oficial, consulta a Protección Civil y a la Alcaldía de Junín.

## ¿Qué es?

Las zonas del municipio Junín (Táchira, Venezuela) que quedan **pocos metros por encima del río al que
drenan** y que, por eso, podrían inundarse en una crecida. Se calculan con el índice **HAND** (en inglés,
*Height Above the Nearest Drainage*, "altura sobre el drenaje más cercano"):

para cada punto del terreno se sigue el camino que tomaría el agua cuesta abajo hasta llegar a un río, y se
mide cuántos metros más alto está ese punto que el río. Un patio 1 m por encima del río se moja con una
crecida pequeña; una casa 15 m por encima, casi nunca.

Las zonas se agrupan en tres niveles:

| Nivel | Altura sobre el río | Lectura |
|---|---|---|
| **Alta** | 0 a 2 m | se inundaría con crecidas frecuentes |
| **Media** | 2 a 5 m | se inundaría con crecidas fuertes |
| **Baja** | 5 a 10 m | solo con crecidas extraordinarias |

Además se publica el ráster `junin_hand_m.tif`, con el valor de HAND de cada celda de unos 10 m (hasta 30 m
sobre el río), para quien quiera usar otros umbrales.

## ¿Para qué sirve?

- Para **orientar** estudios de riesgo y **priorizar** qué sectores visitar en campo.
- Para saber cuántas edificaciones están cerca del nivel de cada río y quebrada.
- Como **punto de partida para un sistema de alerta temprana**: junto con la lluvia
  (`clima/clima-mensual-chirps-era5-osm`) y, en el futuro, pluviómetros y sensores de nivel en los ríos,
  permite saber qué sectores avisar primero cuando sube una quebrada.

## Cómo se ve

Manchas azules a lo largo de los ríos: azul oscuro para el nivel alto, azul medio para el medio y azul claro
para el bajo. Pulsa una zona para ver su río y cuántas edificaciones tiene.

## Cifras

| Nivel | Área | Edificaciones |
|---|---|---|
| Alta (0-2 m) | 6,6 km² | 1.695 |
| Media (2-5 m) | 2,7 km² | 2.095 |
| Baja (5-10 m) | 4,5 km² | 2.748 |

Ríos y quebradas con más edificaciones en las zonas (alta / media / baja):

| Río o quebrada | Alta | Media | Baja |
|---|---|---|---|
| Río Carapo | 440 | 760 | 946 |
| Quebrada La Capacha | 261 | 177 | 141 |
| Quebrada La Pedregosa | 88 | 124 | 225 |
| Quebrada La Lejía | 75 | 40 | 142 |
| Río Quinimarí | 9 | 17 | 46 |
| Quebradas sin nombre en OSM | 802 | 966 | 1.217 |

Muchas de las edificaciones están junto a quebradas pequeñas que aún no tienen nombre en OpenStreetMap:
ponerles nombre allí mejoraría esta capa en la próxima actualización.

## Ficha

| | |
|---|---|
| **Fuente** | Modelo de elevación [Copernicus DEM GLO-30](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) (30 m, datos de 2011 a 2015), ríos y quebradas de [OpenStreetMap](https://www.openstreetmap.org/) (conjunto `hidrografia/rios-osm`, descargado el 2026-12-14) y edificaciones de Google Open Buildings v3 (solo para contarlas). Método: Nobre et al. (2011), [Journal of Hydrology 404](https://doi.org/10.1016/j.jhydrol.2011.03.051). |
| **Licencia** | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), porque usa los ríos y el límite municipal de OpenStreetMap. Lleva además el aviso obligatorio de Copernicus (abajo). |
| **Cómo citarlo** | © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright Zonas inundables: JuninData (2026), produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. Edificaciones: Google Open Buildings v3. |
| **Sistema de referencia** | EPSG:4326 (WGS 84). El ráster usa una grilla de 1/3 de segundo de arco (unos 10 m). Para medir, reproyecta a EPSG:2201 (REGVEN / UTM 18N). |
| **Archivos** | `junin_zonas_inundables_hand.geojson`, `junin_zonas_inundables_hand.gpkg` (capa `zonas_inundables_hand`), `junin_hand_m.tif` |

## Columnas

| Columna | Qué significa |
|---|---|
| `clase` | 1 alta, 2 media, 3 baja |
| `susceptibilidad` | `alta`, `media` o `baja` |
| `descripcion` | Qué significa el nivel, en palabras |
| `hand_medio_m` | Altura media de la zona sobre el río al que drena, en metros |
| `area_ha` | Área en hectáreas, medida en EPSG:2201 |
| `edificaciones` | Edificaciones de Google Open Buildings cuyo centro cae dentro de la zona |
| `rio_cercano` | Nombre en OpenStreetMap del río o quebrada más cercano; vacío si ese cauce no tiene nombre |
| `fuente`, `licencia` | Origen y licencia del dato |

El ráster `junin_hand_m.tif` guarda números enteros con un factor de escala de 0,1 que QGIS y GDAL aplican
solos; si tu programa no lo aplica, divide el valor entre 10.

## Cómo se obtuvo

Con el script [`scripts/generar_zonas_inundables_hand.py`](../../../scripts/generar_zonas_inundables_hand.py):

```powershell
pip install -r requirements.txt
python scripts/generar_zonas_inundables_hand.py
```

1. Lee el DEM de Copernicus con un margen de 5 km alrededor de Junín (para contar el agua que llega desde
   fuera) y lo pasa a una grilla de 10 m en UTM 18N.
2. "Graba" en el relieve los ríos y quebradas de OpenStreetMap (los baja 10 m) para que el agua siga el cauce
   real y no uno desviado por errores del modelo.
3. Rellena hoyos y zonas planas y calcula hacia dónde corre el agua en cada celda (método D8, librería
   [pysheds](https://github.com/mdbartos/pysheds)).
4. Calcula HAND sobre el relieve original: la diferencia de altura entre cada celda y la celda de río a la
   que drena. El 98 % del municipio drena a algún río o quebrada de OSM.
5. Clasifica en los tres niveles, une las manchas de menos de 0,2 hectáreas a sus vecinas, separa las zonas
   según el río más cercano, las recorta con el límite municipal de OpenStreetMap y cuenta las edificaciones.

Los umbrales de cada nivel y los demás parámetros están al principio del script.

## Limitaciones

- **No es un modelo hidráulico.** HAND solo dice qué tan alto está un terreno respecto al río; no calcula
  cuánta agua trae una crecida ni hasta dónde llega. Un río grande como el Carapo puede subir más de 2 m y
  una quebrada pequeña, mucho menos.
- El DEM es de 30 m y de **superficie**: en la ciudad incluye parte de los edificios y en el bosque las copas
  de los árboles. Dentro de Rubio el cauce real, los muros y las canalizaciones no se ven.
- Solo cuentan como drenaje los ríos y quebradas dibujados en OpenStreetMap. Donde falta una quebrada, el
  terreno se mide contra un río más lejano y puede parecer más seguro de lo que es.
- No incluye crecidas torrenciales con barro y piedras (flujos de detritos), que en quebradas de montaña
  pueden salirse del cauce a alturas mayores.
- Los niveles son aproximados y no fueron validados con inundaciones registradas. Comparar esta capa con las
  zonas afectadas en eventos recientes es el siguiente paso para calibrarla.

## Aviso de Copernicus

Este conjunto fue producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space
GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.
The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability
for any use of the Copernicus WorldDEM-30. Quien redistribuya estos datos debe conservar este aviso.
