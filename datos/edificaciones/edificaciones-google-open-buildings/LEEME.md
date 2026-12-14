# Edificaciones de Junín detectadas con ML y verificadas con satélite (Google Open Buildings)

43.332 polígonos de edificaciones del municipio Junín (Táchira, Venezuela). Un modelo de aprendizaje
automático (ML) de Google los dibujó sobre imágenes de satélite y aquí se revisaron contra otras dos fuentes
satelitales para quitar errores. No dependen de OpenStreetMap ni de Google Maps.

| | |
|---|---|
| **Fuente** | [Google Open Buildings v3](https://sites.research.google/open-buildings/) (inferencia de mayo de 2023), revisada con [Open Buildings 2.5D Temporal](https://sites.research.google/gr/open-buildings/temporal) 2023 y Copernicus Sentinel-2 (2025-2026) |
| **Licencia** | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es). Google también la ofrece con ODbL; aquí se usa CC BY 4.0. |
| **Cómo citarlo** | Edificaciones: Google Open Buildings v3 y 2.5D Temporal (CC BY 4.0), revisadas por JuninData. Contains modified Copernicus Sentinel data 2025-2026. https://sites.research.google/open-buildings/ |
| **Sistema de referencia** | EPSG:4326 (WGS 84). Para medir áreas o distancias, reproyecta a EPSG:2201 (REGVEN / UTM 18N). |
| **Archivos** | `junin_edificaciones_google.geojson`, `junin_edificaciones_google.gpkg` (capa `edificaciones_google`) |

## Cifras (descarga del 2026-12-14)

| Paso | Edificaciones |
|---|---|
| Open Buildings v3 dentro de Junín (confianza ≥ 0,65) | 52.569 |
| Después de unir las piezas de edificios grandes | 52.509 |
| Piezas de menos de 20 m² sumadas a un edificio vecino | −3.778 |
| Piezas de menos de 20 m² sueltas, eliminadas | −3.235 |
| Detecciones que los satélites no confirman, eliminadas | −2.163 |
| **Total publicado** | **43.332** |

De ellas, 26.400 tienen verificación `alta` y 16.932 `media`. 3.374 edificaciones se formaron uniendo
varias piezas. Área total de techos: 4,66 km².

## Cómo se obtuvo

Con el script [`scripts/descargar_edificaciones_google.py`](../../../scripts/descargar_edificaciones_google.py):

```powershell
pip install -r requirements.txt
python scripts/descargar_edificaciones_google.py
```

1. **Descarga** el archivo de Open Buildings v3 de la celda S2 `8e67` (unos 125 MB comprimidos) y conserva
   los edificios cuyo centro cae dentro del límite municipal del IGVSB (conjunto `limites/municipio-provita`).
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
- Cruzarla con los cauces (`hidrografia/cauces-copernicus-dem`) para ver cuántas edificaciones están cerca
  del río Carapo y de las quebradas.
- Comparar con lo que hay en OpenStreetMap para saber qué falta por mapear.
