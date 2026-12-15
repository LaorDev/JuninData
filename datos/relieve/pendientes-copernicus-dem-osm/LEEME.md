# Pendiente y orientación del terreno

## ¿Qué es?

Qué tan inclinado es el terreno del municipio Junín (Táchira, Venezuela) y hacia dónde miran sus laderas,
calculado con el modelo de elevación
[Copernicus DEM GLO-30](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM)
(30 m). Trae:

- **Una capa de polígonos** con el territorio dividido en cinco clases de pendiente:

  | Clase | Pendiente | Área | % del municipio |
  |---|---|---|---|
  | 1 | Plana a suave (0-5°) | 24,7 km² | 8,0 % |
  | 2 | Moderada (5-15°) | 115,3 km² | 37,3 % |
  | 3 | Fuerte (15-25°) | 87,6 km² | 28,4 % |
  | 4 | Muy fuerte (25-35°) | 53,7 km² | 17,4 % |
  | 5 | Escarpada (más de 35°) | 27,4 km² | 8,9 % |

- **Tres rásters GeoTIFF** para análisis en QGIS u otro programa:
  - `junin_elevacion_m.tif`: altura sobre el nivel del mar, en metros;
  - `junin_pendiente_grados.tif`: pendiente en grados (0 = plano, 90 = vertical);
  - `junin_orientacion_grados.tif`: hacia dónde mira la ladera, en grados desde el norte en sentido horario
    (0 = norte, 90 = este, 180 = sur, 270 = oeste); vale -1 donde el terreno es casi plano (menos de 2°).

## ¿Para qué sirve?

- Es la **base para estudiar el riesgo de deslizamientos**: las laderas de más de 25° son las más propensas,
  sobre todo si además llueve mucho, el suelo está desnudo o hubo cortes de carretera. Se puede cruzar con
  la capa de lluvia (`clima/clima-mensual-chirps-era5-osm`), la cobertura del suelo
  (`ambiente/cobertura-worldcover-2021-osm`) y las edificaciones.
- Para planificar caminos, cultivos o construcciones, y para ubicar las laderas más soleadas o más húmedas
  según su orientación.

**No es por sí sola un mapa de amenaza por deslizamientos**: una ladera empinada de roca firme puede ser
estable y una suave de suelo saturado puede deslizarse.

## Cómo se ve

Polígonos de verde (plano) a rojo oscuro (escarpado). Pulsa un polígono para ver su pendiente media.

## Cifras

- La pendiente media del municipio es de 18,2°. Lo más plano es el valle de Rubio, al norte; lo más
  escarpado, las montañas de La Petrólea y Quinimarí, al sur.
- Laderas por orientación: norte 15 %, noreste 19 %, este 20 %, sureste 17 %, sur 10 %, suroeste 5 %,
  oeste 5 %, noroeste 10 %.
- De las 43.418 edificaciones de la capa `edificaciones/edificaciones-google-osm`, 1.600 están en
  pendientes de 15 a 25° y 100 en pendientes de 25 a 35° (medido en el centro de cada edificación).

## Ficha

| | |
|---|---|
| **Fuente** | Modelo de elevación [Copernicus DEM GLO-30](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) (30 m, datos de 2011 a 2015) |
| **Licencia** | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), porque se recorta con el límite municipal de [OpenStreetMap](https://www.openstreetmap.org/relation/3324562). Lleva además el aviso obligatorio de Copernicus (abajo). |
| **Cómo citarlo** | © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright Relieve: JuninData (2026), produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. |
| **Sistema de referencia** | EPSG:4326 (WGS 84). Los rásters usan una grilla de 1 segundo de arco (unos 30 m). Para medir, reproyecta a EPSG:2201 (REGVEN / UTM 18N). |
| **Archivos** | `junin_pendientes.geojson`, `junin_pendientes.gpkg` (capa `pendientes`), `junin_elevacion_m.tif`, `junin_pendiente_grados.tif`, `junin_orientacion_grados.tif` |

## Columnas de la capa de polígonos

| Columna | Qué significa |
|---|---|
| `clase` | 1 plana a suave, 2 moderada, 3 fuerte, 4 muy fuerte, 5 escarpada |
| `rango` | Nombre de la clase y su rango en grados |
| `pendiente_media_grados` | Pendiente media dentro del polígono |
| `area_ha` | Área en hectáreas, medida en EPSG:2201 |
| `fuente`, `licencia` | Origen y licencia del dato |

Los rásters guardan números enteros para ocupar poco: el de pendiente trae un factor de escala de 0,1 que
QGIS y GDAL aplican solos al leerlo. Si tu programa no lo aplica, divide el valor entre 10.

## Cómo se obtuvo

Con el script [`scripts/generar_relieve_copernicus_dem.py`](../../../scripts/generar_relieve_copernicus_dem.py),
que produce también las curvas de nivel (`relieve/curvas-nivel-copernicus-dem-osm`):

```powershell
pip install -r requirements.txt
python scripts/generar_relieve_copernicus_dem.py
```

1. Lee del DEM de Copernicus la zona de Junín y la pasa a una grilla de 30 m en UTM 18N, donde las distancias
   están en metros.
2. Calcula pendiente y orientación con el método de Horn (el mismo de QGIS y GDAL), que compara cada celda
   con sus ocho vecinas.
3. Clasifica la pendiente, une las manchas de menos de 1 hectárea a la clase vecina y las convierte en
   polígonos recortados con el límite municipal de OpenStreetMap (`limites/municipio-osm`).
4. Pasa los rásters a EPSG:4326 y los recorta al municipio.

Las clases de pendiente son parámetros al principio del script.

## Limitaciones

- A 30 m de resolución se ven las tendencias del terreno, no un talud, un barranco o un corte de carretera
  concretos: esos quedan suavizados.
- Es un modelo de **superficie**: en bosque denso mide la copa de los árboles y en la ciudad puede incluir
  parte de los edificios, lo que crea pendientes falsas en los bordes de las manzanas.
- Los datos del DEM son de 2011 a 2015.

## Aviso de Copernicus

Este conjunto fue producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space
GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.
The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability
for any use of the Copernicus WorldDEM-30. Quien redistribuya estos datos debe conservar este aviso.
