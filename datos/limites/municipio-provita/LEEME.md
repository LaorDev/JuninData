# Límite del municipio Junín (IGVSB, vía Provita)

Polígono del límite del municipio Junín (Táchira, Venezuela).

| | |
|---|---|
| **Fuente** | Instituto Geográfico de Venezuela Simón Bolívar (IGVSB, 2021), publicado en el [Geoportal Provita](https://geoportal.provita.org.ve/) |
| **Licencia** | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es) |
| **Cómo citarlo** | Límite municipal: IGVSB (2021), vía Geoportal Provita, CC BY 4.0. |
| **Sistema de referencia** | EPSG:4326 (WGS 84). Para medir áreas o distancias, reproyecta a EPSG:2201 (REGVEN / UTM 18N). |
| **Archivos** | `junin_municipio_provita.geojson`, `junin_municipio_provita.gpkg` (capa `municipio_junin`) |

## Cómo se obtuvo

Se descargó la capa `Limites_municipales_de_venezuela_IGVSB_WGS84` del Geoportal Provita
y se filtró el municipio con `cod_estado = 20` y `cod_municipio = 14`.

## Limitaciones

- El área es de 297,6 km² en EPSG:2201. El límite de OpenStreetMap (conjunto
  `limites/parroquias-osm`) da unos 308 km². Todavía no se ha estudiado de dónde viene
  la diferencia: es un buen ejercicio para comparar en QGIS.
- No incluye parroquias.
- Provita publica la capa con CC BY 4.0; conviene confirmar las condiciones del IGVSB.
