# Instrucciones para agentes de IA

Este archivo es para asistentes de programación (Claude, Copilot, Codex, Cursor y otros) que trabajen en
este repositorio. Las personas pueden leerlo también: resume las reglas del proyecto.

## Proyecto

Repositorio de datos geoespaciales abiertos del municipio Junín (Táchira, Venezuela), pensado para
estudiantes y la comunidad. Estructura, formatos y automatizaciones: ver [README.md](README.md) y
[CONTRIBUIR.md](CONTRIBUIR.md).

## Idioma

**Escribe todo en español**: documentación, LEEME, metadatos, mensajes de los scripts, comentarios,
mensajes de commit y descripciones de pull requests. El objetivo es que los datos sean accesibles para la
gente de Junín sin necesidad de saber otro idioma.

## Regla obligatoria: citar OpenStreetMap (ODbL)

Todo lo que venga de OpenStreetMap, directamente o derivado (descargas de la API u Overpass, extractos,
geometrías recortadas, unidas o simplificadas, conteos, centroides, capas calculadas a partir de OSM),
se rige por la [Open Database License 1.0 (ODbL)](https://opendatacommons.org/licenses/odbl/1-0/). Siempre:

1. **Licencia:** en `datapackage.json`, `licenses` debe ser `ODbL-1.0`:
   ```json
   {"name": "ODbL-1.0", "title": "Open Database License 1.0", "path": "https://opendatacommons.org/licenses/odbl/1-0/"}
   ```
2. **Atribución:** el campo `atribucion` debe decir exactamente
   `© colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright`
3. **Fuente:** en `sources`, enlaza los objetos de OSM usados (relaciones, vías o la consulta), por ejemplo
   `https://www.openstreetmap.org/relation/3324562`, y anota la fecha de descarga.
4. **LEEME.md:** incluye la licencia ODbL, el texto de «Cómo citarlo» y cómo se obtuvieron los datos
   (script o consulta), para que cualquiera pueda repetirlo.
5. **Dentro de los datos:** cuando el formato lo permita, añade una columna `licencia` con
   `ODbL 1.0, © colaboradores de OpenStreetMap`.
6. **Separación:** lo derivado de OSM va en su propia carpeta, con sufijo `-osm` en el nombre
   (por ejemplo `datos/vialidad/vias-osm/`). No mezcles en un mismo archivo datos de OSM con datos de otra
   licencia: una base de datos derivada de OSM que se publique debe seguir bajo ODbL.
7. **Mapas y sitio web:** todo mapa con teselas o datos de OSM muestra
   «© colaboradores de OpenStreetMap» con enlace a https://www.openstreetmap.org/copyright.
8. **Scripts:** los scripts que descargan de OSM dicen en su encabezado la licencia y la atribución.

`scripts/validar.py` rechaza conjuntos que citen OpenStreetMap como fuente sin licencia ODbL-1.0 o sin
la atribución correcta. No desactives ni rebajes esa comprobación.

## Otras reglas de datos

- Publica en **EPSG:4326** (GeoJSON y GeoPackage). Para medir, EPSG:2201 (REGVEN / UTM 18N).
- Cada conjunto vive en `datos/<tema>/<conjunto>/` con `datapackage.json` y `LEEME.md`
  (plantillas en `plantillas/conjunto/`).
- No subas Shapefile, ZIP ni archivos de más de 50 MB a Git (ver CONTRIBUIR.md).
- Cada fuente conserva su licencia (ver [LICENCIAS.md](LICENCIAS.md)). **No copies datos de Google Maps
  ni de Google Earth**: sus términos prohíben guardarlos y redistribuirlos.
- Antes de proponer cambios, ejecuta `python scripts/validar.py` y deja que pase sin errores.

## Código

El código (scripts y sitio) está bajo licencia [MIT](LICENSE). Mantén los scripts simples y comentados en
español: los leerán estudiantes que están aprendiendo.
