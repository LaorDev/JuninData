# Parroquias del municipio Junín (OpenStreetMap)

## ¿Qué es?

Las cuatro parroquias del municipio Junín (Táchira, Venezuela) y el contorno del municipio, dibujados en
OpenStreetMap a partir de información del Instituto Nacional de Estadística (INE) y del Instituto Geográfico
de Venezuela Simón Bolívar (IGVSB). Ningún organismo publica las parroquias como capa abierta, así que esta
es hoy la mejor fuente disponible.

| Parroquia | Código INE | Relación OSM |
|---|---|---|
| Rubio | 201401 | [3406490](https://www.openstreetmap.org/relation/3406490) |
| La Petrólea | 201402 | [3450155](https://www.openstreetmap.org/relation/3450155) |
| Quinimarí | 201403 | [3450156](https://www.openstreetmap.org/relation/3450156) |
| Bramón | 201404 | [3450154](https://www.openstreetmap.org/relation/3450154) |

## ¿Para qué sirve?

Para saber en qué parroquia queda un lugar, y para sumar o comparar otros datos (edificaciones, población,
bosque) por parroquia. Si solo necesitas el contorno del municipio, usa el conjunto `limites/municipio-osm`.

Es una referencia de consulta: **no sustituye a los límites legales oficiales**.

## Ficha

| | |
|---|---|
| **Fuente** | [OpenStreetMap](https://www.openstreetmap.org/copyright). En OSM la fuente declarada es el INE (2014) y el IGVSB. La fecha de descarga queda en la columna `osm_fecha` y en el historial de Git. |
| **Licencia** | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Si publicas una base de datos derivada, debe usar la misma licencia. |
| **Cómo citarlo** | © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright |
| **Sistema de referencia** | EPSG:4326 (WGS 84) |
| **Archivos** | `junin_parroquias_osm.geojson`, `junin_parroquias_osm.gpkg` (capa `parroquias`) |

## Cómo se obtiene

Con el script `scripts/descargar_parroquias_osm.py`, que usa la API de OpenStreetMap:

```powershell
python scripts\descargar_parroquias_osm.py
```

También se puede lanzar desde GitHub: pestaña **Actions** > **Actualizar parroquias desde OSM** >
**Run workflow**. La acción descarga los datos y abre un pull request con los cambios.

## Estado

Mientras `estado` sea `pendiente` en `datapackage.json`, los archivos todavía no se han
descargado y el validador no los exige. Al ejecutar el script con las librerías de
`requirements.txt` instaladas, se crean el GeoJSON y el GPKG y el estado pasa a `publicado`.
