# Límite del municipio Junín (OpenStreetMap)

## ¿Qué es?

El contorno del municipio Junín, en el estado Táchira (Venezuela), tal como está dibujado en
[OpenStreetMap](https://www.openstreetmap.org/relation/3324562), el mapa libre que construye la comunidad.
Abarca unos **308 km²** y comprende las parroquias Rubio, La Petrólea, Quinimarí y Bramón.

## ¿Para qué sirve?

- Es el límite que usa este portal para recortar todas las demás capas (edificaciones, cobertura del suelo,
  ríos y quebradas), de modo que todas cubran exactamente el mismo territorio.
- Sirve como fondo de referencia en cualquier mapa del municipio.

Es una referencia de consulta: **no sustituye al límite legal oficial**. En OpenStreetMap, la fuente declarada
del límite es el INE (2014) y el Instituto Geográfico de Venezuela Simón Bolívar (IGVSB). Se prefirió al
límite del Geoportal Provita (IGVSB, 2021), que en la revisión resultó menos exacto en el terreno.

## Ficha

| | |
|---|---|
| **Fuente** | OpenStreetMap, relación [3324562](https://www.openstreetmap.org/relation/3324562) |
| **Licencia** | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Si publicas una base de datos derivada, debe usar la misma licencia. |
| **Cómo citarlo** | © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright |
| **Sistema de referencia** | EPSG:4326 (WGS 84). Para medir áreas o distancias, reproyecta a EPSG:2201 (REGVEN / UTM 18N). |
| **Archivos** | `junin_municipio_osm.geojson`, `junin_municipio_osm.gpkg` (capa `municipio`) |
| **Cómo se ve** | Línea gris oscuro, sin relleno. El GeoPackage trae el estilo: QGIS lo aplica al abrirlo. |

## Columnas

| Columna | Qué significa |
|---|---|
| `nombre` | Nombre del municipio |
| `nivel` | Siempre `municipio` |
| `admin_level` | Nivel administrativo en OpenStreetMap (6 = municipio) |
| `ubigeo` | Código del INE (201400) |
| `area_km2_aprox` | Área aproximada en km² |
| `osm_id`, `osm_version`, `osm_fecha` | Identificador, versión y fecha de la última edición en OpenStreetMap |
| `fuente_nombre` | Fuente declarada en OpenStreetMap |
| `licencia` | Licencia del dato |
| `fecha_descarga` | Día en que se descargó |

## Cómo se obtiene

Lo genera el mismo script de las parroquias, que descarga las relaciones de OpenStreetMap y guarda el
municipio en este conjunto:

```powershell
python scripts\descargar_parroquias_osm.py
```

También se puede lanzar desde GitHub: pestaña **Actions** > **Actualizar parroquias desde OSM** >
**Run workflow**.

## Cómo mejorarlo

Si el límite está mal en algún tramo, la corrección se hace en OpenStreetMap (con fuentes que lo respalden)
y luego se vuelve a correr el script.
