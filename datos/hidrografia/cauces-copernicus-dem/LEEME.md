# Cauces de Junín calculados desde el relieve (Copernicus DEM, 30 m)

Red estimada de ríos y quebradas del municipio Junín (Táchira, Venezuela), calculada a partir del relieve.
Sirve como base para estudiar el riesgo de inundación: por ejemplo, cruzándola con las edificaciones.

| | |
|---|---|
| **Fuente** | Modelo digital de elevación [Copernicus DEM GLO-30](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) (30 m, datos de 2011 a 2015) |
| **Licencia** | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es), con el aviso obligatorio de Copernicus (abajo) |
| **Cómo citarlo** | Cauces: JuninData (2026), CC BY 4.0, produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. |
| **Sistema de referencia** | EPSG:4326 (WGS 84). Para medir, reproyecta a EPSG:2201 (REGVEN / UTM 18N). |
| **Archivos** | `junin_cauces_copernicus_dem.geojson`, `junin_cauces_copernicus_dem.gpkg` (capa `cauces_copernicus_dem`) |

## Cifras

| Orden de Strahler | Longitud en Junín (km) |
|---|---|
| 1 (quebradas de cabecera) | 149,3 |
| 2 | 82,7 |
| 3 | 45,0 |
| 4 (cauces principales) | 20,8 |
| **Total** | **297,8** |

## Cómo se obtuvo

Con el script [`scripts/generar_cauces_copernicus_dem.py`](../../../scripts/generar_cauces_copernicus_dem.py):

```powershell
pip install -r requirements.txt
python scripts/generar_cauces_copernicus_dem.py
```

1. Lee del mosaico `N07 W073` del Copernicus DEM la zona de Junín, con un margen de 0,1° (unos 11 km) para
   contar el agua que llega desde fuera del municipio.
2. Rellena hoyos y zonas planas del DEM (librería [pysheds](https://github.com/mdbartos/pysheds)).
3. Calcula la dirección del flujo (método D8) y la acumulación de flujo.
4. Toma como cauce toda celda que drena más de 0,5 km² y calcula el orden de Strahler.
5. Recorta la red al límite municipal del IGVSB y mide cada tramo en EPSG:2201.

No usa aprendizaje automático: es un análisis hidrológico clásico, que se puede repetir y explicar paso a paso.

## Limitaciones

- Es una **estimación** a partir del relieve, no el cauce medido en campo. En zonas planas o urbanas (por
  ejemplo, el centro de Rubio) el trazado puede desviarse decenas de metros del cauce real, porque el DEM
  de 30 m no ve canalizaciones, puentes ni calles.
- Las quebradas de orden 1 pueden ser cauces que solo llevan agua cuando llueve.
- El DEM es un modelo de superficie: en bosque denso mide la copa de los árboles, no el suelo.
- No trae nombres de ríos ni quebradas. Se pueden agregar a mano comparando con mapas del IGVSB.

## Aviso de Copernicus

Este conjunto fue producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space
GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.
The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability
for any use of the Copernicus WorldDEM-30. Quien redistribuya estos datos debe conservar este aviso.
