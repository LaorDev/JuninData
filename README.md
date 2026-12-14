# Datos geoespaciales abiertos del municipio Junín

Capas geoespaciales libres del municipio Junín (Táchira, Venezuela) para que estudiantes,
investigadores y cualquier persona puedan estudiar el territorio, cruzar datos y hacer
análisis espaciales.

**Catálogo con mapa:** https://junindata.laor.dev

## Qué hay

| Tema | Conjunto | Fuente | Licencia |
|---|---|---|---|
| Límites | [Límite del municipio](datos/limites/municipio-osm/) | OpenStreetMap | ODbL 1.0 |
| Límites | [Parroquias](datos/limites/parroquias-osm/) | OpenStreetMap | ODbL 1.0 |
| Población | [Centros poblados, Censo 2011](datos/poblacion/centros-poblados-2011-provita/) | IGVSB/INE, vía Geoportal Provita | CC BY 4.0 |
| Edificaciones | [Edificaciones detectadas en imágenes de satélite](datos/edificaciones/edificaciones-google-osm/) | Google Open Buildings v3, Sentinel-2; recorte con límite OSM | ODbL 1.0 |
| Ambiente | [Cobertura del suelo 2021](datos/ambiente/cobertura-worldcover-2021-osm/) | ESA WorldCover 10 m; recorte con límite OSM | ODbL 1.0 |
| Hidrografía | [Ríos y quebradas](datos/hidrografia/rios-osm/) | OpenStreetMap | ODbL 1.0 |
| Vialidad | [Vías](datos/vialidad/vias-osm/) | OpenStreetMap | ODbL 1.0 |
| Hidrografía | [Quebradas estimadas a partir del relieve (aproximación)](datos/hidrografia/cauces-copernicus-dem-osm/) | Copernicus DEM GLO-30, Sentinel-2; recorte con límite OSM | ODbL 1.0 + aviso Copernicus |

Cada carpeta trae un `LEEME.md` que explica el conjunto, cómo se obtuvo, cómo citarlo y sus limitaciones.

## Cómo descargar los datos

- **Desde el catálogo:** botones GeoJSON, GPKG y Shapefile de cada capa.
- **Una versión fechada completa:** en [Releases](https://github.com/LaorDev/JuninData/releases) cada versión
  trae los Shapefile en ZIP y `junindata-completo.zip`. Usa una versión fechada si vas a citar los datos en un trabajo.
- **Todo el repositorio:** botón verde **Code** > **Download ZIP**, o `git clone`.

## Formatos y sistema de referencia

- **GeoJSON** (`.geojson`): texto, se abre en cualquier programa y en la web.
- **GeoPackage** (`.gpkg`): el formato recomendado para QGIS.
- **Shapefile**: solo en los Releases, porque recorta los nombres de columna a 10 caracteres.
  Cada ZIP trae `campos.csv` con los nombres completos.
- Todo se publica en **EPSG:4326** (WGS 84, latitud/longitud). Junín está en la zona UTM 18N: para
  **medir** áreas y distancias, reproyecta a **EPSG:2201** (REGVEN / UTM 18N).

## Cómo está organizado

```
datos/
  <tema>/                     limites, poblacion, vialidad, hidrografia...
    <conjunto>-<fuente>/
      datapackage.json        metadatos (Frictionless Data Package)
      LEEME.md                explicación para personas
      *.geojson, *.gpkg       los datos, en EPSG:4326
scripts/
  validar.py                  revisa todos los conjuntos (lo usa GitHub Actions)
  generar_catalogo.py         arma el sitio web y el catálogo DCAT
  exportar_shapefile.py       crea los Shapefile para los Releases
  descargar_parroquias_osm.py descarga las parroquias desde OpenStreetMap
  descargar_edificaciones_google.py  edificaciones de Google Open Buildings (ML)
  descargar_cobertura_worldcover.py  cobertura del suelo de ESA WorldCover
  generar_cauces_copernicus_dem.py   cauces calculados desde el Copernicus DEM
sitio/                        página del catálogo (HTML, CSS y JavaScript)
plantillas/conjunto/          plantilla para agregar un conjunto nuevo
.github/workflows/            automatizaciones
AGENTS.md                     reglas para asistentes de IA (CLAUDE.md apunta aquí)
```

## Automatizaciones (GitHub Actions)

| Acción | Cuándo corre | Qué hace |
|---|---|---|
| Validar datos | En cada pull request y cambio en `main` | Revisa CRS, geometrías, extensión, metadatos, licencias y tamaño de archivos |
| Publicar catálogo | En cada cambio en `main` | Publica la página con mapa en GitHub Pages |
| Adjuntar archivos a la versión | Al publicar un Release | Genera los Shapefile en ZIP y la copia completa, y los adjunta |
| Actualizar parroquias desde OSM | A mano o el día 1 de cada mes | Descarga las parroquias y abre un pull request si cambiaron |

## Metadatos y CKAN

Cada conjunto describe sus datos en `datapackage.json` ([Frictionless Data Package](https://datapackage.org/)).
Con ellos se genera [`dcat.jsonld`](https://junindata.laor.dev/dcat.jsonld), un catálogo en el
vocabulario DCAT del W3C. Cuando el proyecto pase a CKAN, la extensión
[ckanext-dcat](https://docs.ckan.org/projects/ckanext-dcat/en/latest/harvester/) puede cosechar ese archivo
e importar todos los conjuntos sin rehacer los metadatos.

## Archivos grandes

Git admite archivos de hasta 50 MB en este repositorio (el validador lo revisa). Los más pesados, como
imágenes satelitales o huellas de edificios, se suben como adjuntos de un Release y el `datapackage.json`
apunta al enlace. Ver [CONTRIBUIR.md](CONTRIBUIR.md#archivos-de-más-de-50-mb).

## Contribuir

Cualquier persona puede proponer datos o correcciones. Lee [CONTRIBUIR.md](CONTRIBUIR.md): está pensado
para quien nunca ha usado GitHub.

## Licencias

Cada conjunto conserva la licencia de su fuente: ver [LICENCIAS.md](LICENCIAS.md). El código de los scripts
y del sitio está bajo licencia [MIT](LICENSE).

## Puesta en marcha (solo la primera vez, para quien administra el repositorio)

1. **Settings > Pages > Build and deployment > Source:** elegir **GitHub Actions**.
2. **Settings > Actions > General > Workflow permissions:** marcar
   **Allow GitHub Actions to create and approve pull requests** (lo necesita la actualización de OSM).
3. Lanzar **Actions > Actualizar parroquias desde OSM > Run workflow** y aceptar el pull request que abre.
4. Publicar la primera versión: **Releases > Draft a new release**, etiqueta por fecha, por ejemplo
   `v2026.12.0`. La acción adjunta los Shapefile a los pocos minutos. Hasta entonces los botones
   «SHP (ZIP)» del catálogo no funcionan.
