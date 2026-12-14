# Licencias de los datos

Este repositorio reúne datos de varias fuentes. **Cada conjunto conserva la licencia de su fuente**,
indicada en su `LEEME.md` y en el campo `licenses` de su `datapackage.json`.

| Licencia | Conjuntos | Qué permite | Qué exige |
|---|---|---|---|
| [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es) | Datos de Provita (IGVSB, INE) | Usar, modificar y redistribuir, también con fines comerciales | Citar la fuente («Cómo citarlo» en cada LEEME) |
| [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) | Datos de OpenStreetMap y capas recortadas con el límite municipal de OSM (edificaciones de Google Open Buildings, cobertura ESA WorldCover, cauces, relieve y zonas inundables del Copernicus DEM, clima por parroquia de CHIRPS y ERA5-Land) | Usar, modificar y redistribuir | Citar «© colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright» y, si publicas una base de datos derivada, publicarla también con ODbL |

### Copernicus (Sentinel y DEM)

Los datos de Copernicus son gratuitos y se pueden redistribuir y modificar, pero cada conjunto derivado
debe llevar el aviso de su fuente:

- Sentinel-1 y Sentinel-2: «Contains modified Copernicus Sentinel data [año]».
- Copernicus DEM GLO-30: «produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence
  and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved»,
  más la exención de responsabilidad que trae el LEEME de `hidrografia/cauces-copernicus-dem-osm`.

### Clima (CHIRPS, ERA5-Land y Open-Meteo)

- CHIRPS (Climate Hazards Center, UC Santa Barbara) es de dominio público (CC0). Se cita: Funk, C. et al.
  (2015). The climate hazards infrared precipitation with stations. *Scientific Data* 2, 150066.
- ERA5-Land (Copernicus Climate Change Service / ECMWF): «Contains modified Copernicus Climate Change
  Service information [año]».
- Open-Meteo, el servicio con el que se descarga ERA5-Land, publica sus datos con CC BY 4.0: se cita
  «Open-Meteo.com».

El aviso va en la `atribucion` y en el `LEEME.md` de cada conjunto, junto a la licencia del conjunto.

## Reglas para contribuir datos

- Solo se aceptan licencias abiertas: CC0 1.0, PDDL 1.0, CC BY 4.0, CC BY-SA 4.0 y ODbL 1.0.
- Todo lo que venga de OpenStreetMap se publica con ODbL, con la atribución completa (ver [AGENTS.md](AGENTS.md)) y en su propia carpeta, sin mezclarlo
  con datos de otras licencias en un mismo archivo.
- **No se aceptan datos copiados de Google Maps, Google Earth ni otros servicios con términos que
  prohíben guardarlos o redistribuirlos.** Se pueden usar como guía visual para ubicarse, pero no se
  copian geometrías ni nombres desde ellos.
- Si digitalizas sobre una imagen, la imagen debe permitirlo (por ejemplo, Sentinel-2, o las imágenes
  autorizadas para editar en OpenStreetMap).
- Si los datos los creaste tú, te recomendamos publicarlos con CC BY 4.0.

## Código

Los scripts y el sitio web están bajo la [licencia MIT](LICENSE).
