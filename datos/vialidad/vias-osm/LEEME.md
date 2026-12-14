# Vías de Junín (OpenStreetMap)

## ¿Qué es?

Las calles, carreteras, caminos rurales y senderos del municipio Junín (Táchira, Venezuela), dibujados por la
comunidad de [OpenStreetMap](https://www.openstreetmap.org/), con su nombre cuando lo tienen. Cada vía está
clasificada en categorías fáciles de entender:

| Clase | Qué incluye | Color en el mapa |
|---|---|---|
| troncal | Troncales nacionales | rojo, gruesa |
| principal | Vías principales entre poblaciones | naranja |
| secundaria | Vías que conectan sectores y pueblos | amarillo |
| terciaria | Vías menores entre sectores | amarillo oscuro |
| calle | Calles urbanas y de los caseríos | gris oscuro |
| servicio | Accesos a estacionamientos, fincas o edificios | gris claro |
| camino rural | Caminos de tierra o de uso agrícola | marrón |
| sendero, peatonal, escaleras | Caminos a pie | marrón claro o morado |
| ciclovía | Vías para bicicletas | verde |

## ¿Para qué sirve?

Para ver cómo se conecta el municipio, medir distancias por carretera, estudiar el acceso a escuelas o centros
de salud, o como base para mapear huecos y ciclovías. Algunas vías, sobre todo los caminos rurales, pueden
faltar o estar desactualizadas.

## Ficha

| | |
|---|---|
| **Fuente** | [OpenStreetMap](https://www.openstreetmap.org/), vías con la etiqueta `highway` |
| **Licencia** | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Si publicas una base de datos derivada, debe usar la misma licencia. |
| **Cómo citarlo** | © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright |
| **Sistema de referencia** | EPSG:4326 (WGS 84). Para medir, reproyecta a EPSG:2201 (REGVEN / UTM 18N). |
| **Archivos** | `junin_vias_osm.geojson`, `junin_vias_osm.gpkg` (capa `vias_osm`, con estilo para QGIS) |

## Columnas

| Columna | Qué significa |
|---|---|
| `osm_id` | Identificador de la vía en OpenStreetMap |
| `clase` | Clase de vía (tabla de arriba) |
| `highway` | Etiqueta original de OpenStreetMap |
| `nombre` | Nombre de la vía, si lo tiene |
| `ref` | Código de la vía, si lo tiene |
| `superficie` | Superficie según OSM (`asphalt` = asfalto, `unpaved` = sin pavimentar…), si se conoce |
| `sentido_unico` | Verdadero si es de un solo sentido |
| `puente` | Verdadero si el tramo es un puente |
| `longitud_m` | Longitud del tramo en metros |
| `fecha_descarga` | Día de la descarga |
| `licencia` | Licencia del dato |

## Cómo se obtuvo

Con el script [`scripts/descargar_vias_osm.py`](../../../scripts/descargar_vias_osm.py):

```powershell
pip install -r requirements.txt
python scripts\descargar_vias_osm.py
```

1. Lee el límite municipal de OpenStreetMap (conjunto `limites/municipio-osm`, relación
   [3324562](https://www.openstreetmap.org/relation/3324562)).
2. Parte la caja de Junín en cuadros de 0,05° y pide cada uno a la API de OpenStreetMap
   (`/api/0.6/map`). Si un cuadro tiene demasiados objetos, lo parte en cuatro.
3. Se queda con las vías etiquetadas con `highway`, las agrupa en las clases de arriba y las recorta al
   límite del municipio.

## Estado

Mientras `estado` sea `pendiente` en `datapackage.json`, los archivos todavía no se han descargado y el
validador no los exige. Al correr el script se crean el GeoJSON y el GPKG y el estado pasa a `publicado`.

## Cómo mejorarla

Si una vía falta o está mal, corrígela directamente en [OpenStreetMap](https://www.openstreetmap.org/) y
vuelve a correr el script.
