"""
Genera la red de cauces (ríos y quebradas) del municipio Junín (Táchira,
Venezuela) a partir del modelo de elevación Copernicus DEM GLO-30, la ajusta
con una imagen Sentinel-2 y las edificaciones, y la guarda en GeoJSON y
GeoPackage (EPSG:4326).

Uso (desde la raíz del repositorio):
    pip install -r requirements.txt
    python scripts/generar_cauces_copernicus_dem.py

Qué hace, paso a paso:
    1. Lee del DEM de Copernicus (30 m) una ventana alrededor de Junín, con un
       margen para contar el agua que llega desde fuera, y la pasa a una grilla
       de 10 m en UTM 18N (la misma de Sentinel-2).
    2. Ajusta el relieve en las zonas urbanas con lo que se ve desde el
       satélite (scripts/imagen_sentinel2.py y la capa de edificaciones):
         - las manzanas construidas se suben ALTURA_BARRERA_M, porque el agua
           no corre por encima de las casas;
         - los corredores de vegetación de ribera dentro de la ciudad (NDVI
           alto) se bajan PROFUNDIDAD_CAUCE_M, porque ahí suele estar el río.
       Fuera de la ciudad el DEM se usa tal cual: en montaña es confiable y
       bajo el bosque el satélite no ve el agua.
    3. Rellena hoyos y zonas planas, calcula la dirección del flujo (D8) y la
       acumulación de flujo, y marca como cauce toda celda que drena más de
       AREA_MINIMA_KM2. Calcula el orden de Strahler.
    4. Revisa cada tramo contra la imagen: los tramos pequeños (orden 1 y 2)
       que corren sobre manzanas construidas sin vegetación de ribera se
       eliminan, porque esas quebradas ya no existen o van entubadas.
    5. Recorta la red al municipio con un margen de MARGEN_LIMITE_M, para no
       perder los ríos que marcan el límite (como el Quinimarí) cuando la
       línea del límite no coincide exactamente con el río. En ese margen solo
       se conservan los ríos de orden 3 o más.

Licencia de esta capa: ODbL 1.0, porque se recorta con el límite municipal de
OpenStreetMap (© colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright).
Además lleva el aviso obligatorio de Copernicus:
    produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus
    Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European
    Union and ESA; all rights reserved. Contains modified Copernicus Sentinel
    data 2025-2026.
"""
import datetime
import json
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from pysheds.grid import Grid
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import reproject
from scipy import ndimage
from shapely.affinity import translate
from shapely.geometry import shape

# pysheds 0.5 todavía usa np.in1d, que NumPy eliminó en sus versiones recientes.
# Esta línea lo reemplaza por su equivalente moderno, np.isin.
if not hasattr(np, "in1d"):
    np.in1d = np.isin

from aplicar_estilos import aplicar
from comun import limite_municipal

RAIZ = Path(__file__).resolve().parent.parent
EDIFICACIONES = (RAIZ / "datos" / "edificaciones" / "edificaciones-google-osm"
                 / "junin_edificaciones_google.gpkg")
IMAGEN_S2 = RAIZ / "_imagenes" / "sentinel2_junin.tif"
CARPETA = RAIZ / "datos" / "hidrografia" / "cauces-copernicus-dem-osm"
NOMBRE = "junin_cauces_copernicus_dem"

# Mosaico de 1 x 1 grado que contiene a Junín (latitud 7 a 8 N, longitud 73 a 72 O).
URL_DEM = ("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N07_00_W073_00_DEM/"
           "Copernicus_DSM_COG_10_N07_00_W073_00_DEM.tif")
CRS_TRABAJO = "EPSG:32618"  # UTM 18N, la grilla de Sentinel-2
CELDA_M = 10

# --- Parámetros (ajústalos y vuelve a correr el script) ---
MARGEN_HIDROLOGIA_M = 5000  # margen para contar el agua que llega desde fuera
MARGEN_LIMITE_M = 200  # margen alrededor del límite municipal al recortar
ORDEN_MINIMO_MARGEN = 3  # en ese margen solo se dejan ríos de este orden o mayor
AREA_MINIMA_KM2 = 0.5  # una celda es cauce si drena más que esto
# Zona urbana: celdas con más de DENSIDAD_URBANA de su entorno (RADIO_URBANO_M) construido.
RADIO_URBANO_M = 50
DENSIDAD_URBANA = 0.20
NDVI_RIBERA = 0.50  # vegetación de ribera dentro de la ciudad
ALTURA_BARRERA_M = 3.0
PROFUNDIDAD_CAUCE_M = 3.0
# Un tramo de orden 1 o 2 se elimina si más de esta fracción corre por zona
# construida y su NDVI medio es menor que NDVI_RIBERA.
FRACCION_URBANA_MAX = 0.5

LICENCIA = "ODbL 1.0, © colaboradores de OpenStreetMap"


def grilla_trabajo(caja_utm):
    """Transformación y tamaño de la grilla de 10 m que cubre la caja (en UTM)."""
    x0, y0, x1, y1 = caja_utm
    x0, y1 = np.floor(x0 / CELDA_M) * CELDA_M, np.ceil(y1 / CELDA_M) * CELDA_M
    ancho, alto = int(np.ceil((x1 - x0) / CELDA_M)), int(np.ceil((y1 - y0) / CELDA_M))
    return from_origin(x0, y1, CELDA_M, CELDA_M), (alto, ancho)


def a_grilla(ruta, banda, transformacion, forma, remuestreo=Resampling.bilinear):
    """Lee una banda de un raster y la pasa a la grilla de trabajo."""
    destino = np.full(forma, np.nan, dtype="float32")
    with rasterio.open(ruta) as src:
        reproject(rasterio.band(src, banda), destino, dst_transform=transformacion, dst_crs=CRS_TRABAJO,
                  resampling=remuestreo, dst_nodata=np.nan)
    return destino


def ajustar_con_satelite(dem, transformacion, forma):
    """Sube las manzanas construidas y baja los corredores de ribera urbanos."""
    if not IMAGEN_S2.exists():
        print("No existe la imagen Sentinel-2; se crea ahora (tarda unos minutos)...", flush=True)
        subprocess.run([sys.executable, str(RAIZ / "scripts" / "imagen_sentinel2.py")], check=True)
    rojo = a_grilla(IMAGEN_S2, 2, transformacion, forma, Resampling.nearest)
    nir = a_grilla(IMAGEN_S2, 3, transformacion, forma, Resampling.nearest)
    with np.errstate(invalid="ignore", divide="ignore"):
        ndvi = np.where(rojo + nir > 0, (nir - rojo) / (nir + rojo), np.nan)

    edificios = gpd.read_file(EDIFICACIONES).to_crs(CRS_TRABAJO)
    construido = rasterize(((g, 1) for g in edificios.geometry), out_shape=forma,
                           transform=transformacion, fill=0, dtype="uint8")
    lado = 2 * (RADIO_URBANO_M // CELDA_M) + 1
    densidad = ndimage.uniform_filter(construido.astype("float32"), size=lado)
    urbano = densidad > DENSIDAD_URBANA
    ribera = urbano & (ndvi >= NDVI_RIBERA) & (construido == 0)

    ajustado = dem.copy()
    ajustado[urbano & ~ribera] += ALTURA_BARRERA_M
    ajustado[ribera] -= PROFUNDIDAD_CAUCE_M
    print(f"  zona urbana: {urbano.sum() * CELDA_M**2 / 1e6:.1f} km²; "
          f"corredores de ribera: {ribera.sum() * CELDA_M**2 / 1e6:.2f} km²")
    return ajustado, ndvi, urbano


def main():
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    municipio = limite_municipal(CRS_TRABAJO)
    zona = municipio.buffer(MARGEN_LIMITE_M)
    transformacion, forma = grilla_trabajo(municipio.buffer(MARGEN_HIDROLOGIA_M).bounds)
    print(f"Grilla de trabajo: {forma[1]} x {forma[0]} celdas de {CELDA_M} m", flush=True)

    print("Leyendo el DEM de Copernicus...", flush=True)
    dem = a_grilla(URL_DEM, 1, transformacion, forma)
    print("Ajustando el relieve urbano con Sentinel-2 y las edificaciones...", flush=True)
    dem, ndvi, urbano = ajustar_con_satelite(dem, transformacion, forma)

    with tempfile.TemporaryDirectory() as tmp:
        ruta = Path(tmp) / "dem.tif"
        perfil = {"driver": "GTiff", "height": forma[0], "width": forma[1], "count": 1, "dtype": "float32",
                  "crs": CRS_TRABAJO, "transform": transformacion, "nodata": -9999}
        with rasterio.open(ruta, "w", **perfil) as dst:
            dst.write(np.nan_to_num(dem, nan=-9999).astype("float32"), 1)
        grid = Grid.from_raster(str(ruta))
        dem_ps = grid.read_raster(str(ruta))

    print("Corrigiendo el DEM y calculando la acumulación de flujo (tarda unos minutos)...", flush=True)
    dem_ps = grid.resolve_flats(grid.fill_depressions(grid.fill_pits(dem_ps)))
    direccion = grid.flowdir(dem_ps)
    acumulacion = grid.accumulation(direccion)
    km2_celda = CELDA_M * CELDA_M / 1e6
    es_cauce = acumulacion > AREA_MINIMA_KM2 / km2_celda

    print("Trazando cauces y orden de Strahler...", flush=True)
    orden = grid.stream_order(direccion, es_cauce)
    red = grid.extract_river_network(direccion, es_cauce)

    tramos = []
    for f in red["features"]:
        linea = shape(f["geometry"])
        if linea.length == 0:
            continue
        # pysheds pone los vértices en la esquina de cada celda: se mueve la
        # línea medio píxel para que pase por el centro.
        linea = translate(linea, xoff=CELDA_M / 2, yoff=-CELDA_M / 2)
        if not linea.intersects(zona):
            continue
        cols = ((np.array(linea.xy[0]) - transformacion.c) / CELDA_M).astype(int)
        filas = ((transformacion.f - np.array(linea.xy[1])) / CELDA_M).astype(int)
        medio = len(cols) // 2  # los extremos caen en las confluencias
        tramos.append({
            "orden_strahler": int(orden[filas[medio], cols[medio]]),
            "area_drenada_km2": round(float(acumulacion[filas[medio], cols[medio]]) * km2_celda, 2),
            "fraccion_urbana": round(float(urbano[filas, cols].mean()), 2),
            "ndvi_medio": round(float(np.nanmean(ndvi[filas, cols])), 3),
            "geometry": linea,
        })
    capa = gpd.GeoDataFrame(tramos, crs=CRS_TRABAJO)

    # Quebradas pequeñas que cruzan manzanas sin vegetación de ribera: no existen o van entubadas.
    sin_evidencia = ((capa["orden_strahler"] <= 2) & (capa["fraccion_urbana"] > FRACCION_URBANA_MAX)
                     & (capa["ndvi_medio"] < NDVI_RIBERA))
    print(f"  {sin_evidencia.sum()} tramos urbanos sin evidencia en la imagen, eliminados "
          f"({capa.loc[sin_evidencia].length.sum() / 1000:.1f} km)")
    capa = capa[~sin_evidencia]

    capa = gpd.clip(capa, zona).explode(index_parts=False)
    capa = capa[capa.geom_type == "LineString"].copy()
    capa["dentro_del_limite"] = capa.geometry.map(lambda g: g.intersection(municipio).length / g.length > 0.5)
    capa["longitud_m"] = capa.to_crs("EPSG:2201").length.round(1)
    capa = capa[capa["longitud_m"] > 1]
    # Del margen fuera del límite solo se conservan los ríos principales (orden 3 o
    # más), como el Quinimarí; las quebradas pequeñas de afuera son de otros municipios.
    capa = capa[capa["dentro_del_limite"] | (capa["orden_strahler"] >= ORDEN_MINIMO_MARGEN)]
    capa["fuente"] = "Copernicus DEM GLO-30, ajustado con Sentinel-2 2025-2026 y Open Buildings"
    capa["licencia"] = LICENCIA
    capa = capa[["orden_strahler", "area_drenada_km2", "longitud_m", "fraccion_urbana", "ndvi_medio",
                 "dentro_del_limite", "fuente", "licencia", "geometry"]]
    capa = capa.to_crs("EPSG:4326")
    capa = capa.sort_values(["orden_strahler", "area_drenada_km2"], ascending=False).reset_index(drop=True)

    CARPETA.mkdir(parents=True, exist_ok=True)
    capa.to_file(CARPETA / f"{NOMBRE}.geojson", driver="GeoJSON")
    capa.to_file(CARPETA / f"{NOMBRE}.gpkg", driver="GPKG", layer="cauces_copernicus_dem")

    print(f"Tramos de cauce: {len(capa)}")
    print(f"Longitud total: {capa['longitud_m'].sum() / 1000:.1f} km "
          f"({capa.loc[~capa['dentro_del_limite'], 'longitud_m'].sum() / 1000:.1f} km en el margen de "
          f"{MARGEN_LIMITE_M} m fuera del límite)")
    for orden_s, km in (capa.groupby("orden_strahler")["longitud_m"].sum() / 1000).items():
        print(f"  orden {orden_s}: {km:.1f} km")
    paquete = CARPETA / "datapackage.json"
    if paquete.exists():
        datos = json.loads(paquete.read_text(encoding="utf-8"))
        datos["descargado"] = datetime.date.today().isoformat()
        paquete.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
    aplicar(CARPETA)  # guarda en el GeoPackage el estilo para QGIS
