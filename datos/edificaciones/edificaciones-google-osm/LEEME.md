# Edificaciones de Junín detectadas en imágenes de satélite

## ¿Qué es?

Unas 43.400 edificaciones del municipio Junín (Táchira, Venezuela), entre viviendas, edificios, galpones y
otras construcciones, representadas por el contorno de su techo. Las detectó de forma automática un modelo de
inteligencia artificial de Google ([Open Buildings](https://sites.research.google/open-buildings/)) sobre
imágenes de satélite. En este proyecto se revisaron con otras imágenes satelitales para:

- eliminar detecciones que los satélites no confirman (por ejemplo, manchas en medio del bosque);
- quitar objetos muy pequeños, como kioscos, bancas o estatuas;
- unir edificios grandes que aparecían partidos en varias piezas (la iglesia de Rubio salía en 7).

## ¿Para qué sirve?

Para contar construcciones por sector, ver hacia dónde crece la ciudad o identificar cuántas edificaciones
están cerca de ríos y quebradas. Es una aproximación: **no es un catastro**. Algunas edificaciones pueden
faltar (sobre todo bajo árboles) o aparecer unidas con la vecina.

Las geometrías no vienen de OpenStreetMap ni de Google Maps. Solo el límite usado para recortarlas es de
OpenStreetMap, y por eso la capa se publica con la licencia ODbL.

## Ficha

| | |
|---|---|
| **Fuente** | [Google Open Buildings v3](https://sites.research.google/open-buildings/) (inferencia de mayo de 2023), revisada con [Open Buildings 2.5D Temporal](https://sites.research.google/gr/open-buildings/temporal) 2023 y Copernicus Sentinel-2 (2025-2026) |
| **Licencia** | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Se recorta con el límite municipal de [OpenStreetMap](https://www.openstreetmap.org/relation/3324562), así que se publica con ODbL: si publicas una base de datos derivada, también debe ir con ODbL. |
| **Cómo citarlo** | © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright Edificaciones: Google Open Buildings v3 y 2.5D Temporal, revisadas por JuninData. Contains modified Copernicus Sentinel data 2025-2026. https://sites.research.google/open-buildings/ |
| **Sistema de referencia** | EPSG:4326 (WGS 84). Para medir áreas o distancias, reproyecta a EPSG:2201 (REGVEN / UTM 18N). |
| **Archivos** | `junin_edificaciones_google.geojson`, `junin_edificaciones_google.gpkg` (capa `edificaciones_google`) |

## Cifras (descarga del 2026-12-14)

| Paso | Edificaciones |
|---|---|
| Open Buildings v3 dentro de Junín (confianza ≥ 0,65) | 53.209 |
| Después de unir las piezas de edificios grandes | 53.161 |
| Piezas de menos de 20 m² sumadas a un edificio vecino | −3.833 |
| Piezas de menos de 20 m² sueltas, eliminadas | −3.332 |
| Detecciones que los satélites no confirman, eliminadas | −2.578 |
| **Total publicado** | **43.418** |

De ellas, 25.826 tienen verificación `alta` y 17.592 `media`. 3.362 edificaciones se formaron uniendo
varias piezas. Área total de techos: 4,68 km².

## Cómo se obtuvo

Con el script [`scripts/descargar_edificaciones_google.py`](../../../scripts/descargar_edificaciones_google.py):

```powershell
pip install -r requirements.txt
python scripts/descargar_edificaciones_google.py
```

1. **Descarga** el archivo de Open Buildings v3 de la celda S2 `8e67` (unos 125 MB comprimidos) y conserva
   los edificios cuyo centro cae dentro del límite municipal de OpenStreetMap (conjunto `limites/municipio-osm`).
2. **Cruza cada edificio con dos fuentes satelitales independientes:**
   - Open Buildings 2.5D Temporal 2023, otro modelo de Google que, a partir de imágenes Sentinel-2 de 2023,
     estima la probabilidad de que haya un edificio (`presencia_2023`) y su altura (`altura_m`).
   - Una imagen Sentinel-2 sin nubes que arma [`scripts/imagen_sentinel2.py`](../../../scripts/imagen_sentinel2.py)
     con la mediana de 13 fechas de la época seca de 2025 y 2026. De ella sale el NDVI (`ndvi`).
3. **Une las piezas de edificios grandes.** Open Buildings a veces parte un techo grande en varios polígonos
   (la iglesia de Rubio salía en 7). Las piezas que se tocan y miden 9 m o más de alto se unen en una sola.
   El 99 % de las edificaciones de Junín mide menos de 8 m, así que las casas pegadas de una cuadra no se unen.
4. **Quita lo muy pequeño.** Las piezas de menos de 20 m² que tocan otro edificio se le suman (suelen ser
   aleros o partes del mismo techo). Las que están solas se eliminan: bancas, estatuas, kioscos o ruido.
5. **Descarta lo que los satélites no confirman:** detecciones con confianza menor de 0,75 donde el modelo de
   2023 no ve edificio (`presencia_2023` < 0,2), o que están en vegetación densa (NDVI > 0,65) sin presencia
   en 2023.

Los umbrales están al principio del script (`AREA_MINIMA_M2`, `ALTURA_EDIFICIO_GRANDE_M`, etc.) para que
cualquiera pueda cambiarlos y volver a generar la capa.

## Limitaciones

- Sigue siendo una detección automática, no un catastro. Edificios bajos partidos en varias piezas (escuelas,
  galpones de una planta) no se unen, porque con imágenes de 10 m no se pueden distinguir de casas pegadas.
- Los edificios que faltan bajo árboles o nubes no se pueden recuperar con estas fuentes.
- `altura_m` viene de un modelo de unos 4 m de resolución: sirve para separar casas de edificios altos, no
  para medir pisos exactos.
- Las imágenes que usó Google son anteriores a 2023. Lo construido después no aparece.
- En edificios unidos, `plus_code` es el de una de sus piezas y `confianza` la mayor de ellas.

## Ideas para usarla

- Contar viviendas por centro poblado o por sector.
- Cruzarla con los cauces (`hidrografia/cauces-copernicus-dem-osm` o `hidrografia/rios-osm`) para ver cuántas edificaciones están cerca
  del río Carapo y de las quebradas.
- Comparar con lo que hay en OpenStreetMap para saber qué falta por mapear.
