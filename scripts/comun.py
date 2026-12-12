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
FORMATOS_PERMITIDOS = FORMATOS_GEO | FORMATOS_TABLA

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
