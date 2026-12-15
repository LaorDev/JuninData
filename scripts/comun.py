"""
Funciones y constantes compartidas por los scripts del repositorio.

Cada conjunto de datos vive en su propia carpeta:
    datos/<tema>/<conjunto>/
        datapackage.json   metadatos (formato Frictionless Data Package)
        LEEME.md           explicación para personas
        *.geojson, *.gpkg  los datos, en EPSG:4326
"""
import json
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"

# Repositorio en GitHub (en GitHub Actions se toma de la variable GITHUB_REPOSITORY).
REPOSITORIO = os.environ.get("GITHUB_REPOSITORY", "LaorDev/JuninData")
DUENO, NOMBRE_REPO = REPOSITORIO.split("/")
URL_REPO = f"https://github.com/{REPOSITORIO}"
URL_SITIO = os.environ.get("URL_SITIO", f"https://{DUENO.lower()}.github.io/{NOMBRE_REPO}")

# Tamaño máximo por archivo dentro de Git. Lo más grande va a GitHub Releases.
MAX_MB = 50

# Caja amplia alrededor de Junín (Táchira). Si una capa cae fuera, casi
# siempre es porque latitud y longitud están invertidas o el CRS está mal.
CAJA_JUNIN = (-72.8, 7.2, -71.9, 8.1)  # (oeste, sur, este, norte)

FORMATOS_GEO = {"geojson", "gpkg"}
FORMATOS_TABLA = {"csv"}
FORMATOS_RASTER = {"tif"}  # GeoTIFF: pendientes, elevación, HAND...
FORMATOS_PERMITIDOS = FORMATOS_GEO | FORMATOS_TABLA | FORMATOS_RASTER

# Licencias aceptadas (identificadores SPDX).
LICENCIAS = {
    "CC-BY-4.0": "https://creativecommons.org/licenses/by/4.0/",
    "ODbL-1.0": "https://opendatacommons.org/licenses/odbl/1-0/",
    "CC0-1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "PDDL-1.0": "https://opendatacommons.org/licenses/pddl/1-0/",
    "CC-BY-SA-4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
}

TEMAS = {
    "limites": "Límites administrativos",
    "poblacion": "Población y centros poblados",
    "vialidad": "Vialidad y transporte",
    "hidrografia": "Hidrografía",
    "relieve": "Relieve y suelos",
    "ambiente": "Ambiente y cobertura vegetal",
    "servicios": "Servicios y equipamientos",
    "edificaciones": "Edificaciones",
    "riesgos": "Riesgos y amenazas",
    "clima": "Clima y lluvia",
    "catastro": "Catastro y uso del suelo",
}


def conjuntos():
    """Devuelve la lista de carpetas que tienen un datapackage.json, ordenada."""
    return sorted(p.parent for p in DATOS.glob("*/*/datapackage.json"))


def leer_paquete(carpeta):
    with open(carpeta / "datapackage.json", encoding="utf-8") as f:
        return json.load(f)


def ruta_relativa(p):
    return Path(p).resolve().relative_to(RAIZ).as_posix()


def es_url(ruta):
    """True si el recurso apunta a un archivo fuera de Git (por ejemplo, en un Release)."""
    return str(ruta).startswith(("http://", "https://"))


# Límite municipal que usan los scripts para recortar las capas: el de
# OpenStreetMap (relación 3324562), conjunto limites/municipio-osm.
LIMITE_OSM = DATOS / "limites" / "municipio-osm" / "junin_municipio_osm.geojson"
ATRIBUCION_OSM = "© colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright"


def limite_municipal(crs="EPSG:4326"):
    """
    Devuelve el polígono del municipio Junín según OpenStreetMap, en el CRS pedido.

    Se usa solo para decidir qué objetos de otras fuentes quedan dentro de Junín
    (y para recortarlos); no se copia en las capas. Igual se cita a OSM en el
    LEEME de cada conjunto.
    """
    import geopandas as gpd  # se importa aquí para que comun.py no exija geopandas

    capa = gpd.read_file(LIMITE_OSM)
    municipio = capa[capa["nivel"] == "municipio"].to_crs(crs)
    return municipio.geometry.union_all()


# Modelo digital de elevación Copernicus DEM GLO-30 (30 m). Este mosaico de
# 1 x 1 grado (latitud 7 a 8 N, longitud 73 a 72 O) cubre todo Junín.
URL_DEM = ("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N07_00_W073_00_DEM/"
           "Copernicus_DSM_COG_10_N07_00_W073_00_DEM.tif")
AVISO_COPERNICUS_DEM = ("produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and "
                        "Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; "
                        "all rights reserved")


def leer_dem(caja, celda_m, crs="EPSG:32618"):
    """
    Lee el Copernicus DEM sobre la caja (oeste, sur, este, norte) dada en el CRS
    pedido y lo devuelve en una grilla regular de celda_m metros.

    Devuelve (elevaciones, transformación). Las celdas sin dato quedan en NaN.
    Solo se descarga la parte del archivo que hace falta (es un COG).
    """
    import numpy as np
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    from rasterio.warp import reproject

    x0, y0, x1, y1 = caja
    x0, y1 = np.floor(x0 / celda_m) * celda_m, np.ceil(y1 / celda_m) * celda_m
    ancho, alto = int(np.ceil((x1 - x0) / celda_m)), int(np.ceil((y1 - y0) / celda_m))
    transformacion = from_origin(x0, y1, celda_m, celda_m)
    dem = np.full((alto, ancho), np.nan, dtype="float32")
    with rasterio.open(URL_DEM) as src:
        reproject(rasterio.band(src, 1), dem, dst_transform=transformacion, dst_crs=crs,
                  resampling=Resampling.bilinear, dst_nodata=np.nan)
    return dem, transformacion
