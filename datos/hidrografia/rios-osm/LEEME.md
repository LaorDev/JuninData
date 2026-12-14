# Ríos y quebradas de Junín (OpenStreetMap)

## ¿Qué es?

Los ríos y quebradas del municipio Junín (Táchira, Venezuela) con sus nombres, dibujados por la comunidad de
[OpenStreetMap](https://www.openstreetmap.org/): el Carapo, el Quinimarí, La Lejía y otros. Incluye también
canales y desagües. Se toma una franja de 200 m alrededor del municipio para no dejar fuera los ríos que
marcan su límite, como el Quinimarí.

## ¿Para qué sirve?

Es la **referencia principal de hidrografía** de este portal: muestra los ríos tal como existen, con su
nombre. Sirve para ubicar los cauces, medir su longitud o ver qué viviendas quedan cerca de ellos.

Algunas quebradas pequeñas todavía no están dibujadas. La capa `hidrografia/cauces-copernicus-dem-osm`
sugiere dónde podrían estar, pero es solo una estimación calculada desde el relieve.

## Cómo se ve

Líneas azules: los ríos más gruesos y oscuros, las quebradas más delgadas, los canales y desagües en azul claro.

## Cifras (descarga del 2026-12-14)

90 tramos y 177 km en total. Los ríos más largos son el Quinimarí (33,5 km), La Lejía (20,8 km) y el
Carapo (18,9 km).

## Ficha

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

1. Lee el límite municipal de OpenStreetMap (conjunto `limites/municipio-osm`, relación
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
