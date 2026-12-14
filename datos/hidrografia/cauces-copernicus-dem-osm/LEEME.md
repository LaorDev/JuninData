# Cauces de Junín calculados desde el relieve y ajustados con Sentinel-2

Red estimada de ríos y quebradas del municipio Junín (Táchira, Venezuela). Sale del relieve (Copernicus DEM)
y, en la ciudad, se ajusta con lo que se ve desde el satélite para que los ríos sigan su cauce actual.
Sirve como base para estudiar el riesgo de inundación, por ejemplo cruzándola con las edificaciones.

| | |
|---|---|
| **Fuente** | Modelo digital de elevación [Copernicus DEM GLO-30](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) (30 m, datos de 2011 a 2015), imagen Copernicus Sentinel-2 sin nubes (2025-2026) y edificaciones de Google Open Buildings v3 |
| **Licencia** | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), porque se recorta con el límite municipal de [OpenStreetMap](https://www.openstreetmap.org/relation/3324562). Lleva además el aviso obligatorio de Copernicus (abajo). |
| **Cómo citarlo** | © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright Cauces: JuninData (2026), produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. Contains modified Copernicus Sentinel data 2025-2026. Edificaciones de apoyo: Google Open Buildings v3. |
| **Sistema de referencia** | EPSG:4326 (WGS 84). Para medir, reproyecta a EPSG:2201 (REGVEN / UTM 18N). |
| **Archivos** | `junin_cauces_copernicus_dem.geojson`, `junin_cauces_copernicus_dem.gpkg` (capa `cauces_copernicus_dem`) |

## Cifras

| Orden de Strahler | Dentro del límite (km) | Margen de 200 m (km) |
|---|---|---|
| 1 (quebradas de cabecera) | 145,5 | — |
| 2 | 99,1 | — |
| 3 | 39,4 | 6,5 |
| 4 (ríos principales) | 22,8 | 16,1 |
| **Total** | **306,8** | **22,7** |

1.907 edificaciones están a menos de 50 m de un cauce de orden 3 o 4.

Para los ríos tal como están mapeados por la comunidad, con nombre, usa el conjunto `hidrografia/rios-osm`.
Esta capa sirve para estudiar el relieve: área drenada, orden de los cauces y quebradas que no están en OSM.

## Cómo se obtuvo

Con el script [`scripts/generar_cauces_copernicus_dem.py`](../../../scripts/generar_cauces_copernicus_dem.py):

```powershell
pip install -r requirements.txt
python scripts/generar_cauces_copernicus_dem.py
```

1. **Relieve.** Lee el mosaico `N07 W073` del Copernicus DEM con un margen de 5 km alrededor de Junín (para
   contar el agua que llega desde fuera) y lo pasa a una grilla de 10 m en UTM 18N, la misma de Sentinel-2.
2. **Ajuste con satélite en la ciudad.** Con la imagen Sentinel-2 sin nubes que arma
   [`scripts/imagen_sentinel2.py`](../../../scripts/imagen_sentinel2.py) y la capa de edificaciones:
   - las manzanas construidas (más de 20 % de techos en 50 m a la redonda) se suben 3 m, porque el agua no
     corre por encima de las casas;
   - los corredores de vegetación de ribera dentro de la ciudad (NDVI de 0,5 o más, sin techos) se bajan 3 m,
     porque ahí suele estar el río.

   Fuera de la ciudad el DEM se usa tal cual: en la montaña es confiable y, bajo el bosque, el satélite no ve el agua.
3. **Hidrología.** Rellena hoyos y zonas planas (librería [pysheds](https://github.com/mdbartos/pysheds)),
   calcula la dirección del flujo (método D8) y la acumulación, toma como cauce toda celda que drena más de
   0,5 km² y calcula el orden de Strahler.
4. **Revisión contra la imagen.** Se eliminan las quebradas pequeñas (orden 1 y 2) que corren más de la mitad
   de su recorrido sobre manzanas construidas sin vegetación de ribera: no existen o van entubadas. En esta
   versión se eliminaron 4 tramos (3,6 km), entre ellos uno que atravesaba el centro de Rubio.
5. **Recorte con margen.** La red se recorta con el límite municipal de OpenStreetMap (conjunto
   `limites/parroquias-osm`) más un margen de 200 m, para no perder los ríos que marcan el límite. En ese margen solo se conservan los ríos de orden 3 o más, como el
   Quinimarí. La columna `dentro_del_limite` dice qué tramos están fuera del límite.

Los parámetros están al principio del script para que cualquiera pueda cambiarlos y volver a generar la capa.

## Limitaciones

- Es una **estimación**, no el cauce medido en campo. El DEM es de 30 m: en zonas planas el trazado puede
  desviarse decenas de metros. El ajuste urbano solo funciona donde el río tiene vegetación en sus orillas;
  un río canalizado y sin árboles puede quedar desviado.
- Los tramos en el margen de 200 m pertenecen al límite o a municipios vecinos.
- Las quebradas de orden 1 pueden ser cauces que solo llevan agua cuando llueve.
- El DEM es un modelo de superficie: en bosque denso mide la copa de los árboles, no el suelo.
- No trae nombres de ríos ni quebradas. Los nombres están en `hidrografia/rios-osm`.

## Aviso de Copernicus

Este conjunto fue producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space
GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.
The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability
for any use of the Copernicus WorldDEM-30. Contains modified Copernicus Sentinel data 2025-2026.
Quien redistribuya estos datos debe conservar este aviso.
