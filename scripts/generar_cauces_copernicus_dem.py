"""
Genera la red de cauces (ríos y quebradas) del municipio Junín (Táchira,
Venezuela) a partir del modelo de elevación Copernicus DEM GLO-30 (30 m) y la
guarda en GeoJSON y GeoPackage (EPSG:4326).

Uso (desde la raíz del repositorio):
    pip install -r requirements.txt
    python scripts/generar_cauces_copernicus_dem.py

Qué hace, paso a paso (análisis hidrológico clásico, sin ML):
    1. Lee del DEM de Copernicus solo una ventana alrededor de Junín, con un
       margen para no cortar el agua que llega desde fuera del municipio.
    2. Rellena hoyos y zonas planas del DEM para que el agua siempre pueda
       correr hacia algún lado.
    3. Calcula hacia dónde corre el agua en cada celda (dirección D8) y cuántas
       celdas drenan hacia cada una (acumulación de flujo).
    4. Marca como cauce toda celda que recibe agua de más de AREA_MINIMA_KM2.
    5. Calcula el orden de Strahler (1 = quebrada de cabecera; sube cuando se
       juntan dos del mismo orden) y recorta la red al municipio.

Los cauces son una estimación a partir del relieve: no son el cauce medido en
campo. En zonas planas o urbanas (centro de Rubio) pueden desviarse decenas de
metros del cauce real.

Licencia de esta capa: CC BY 4.0, con el aviso obligatorio de Copernicus DEM:
    produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus
    Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European
    Union and ESA; all rights reserved.
"""
import datetime
import json
import tempfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from pysheds.grid import Grid
from rasterio.windows import from_bounds
from shapely.affinity import translate
from shapely.geometry import shape

# pysheds 0.5 todavía usa np.in1d, que NumPy eliminó en sus versiones recientes.
# Esta línea lo reemplaza por su equivalente moderno, np.isin.
if not hasattr(np, "in1d"):
    np.in1d = np.isin

RAIZ = Path(__file__).resolve().parent.parent
LIMITE = RAIZ / "datos" / "limites" / "municipio-provita" / "junin_municipio_provita.geojson"
CARPETA = RAIZ / "datos" / "hidrografia" / "cauces-copernicus-dem"
NOMBRE = "junin_cauces_copernicus_dem"

# Mosaico de 1 x 1 grado que contiene a Junín (latitud 7 a 8 N, longitud 73 a 72 O).
URL = ("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N07_00_W073_00_DEM/"
       "Copernicus_DSM_COG_10_N07_00_W073_00_DEM.tif")

# Margen alrededor del municipio, en grados (0,1 grados son unos 11 km).
MARGEN = 0.1
# Una celda es cauce si drena más de 0,5 km². Con menos, salen surcos que solo
# llevan agua cuando llueve; con más, se pierden quebradas pequeñas.
AREA_MINIMA_KM2 = 0.5

LICENCIA = "CC BY 4.0, derivado de Copernicus DEM GLO-30"


def leer_dem(caja, destino):
    """Copia a un GeoTIFF local solo la ventana del DEM que necesitamos."""
    oeste, sur, este, norte = caja
    with rasterio.open(URL) as src:
        ventana = from_bounds(oeste - MARGEN, sur - MARGEN, este + MARGEN, norte + MARGEN,
                              transform=src.transform).round_offsets().round_lengths()
        datos = src.read(1, window=ventana)
        perfil = src.profile | {"driver": "GTiff", "height": datos.shape[0], "width": datos.shape[1],
                                "transform": src.window_transform(ventana), "tiled": False,
                                "compress": None, "nodata": -9999}
    with rasterio.open(destino, "w", **perfil) as dst:
        dst.write(datos, 1)


def main():
    limite = gpd.read_file(LIMITE).to_crs("EPSG:4326")
    municipio = limite.geometry.union_all()

    with tempfile.TemporaryDirectory() as tmp:
        ruta_dem = Path(tmp) / "dem.tif"
        print("Leyendo el DEM de Copernicus alrededor de Junín...", flush=True)
        leer_dem(municipio.bounds, ruta_dem)
        grid = Grid.from_raster(str(ruta_dem))
        dem = grid.read_raster(str(ruta_dem))

    print("Corrigiendo el DEM y calculando la acumulación de flujo...", flush=True)
    dem = grid.fill_pits(dem)
    dem = grid.fill_depressions(dem)
    dem = grid.resolve_flats(dem)
    direccion = grid.flowdir(dem)
    acumulacion = grid.accumulation(direccion)

    # Área de una celda en km² (las celdas miden 1 segundo de arco; a 7,6° N
    # son unos 30,6 m de norte a sur y 30,6 x cos(latitud) de este a oeste).
    latitud = (municipio.bounds[1] + municipio.bounds[3]) / 2
    lado_ns = abs(grid.affine.e) * 111_320
    lado_eo = abs(grid.affine.a) * 111_320 * np.cos(np.radians(latitud))
    km2_celda = lado_ns * lado_eo / 1e6
    umbral = AREA_MINIMA_KM2 / km2_celda

    print("Trazando cauces y orden de Strahler...", flush=True)
    es_cauce = acumulacion > umbral
    orden = grid.stream_order(direccion, es_cauce)
    red = grid.extract_river_network(direccion, es_cauce)

    tramos = []
    for f in red["features"]:
        linea = shape(f["geometry"])
        if linea.length == 0:
            continue
        # Orden y área drenada en un vértice central del tramo (los extremos
        # caen en las confluencias, donde el valor ya es el del tramo siguiente).
        x, y = linea.coords[len(linea.coords) // 2]
        # Fila y columna de la celda de ese vértice (pysheds pone los vértices en
        # la esquina superior izquierda de cada celda, por eso se redondea).
        col = int(round((x - grid.affine.c) / grid.affine.a))
        fila = int(round((y - grid.affine.f) / grid.affine.e))
        # Mueve la línea medio píxel para que pase por el centro de las celdas.
        linea = translate(linea, xoff=grid.affine.a / 2, yoff=grid.affine.e / 2)
        tramos.append({
            "orden_strahler": int(orden[fila, col]),
            "area_drenada_km2": round(float(acumulacion[fila, col]) * km2_celda, 2),
            "geometry": linea,
        })
    capa = gpd.GeoDataFrame(tramos, crs="EPSG:4326")
    capa = gpd.clip(capa, municipio).explode(index_parts=False)
    capa = capa[capa.geom_type == "LineString"].copy()
    capa["longitud_m"] = capa.to_crs("EPSG:2201").length.round(1)
    capa = capa[capa["longitud_m"] > 1]
    capa["fuente"] = "Copernicus DEM GLO-30"
    capa["licencia"] = LICENCIA
    capa = capa[["orden_strahler", "area_drenada_km2", "longitud_m", "fuente", "licencia", "geometry"]]
    capa = capa.sort_values(["orden_strahler", "area_drenada_km2"], ascending=False).reset_index(drop=True)

    CARPETA.mkdir(parents=True, exist_ok=True)
    capa.to_file(CARPETA / f"{NOMBRE}.geojson", driver="GeoJSON")
    capa.to_file(CARPETA / f"{NOMBRE}.gpkg", driver="GPKG", layer="cauces_copernicus_dem")

    print(f"Tramos de cauce: {len(capa)}")
    print(f"Longitud total: {capa['longitud_m'].sum() / 1000:.1f} km")
    for orden_s, km in (capa.groupby("orden_strahler")["longitud_m"].sum() / 1000).items():
        print(f"  orden {orden_s}: {km:.1f} km")
    paquete = CARPETA / "datapackage.json"
    if paquete.exists():
        datos = json.loads(paquete.read_text(encoding="utf-8"))
        datos["descargado"] = datetime.date.today().isoformat()
        paquete.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
