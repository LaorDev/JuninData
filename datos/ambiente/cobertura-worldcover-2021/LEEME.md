# Cobertura del suelo de Junín 2021 (ESA WorldCover, 10 m)

Mapa de cobertura del suelo del municipio Junín (Táchira, Venezuela) en polígonos. Viene del mapa global
ESA WorldCover 2021, que la Agencia Espacial Europea hizo con aprendizaje automático (ML) sobre imágenes
de los satélites Sentinel-1 y Sentinel-2.

| | |
|---|---|
| **Fuente** | [ESA WorldCover 10 m 2021 v200](https://esa-worldcover.org/en) |
| **Licencia** | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es) |
| **Cómo citarlo** | © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium. CC BY 4.0. |
| **Sistema de referencia** | EPSG:4326 (WGS 84). Para medir áreas o distancias, reproyecta a EPSG:2201 (REGVEN / UTM 18N). |
| **Archivos** | `junin_cobertura_worldcover_2021.geojson`, `junin_cobertura_worldcover_2021.gpkg` (capa `cobertura_worldcover_2021`) |

## Resumen por clase

| Código | Clase | Área (km²) | % del municipio |
|---|---|---|---|
| 10 | Bosque (cobertura arbórea) | 193,37 | 65,0 |
| 30 | Herbazal / pastos | 94,06 | 31,6 |
| 50 | Área construida | 9,87 | 3,3 |
| 20 | Arbustal | 0,16 | 0,1 |
| 60 | Suelo desnudo o poca vegetación | 0,06 | < 0,1 |
| 40 | Cultivos | 0,03 | < 0,1 |

## Cómo se obtuvo

Con el script [`scripts/descargar_cobertura_worldcover.py`](../../../scripts/descargar_cobertura_worldcover.py):

```powershell
pip install -r requirements.txt
python scripts/descargar_cobertura_worldcover.py
```

El script lee solo la ventana de Junín del mosaico `N06W075` (no descarga el archivo entero), une las
manchas de menos de 0,5 ha (50 píxeles) a la clase vecina, convierte el raster en polígonos, los recorta al
límite municipal del IGVSB (conjunto `limites/municipio-provita`) y calcula las áreas en EPSG:2201.

## Limitaciones

- Con píxeles de 10 m no aparecen el río Carapo ni las quebradas como agua: son más angostos que un píxel.
  Para los cauces usa el conjunto `hidrografia/cauces-copernicus-dem`.
- El café bajo sombra y otros cultivos con árboles suelen salir como «bosque», y los potreros como
  «herbazal»: por eso «cultivos» casi no aparece. Es una limitación conocida del mapa global en los Andes.
- La exactitud global de WorldCover 2021 es de alrededor del 77 %; en Junín no se ha validado en campo.
- Es una foto de 2021. Para ver cambios recientes se puede usar Dynamic World (también CC BY 4.0).
