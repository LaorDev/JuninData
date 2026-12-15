# Curvas de nivel cada 20 m

## ¿Qué es?

Las curvas de nivel del municipio Junín (Táchira, Venezuela): líneas que unen los puntos que están a la misma
altura sobre el nivel del mar. Hay una curva cada **20 m** de altura y, cada **100 m**, una curva **maestra**
que se dibuja más gruesa. Se calcularon con el modelo de elevación
[Copernicus DEM GLO-30](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM),
de 30 m de resolución.

## ¿Para qué sirve?

- Para leer la forma del terreno: donde las curvas están juntas, la ladera es empinada; donde están
  separadas, el terreno es suave.
- Para ubicar cerros, filas y valles, y como fondo de otros mapas.
- Para estudios escolares de relieve y perfiles topográficos.

No sustituye un levantamiento topográfico: para una obra o un terreno concreto hace falta medir en campo.

## Cómo se ve

Líneas marrones; las maestras (cada 100 m), más gruesas. Pulsa una curva en el mapa para ver su altura.

## Cifras

538 tramos de curva, unos 5.080 km en total, desde 640 m (valle del río Carapo, al norte) hasta 3.440 m
(montañas del sur, en la parroquia Quinimarí). El punto más bajo del modelo dentro del municipio está a
629 m y el más alto a 3.463 m.

## Ficha

| | |
|---|---|
| **Fuente** | Modelo de elevación [Copernicus DEM GLO-30](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) (30 m, datos de 2011 a 2015) |
| **Licencia** | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), porque se recorta con el límite municipal de [OpenStreetMap](https://www.openstreetmap.org/relation/3324562). Lleva además el aviso obligatorio de Copernicus (abajo). |
| **Cómo citarlo** | © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright Relieve: JuninData (2026), produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. |
| **Sistema de referencia** | EPSG:4326 (WGS 84). Para medir, reproyecta a EPSG:2201 (REGVEN / UTM 18N). |
| **Archivos** | `junin_curvas_nivel.geojson`, `junin_curvas_nivel.gpkg` (capa `curvas_nivel`) |

## Columnas

| Columna | Qué significa |
|---|---|
| `elevacion_m` | Altura de la curva sobre el nivel del mar, en metros |
| `tipo` | `maestra` (cada 100 m) o `intermedia` |
| `longitud_m` | Longitud del tramo, medida en EPSG:2201 |
| `fuente`, `licencia` | Origen y licencia del dato |

## Cómo se obtuvo

Con el script [`scripts/generar_relieve_copernicus_dem.py`](../../../scripts/generar_relieve_copernicus_dem.py),
que produce también el conjunto `relieve/pendientes-copernicus-dem-osm`:

```powershell
pip install -r requirements.txt
python scripts/generar_relieve_copernicus_dem.py
```

1. Lee del DEM de Copernicus la zona de Junín (solo la parte necesaria del archivo) y la pasa a una grilla de
   30 m en UTM 18N.
2. Suaviza un poco el relieve (filtro gaussiano de una celda) para que las curvas no salgan dentadas por el
   ruido del modelo.
3. Traza las curvas cada 20 m (librería [contourpy](https://contourpy.readthedocs.io/)), quita los vértices
   sobrantes (tolerancia de 5 m) y las recorta con el límite municipal de OpenStreetMap (`limites/municipio-osm`).

La equidistancia, la curva maestra y el suavizado son parámetros al principio del script.

## Limitaciones

- El DEM tiene 30 m de resolución y un error de altura típico de unos pocos metros: una curva puede estar
  desplazada decenas de metros en planta, sobre todo en laderas suaves.
- Es un modelo de **superficie**: en bosque denso mide la copa de los árboles y en la ciudad puede incluir
  parte de los edificios.
- Los datos del DEM son de 2011 a 2015: no reflejan movimientos de tierra posteriores.

## Aviso de Copernicus

Este conjunto fue producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space
GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.
The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability
for any use of the Copernicus WorldDEM-30. Quien redistribuya estos datos debe conservar este aviso.
