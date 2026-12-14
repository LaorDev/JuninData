# Cobertura del suelo de Junín 2021 (ESA WorldCover, 10 m)

Mapa de cobertura del suelo del municipio Junín (Táchira, Venezuela) en polígonos. Viene del mapa global
ESA WorldCover 2021, que la Agencia Espacial Europea hizo con aprendizaje automático (ML) sobre imágenes
de los satélites Sentinel-1 y Sentinel-2.

| | |
|---|---|
| **Fuente** | [ESA WorldCover 10 m 2021 v200](https://esa-worldcover.org/en) |
| **Licencia** | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Se recorta con el límite municipal de [OpenStreetMap](https://www.openstreetmap.org/relation/3324562), así que se publica con ODbL: si publicas una base de datos derivada, también debe ir con ODbL. |
| **Licencia de la fuente** | WorldCover es [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es), que permite publicar la adaptación con otra licencia si se conserva su atribución. |
| **Cómo citarlo** | © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium. |
| **Sistema de referencia** | EPSG:4326 (WGS 84). Para medir áreas o distancias, reproyecta a EPSG:2201 (REGVEN / UTM 18N). |
| **Archivos** | `junin_cobertura_worldcover_2021.geojson`, `junin_cobertura_worldcover_2021.gpkg` (capa `cobertura_worldcover_2021`) |

## Resumen por clase

| Código | Clase | Área (km²) | % del municipio |
|---|---|---|---|
| 10 | Bosque (cobertura arbórea) | 202,17 | 65,5 |
| 30 | Herbazal / pastos | 96,46 | 31,2 |
| 50 | Área construida | 9,88 | 3,2 |
| 20 | Arbustal | 0,16 | 0,1 |
| 60 | Suelo desnudo o poca vegetación | 0,07 | < 0,1 |
| 40 | Cultivos | 0,03 | < 0,1 |

## Cómo se obtuvo

Con el script [`scripts/descargar_cobertura_worldcover.py`](../../../scripts/descargar_cobertura_worldcover.py):

```powershell
pip install -r requirements.txt
python scripts/descargar_cobertura_worldcover.py
```

El script lee solo la ventana de Junín del mosaico `N06W075` (no descarga el archivo entero), une las
manchas de menos de 0,5 ha (50 píxeles) a la clase vecina, convierte el raster en polígonos, los recorta al
límite municipal de OpenStreetMap (conjunto `limites/parroquias-osm`) y calcula las áreas en EPSG:2201.

## Limitaciones

- Con píxeles de 10 m no aparecen el río Carapo ni las quebradas como agua: son más angostos que un píxel.
  Para los cauces usa el conjunto `hidrografia/rios-osm` o `hidrografia/cauces-copernicus-dem-osm`.
- El café bajo sombra y otros cultivos con árboles suelen salir como «bosque», y los potreros como
  «herbazal»: por eso «cultivos» casi no aparece. Es una limitación conocida del mapa global en los Andes.
- La exactitud global de WorldCover 2021 es de alrededor del 77 %; en Junín no se ha validado en campo.
- Es una foto de 2021. Para ver cambios recientes se puede usar Dynamic World (también CC BY 4.0).
