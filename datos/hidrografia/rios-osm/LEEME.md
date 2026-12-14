# Ríos y quebradas de Junín (OpenStreetMap)

Ríos, quebradas, canales y desagües del municipio Junín (Táchira, Venezuela) tal como los mapeó la comunidad
de OpenStreetMap, con su nombre cuando lo tienen.

| | |
|---|---|
| **Fuente** | [OpenStreetMap](https://www.openstreetmap.org/), vías con la etiqueta `waterway` = `river`, `stream`, `canal` o `drain` |
| **Licencia** | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| **Cómo citarlo** | © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright |
| **Sistema de referencia** | EPSG:4326 (WGS 84). Para medir, reproyecta a EPSG:2201 (REGVEN / UTM 18N). |
| **Archivos** | `junin_rios_osm.geojson`, `junin_rios_osm.gpkg` (capa `rios_osm`) |

## Cómo se obtuvo

Con el script [`scripts/descargar_rios_osm.py`](../../../scripts/descargar_rios_osm.py):

```powershell
pip install -r requirements.txt
python scripts/descargar_rios_osm.py
```

1. Lee el límite municipal de OpenStreetMap (conjunto `limites/parroquias-osm`, relación
   [3324562](https://www.openstreetmap.org/relation/3324562)).
2. Parte la caja de Junín en cuadros de 0,05° y pide cada uno a la API de OpenStreetMap
   (`/api/0.6/map`). Si un cuadro tiene demasiados objetos, lo parte en cuatro.
3. Se queda con las vías etiquetadas `waterway=river`, `stream`, `canal` o `drain` y las recorta al municipio
   con un margen de 200 m, para incluir los ríos que forman el límite, como el Quinimarí.

Se usa la API de OSM y no Overpass porque Overpass está bloqueado desde algunas conexiones.

## Limitaciones

- Lo que no está mapeado en OpenStreetMap no aparece. Muchas quebradas pequeñas faltan: para ellas sirve
  la capa calculada desde el relieve (`hidrografia/cauces-copernicus-dem-osm`).
- La exactitud depende de quién mapeó cada tramo y con qué imagen.
- Los tramos en el margen de 200 m (`dentro_del_limite = false`) forman el límite o son de municipios vecinos.

## Cómo mejorarla

Si conoces un río o una quebrada que falta o está mal, corrígelo directamente en
[OpenStreetMap](https://www.openstreetmap.org/) y vuelve a correr el script.
