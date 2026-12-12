# Licencias de los datos

Este repositorio reúne datos de varias fuentes. **Cada conjunto conserva la licencia de su fuente**,
indicada en su `LEEME.md` y en el campo `licenses` de su `datapackage.json`.

| Licencia | Conjuntos | Qué permite | Qué exige |
|---|---|---|---|
| [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es) | Datos de Provita (IGVSB, INE) | Usar, modificar y redistribuir, también con fines comerciales | Citar la fuente («Cómo citarlo» en cada LEEME) |
| [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) | Datos de OpenStreetMap | Usar, modificar y redistribuir | Citar «© colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright» y, si publicas una base de datos derivada, publicarla también con ODbL |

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
