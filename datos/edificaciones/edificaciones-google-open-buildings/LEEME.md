# Edificaciones de Junín detectadas con ML (Google Open Buildings v3)

52.569 polígonos de edificaciones del municipio Junín (Táchira, Venezuela), dibujados por un modelo de
aprendizaje automático (ML) a partir de imágenes de satélite. Es la primera capa del portal hecha con ML
y no depende de OpenStreetMap ni de Google Maps.

| | |
|---|---|
| **Fuente** | [Google Open Buildings v3](https://sites.research.google/open-buildings/) (Google Research, inferencia de mayo de 2023) |
| **Licencia** | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es). Google también la ofrece con ODbL; aquí se usa CC BY 4.0. |
| **Cómo citarlo** | Edificaciones: Google Open Buildings v3 (Sirko et al., 2021), CC BY 4.0. https://sites.research.google/open-buildings/ |
| **Sistema de referencia** | EPSG:4326 (WGS 84). Para medir áreas o distancias, reproyecta a EPSG:2201 (REGVEN / UTM 18N). |
| **Archivos** | `junin_edificaciones_google.geojson`, `junin_edificaciones_google.gpkg` (capa `edificaciones_google`) |

## Cifras (descarga del 2026-12-14)

| Confianza mínima | Edificaciones |
|---|---|
| 0,65 (todas) | 52.569 |
| 0,70 | 44.490 |
| 0,75 | 35.374 |
| 0,80 | 24.596 |

Área total de techos: 4,80 km².

## Cómo se obtuvo

Con el script [`scripts/descargar_edificaciones_google.py`](../../../scripts/descargar_edificaciones_google.py):

```powershell
pip install -r requirements.txt
python scripts/descargar_edificaciones_google.py
```

El script descarga el archivo de Open Buildings de la celda S2 `8e67` (unos 125 MB comprimidos), conserva
los edificios con confianza de 0,65 o más cuyo centro cae dentro del límite municipal del IGVSB
(conjunto `limites/municipio-provita`) y calcula el área en EPSG:2201.

## Limitaciones

- Es una detección automática, no un catastro: hay techos contiguos unidos en un solo polígono, edificios
  que faltan (bajo árboles, nubes o en imágenes viejas) y algunas detecciones falsas (rocas, invernaderos).
- Las imágenes de satélite que usó Google son de distintas fechas, anteriores a 2023. Lo construido
  después no aparece.
- Para análisis que necesiten pocos errores, filtra con `confianza >= 0.75`.
- No trae nombres, usos ni número de pisos.

## Ideas para usarla

- Contar viviendas por centro poblado o por sector.
- Cruzarla con los cauces (`hidrografia/cauces-copernicus-dem`) para ver cuántas edificaciones están cerca
  del río Carapo y de las quebradas.
- Compararla con lo que hay en OpenStreetMap para saber qué falta por mapear.
