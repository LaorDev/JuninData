"""
Descarga el mapa de cobertura del suelo ESA WorldCover 2021 (10 m), lo recorta
al municipio Junín (Táchira, Venezuela) y lo convierte en polígonos
(GeoJSON y GeoPackage, EPSG:4326).

Uso (desde la raíz del repositorio):
    pip install -r requirements.txt
    python scripts/descargar_cobertura_worldcover.py

Qué hace, paso a paso:
    1. Lee el límite municipal de OpenStreetMap (datos/limites/municipio-osm),
       más exacto que el de Provita.
    2. Lee del archivo de ESA, sin descargarlo entero, solo la ventana que
       cubre Junín (el archivo es un GeoTIFF optimizado para la nube, COG).
    3. Elimina manchas de menos de MIN_PIXELES píxeles para que la capa no
       tenga miles de polígonos diminutos (las asigna a la clase vecina).
    4. Convierte el raster en polígonos, los recorta al municipio y calcula
       el área de cada uno en EPSG:2201.

ESA WorldCover es un mapa global hecho con aprendizaje automático sobre
imágenes Sentinel-1 y Sentinel-2. No usa OpenStreetMap ni Google Maps.

Licencia de los datos: ODbL 1.0 (la capa se recorta con el límite municipal de
OpenStreetMap; WorldCover es CC BY 4.0 y permite publicar la adaptación así).
Cítalos así: © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright
© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data
(2021) processed by ESA WorldCover consortium.
"""
import json
import datetime
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import shapes, sieve
from rasterio.windows import from_bounds
from shapely.geometry import shape

from aplicar_estilos import aplicar
from comun import limite_municipal

RAIZ = Path(__file__).resolve().parent.parent
CARPETA = RAIZ / "datos" / "ambiente" / "cobertura-worldcover-2021-osm"
NOMBRE = "junin_cobertura_worldcover_2021"

# Mosaico de 3 x 3 grados que contiene a Junín (latitud 6 a 9 N, longitud 75 a 72 O).
URL = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N06W075_Map.tif"

# 50 píxeles de 10 m x 10 m = 0,5 hectáreas. Lo más pequeño se une a su vecino.
MIN_PIXELES = 50

# Clases de WorldCover (código del raster -> nombre en español).
CLASES = {
    10: "Bosque (cobertura arbórea)",
    20: "Arbustal",
    30: "Herbazal / pastos",
    40: "Cultivos",
    50: "Área construida",
    60: "Suelo desnudo o poca vegetación",
    70: "Nieve y hielo",
    80: "Cuerpos de agua permanentes",
    90: "Humedal herbáceo",
    95: "Manglar",
    100: "Musgos y líquenes",
}

LICENCIA = "ODbL 1.0, © colaboradores de OpenStreetMap"


def main():
    municipio = limite_municipal("EPSG:4326")

    print("Leyendo la ventana de Junín en WorldCover...", flush=True)
    with rasterio.open(URL) as src:
        ventana = from_bounds(*municipio.bounds, transform=src.transform).round_offsets().round_lengths()
        clases = src.read(1, window=ventana)
        transformacion = src.window_transform(ventana)

    # Quita las manchas pequeñas (el valor 0 es "sin dato").
    limpias = sieve(clases, size=MIN_PIXELES, connectivity=8)

    print("Convirtiendo a polígonos...", flush=True)
    poligonos = [
        {"codigo": int(valor), "geometry": shape(geom)}
        for geom, valor in shapes(limpias, mask=limpias > 0, transform=transformacion, connectivity=8)
    ]
    capa = gpd.GeoDataFrame(poligonos, crs="EPSG:4326")
    capa = gpd.clip(capa, municipio)
    capa = capa[~capa.geometry.is_empty].explode(index_parts=False)
    capa = capa[capa.geom_type == "Polygon"].copy()
    capa["geometry"] = capa.geometry.make_valid()

    capa["clase"] = capa["codigo"].map(CLASES)
    capa["area_ha"] = (capa.to_crs("EPSG:2201").area / 1e4).round(2)
    capa = capa[capa["area_ha"] > 0.01]
    capa["fuente"] = "ESA WorldCover 10 m 2021 v200"
    capa["licencia"] = LICENCIA
    capa = capa[["codigo", "clase", "area_ha", "fuente", "licencia", "geometry"]]
    capa = capa.sort_values(["codigo", "area_ha"], ascending=[True, False]).reset_index(drop=True)

    CARPETA.mkdir(parents=True, exist_ok=True)
    capa.to_file(CARPETA / f"{NOMBRE}.geojson", driver="GeoJSON")
    capa.to_file(CARPETA / f"{NOMBRE}.gpkg", driver="GPKG", layer="cobertura_worldcover_2021")

    # Resumen por clase (sirve para el LEEME).
    print(f"Polígonos: {len(capa)}")
    resumen = capa.groupby(["codigo", "clase"])["area_ha"].sum()
    total = resumen.sum()
    for (codigo, clase), ha in resumen.items():
        print(f"  {codigo:>3} {clase:<35} {ha / 100:8.2f} km²  {100 * ha / total:5.1f} %")
    paquete = CARPETA / "datapackage.json"
    if paquete.exists():
        datos = json.loads(paquete.read_text(encoding="utf-8"))
        datos["descargado"] = datetime.date.today().isoformat()
        paquete.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
    aplicar(CARPETA)  # guarda en el GeoPackage el estilo para QGIS
