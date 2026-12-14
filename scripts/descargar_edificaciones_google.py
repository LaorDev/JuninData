"""
Descarga las edificaciones del municipio Junín (Táchira, Venezuela) detectadas
con aprendizaje automático (ML) por Google Open Buildings v3 y las guarda en
GeoJSON y GeoPackage (EPSG:4326).

Uso (desde la raíz del repositorio):
    pip install -r requirements.txt
    python scripts/descargar_edificaciones_google.py

Qué hace, paso a paso:
    1. Lee el límite municipal de Provita (datos/limites/municipio-provita).
    2. Descarga, sin guardarlos en disco, los archivos de Open Buildings de las
       celdas S2 que cubren Junín (unos 125 MB comprimidos).
    3. Se queda con los edificios cuyo centro cae dentro del municipio.
    4. Calcula el área en EPSG:2201 (REGVEN / UTM 18N) y escribe la capa.

No usa nada de OpenStreetMap ni de Google Maps: Open Buildings es un conjunto
abierto que Google Research generó con un modelo de ML sobre imágenes de
satélite de alta resolución.

Licencia de los datos: CC BY 4.0 (Google también la ofrece con ODbL; aquí se
usa CC BY 4.0 para no depender de OpenStreetMap).
Cítalos así: Edificaciones: Google Open Buildings v3 (Sirko et al., 2021), CC BY 4.0.
https://sites.research.google/open-buildings/
"""
import csv
import datetime
import gzip
import io
import json
import sys
import urllib.request
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely import wkt

RAIZ = Path(__file__).resolve().parent.parent
LIMITE = RAIZ / "datos" / "limites" / "municipio-provita" / "junin_municipio_provita.geojson"
CARPETA = RAIZ / "datos" / "edificaciones" / "edificaciones-google-open-buildings"
NOMBRE = "junin_edificaciones_google"

# Archivos de Open Buildings v3 partidos por celdas S2 de nivel 6. La caja de
# Junín toca dos celdas (8e67 y 8e69), pero todos sus edificios están en la
# 8e67 (comprobado en 2026-12), así que basta con descargar esa (~125 MB).
# Para otro municipio, las celdas se calculan con la librería s2sphere
# (RegionCoverer con nivel 6 sobre la caja del municipio).
URL = "https://storage.googleapis.com/open-buildings-data/v3/polygons_s2_level_6_gzip_no_header/{}_buildings.csv.gz"
CELDAS_S2 = ["8e67"]
# Columnas de esos archivos (vienen sin encabezado).
COLUMNAS = ["latitud", "longitud", "area_m2_google", "confianza", "geometria", "plus_code"]

# Google recomienda descartar detecciones con confianza baja. 0,65 es el umbral
# mínimo que Google publica; cada usuario puede filtrar más con la columna 'confianza'.
CONFIANZA_MINIMA = 0.65

LICENCIA = "CC BY 4.0, Google Open Buildings v3"


def leer_celda(celda, caja):
    """Lee una celda en streaming y devuelve las filas que caen dentro de la caja."""
    oeste, sur, este, norte = caja
    filas = []
    print(f"Descargando celda {celda}...", flush=True)
    with urllib.request.urlopen(URL.format(celda), timeout=300) as r:
        texto = io.TextIOWrapper(gzip.GzipFile(fileobj=r), encoding="utf-8")
        for fila in csv.reader(texto):
            lat, lon = float(fila[0]), float(fila[1])
            if sur <= lat <= norte and oeste <= lon <= este and float(fila[3]) >= CONFIANZA_MINIMA:
                filas.append(dict(zip(COLUMNAS, fila)))
    print(f"  {len(filas)} edificios dentro de la caja de Junín")
    return filas


def main():
    limite = gpd.read_file(LIMITE).to_crs("EPSG:4326")
    municipio = limite.geometry.union_all()
    filas = []
    for celda in CELDAS_S2:
        filas += leer_celda(celda, municipio.bounds)
    if not filas:
        sys.exit("No se encontró ningún edificio. ¿Cambió la estructura de Open Buildings?")

    tabla = pd.DataFrame(filas)
    centros = gpd.points_from_xy(tabla["longitud"].astype(float), tabla["latitud"].astype(float))
    # Un edificio pertenece a Junín si su centro cae dentro del límite municipal.
    dentro = centros.within(municipio)
    tabla = tabla[dentro].reset_index(drop=True)

    capa = gpd.GeoDataFrame(
        {
            "plus_code": tabla["plus_code"],
            "confianza": tabla["confianza"].astype(float).round(4),
        },
        geometry=tabla["geometria"].map(wkt.loads),
        crs="EPSG:4326",
    )
    capa["geometry"] = capa.geometry.make_valid()
    # Área medida en la proyección métrica oficial para Junín.
    capa["area_m2"] = capa.to_crs("EPSG:2201").area.round(1)
    capa["fuente"] = "Google Open Buildings v3"
    capa["licencia"] = LICENCIA
    capa = capa[["plus_code", "confianza", "area_m2", "fuente", "licencia", "geometry"]]
    capa = capa.sort_values("plus_code").reset_index(drop=True)

    CARPETA.mkdir(parents=True, exist_ok=True)
    capa.to_file(CARPETA / f"{NOMBRE}.geojson", driver="GeoJSON", COORDINATE_PRECISION=6)
    capa.to_file(CARPETA / f"{NOMBRE}.gpkg", driver="GPKG", layer="edificaciones_google")

    # Resumen para el LEEME y para actualizar la fecha en datapackage.json.
    print(f"Edificios en Junín: {len(capa)}")
    print(f"Área total construida: {capa['area_m2'].sum() / 1e6:.2f} km²")
    for umbral in (0.65, 0.70, 0.75, 0.80):
        print(f"  con confianza >= {umbral}: {(capa['confianza'] >= umbral).sum()}")
    paquete = CARPETA / "datapackage.json"
    if paquete.exists():
        datos = json.loads(paquete.read_text(encoding="utf-8"))
        datos["descargado"] = datetime.date.today().isoformat()
        paquete.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
