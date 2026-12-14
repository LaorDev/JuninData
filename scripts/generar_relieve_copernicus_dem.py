"""
Calcula el relieve del municipio Junín (Táchira, Venezuela) a partir del
modelo de elevación Copernicus DEM GLO-30: curvas de nivel, pendiente y
orientación del terreno. Es la base para estudiar el riesgo de deslizamientos.

Uso (desde la raíz del repositorio):
    pip install -r requirements.txt
    python scripts/generar_relieve_copernicus_dem.py

Produce dos conjuntos:
    datos/relieve/curvas-nivel-copernicus-dem-osm/
        curvas de nivel cada EQUIDISTANCIA_M metros (líneas, GeoJSON y GPKG)
    datos/relieve/pendientes-copernicus-dem-osm/
        zonas por clase de pendiente (polígonos, GeoJSON y GPKG) y tres
        rásters GeoTIFF: elevación, pendiente en grados y orientación

Qué hace, paso a paso:
    1. Lee el DEM de Copernicus (30 m) alrededor de Junín y lo pasa a una
       grilla de CELDA_M metros en UTM 18N, donde las distancias están en metros.
    2. Pendiente y orientación con el método de Horn (el mismo de QGIS y GDAL):
       compara cada celda con sus 8 vecinas.
    3. Curvas de nivel sobre el DEM suavizado un poco (filtro gaussiano), para
       que no salgan dentadas por el ruido del modelo.
    4. Clasifica la pendiente en CLASES_PENDIENTE, une las manchas de menos de
       MIN_HA hectáreas a la clase vecina y convierte las zonas en polígonos.
    5. Recorta todo con el límite municipal de OpenStreetMap y publica en
       EPSG:4326 (los rásters, en una grilla de 1 segundo de arco, unos 30 m).

Licencia de estas capas: ODbL 1.0, porque se recortan con el límite municipal
de OpenStreetMap (© colaboradores de OpenStreetMap, ODbL 1.0.
https://www.openstreetmap.org/copyright). Además llevan el aviso obligatorio
de Copernicus: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and
© Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the
European Union and ESA; all rights reserved.
"""
import datetime
import json
import warnings
from pathlib import Path

import contourpy
import geopandas as gpd
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask, rasterize, shapes, sieve
from rasterio.transform import from_origin
from rasterio.warp import reproject
from scipy import ndimage
from shapely.geometry import LineString, shape

from aplicar_estilos import aplicar
from comun import RAIZ, leer_dem, limite_municipal

CRS_TRABAJO = "EPSG:32618"  # UTM 18N
CELDA_M = 30  # resolución del DEM de Copernicus
MARGEN_M = 300  # margen para que la pendiente del borde se calcule bien

CURVAS = RAIZ / "datos" / "relieve" / "curvas-nivel-copernicus-dem-osm"
PENDIENTES = RAIZ / "datos" / "relieve" / "pendientes-copernicus-dem-osm"

# --- Parámetros (ajústalos y vuelve a correr el script) ---
EQUIDISTANCIA_M = 20  # una curva cada 20 m de altura
MAESTRA_M = 100  # cada 100 m la curva es "maestra" (más gruesa en el mapa)
SUAVIZADO_CELDAS = 1.0  # suavizado gaussiano antes de trazar las curvas
SIMPLIFICAR_M = 5  # tolerancia para quitar vértices sobrantes de las curvas
# Clases de pendiente en grados (límite inferior, límite superior, nombre).
# Son las que se usan con más frecuencia en estudios de amenaza por deslizamientos.
CLASES_PENDIENTE = [
    (0, 5, "Plana a suave (0-5°)"),
    (5, 15, "Moderada (5-15°)"),
    (15, 25, "Fuerte (15-25°)"),
    (25, 35, "Muy fuerte (25-35°)"),
    (35, 90, "Escarpada (más de 35°)"),
]
MIN_HA = 1.0  # manchas de pendiente más pequeñas se unen a la clase vecina
PLANO_GRADOS = 2  # por debajo de esta pendiente la orientación no tiene sentido (-1)

LICENCIA = "ODbL 1.0, © colaboradores de OpenStreetMap"
FUENTE = "Copernicus DEM GLO-30"


def pendiente_y_orientacion(dem):
    """Pendiente (grados) y orientación (grados desde el norte, en sentido horario) por el método de Horn."""
    z = np.pad(dem, 1, mode="edge")
    a, b, c = z[:-2, :-2], z[:-2, 1:-1], z[:-2, 2:]
    d, f = z[1:-1, :-2], z[1:-1, 2:]
    g, h, i = z[2:, :-2], z[2:, 1:-1], z[2:, 2:]
    dz_dx = ((c + 2 * f + i) - (a + 2 * d + g)) / (8 * CELDA_M)  # sube hacia el este
    dz_dy = ((g + 2 * h + i) - (a + 2 * b + c)) / (8 * CELDA_M)  # sube hacia el sur
    pendiente = np.degrees(np.arctan(np.hypot(dz_dx, dz_dy)))
    # La ladera "mira" hacia donde baja el terreno.
    orientacion = (np.degrees(np.arctan2(-dz_dx, dz_dy)) + 360) % 360
    orientacion = np.where(pendiente < PLANO_GRADOS, -1, orientacion)
    return pendiente.astype("float32"), orientacion.astype("float32")


def curvas_de_nivel(dem, transformacion, municipio):
    suave = ndimage.gaussian_filter(np.nan_to_num(dem, nan=np.nanmin(dem)), SUAVIZADO_CELDAS)
    filas, cols = np.mgrid[0:dem.shape[0], 0:dem.shape[1]]
    x = transformacion.c + (cols + 0.5) * CELDA_M
    y = transformacion.f - (filas + 0.5) * CELDA_M
    generador = contourpy.contour_generator(x, y, suave)
    inicio = np.ceil(np.nanmin(dem) / EQUIDISTANCIA_M) * EQUIDISTANCIA_M
    lineas = []
    for nivel in np.arange(inicio, np.nanmax(dem), EQUIDISTANCIA_M):
        for v in generador.lines(nivel):
            if len(v) >= 2:
                lineas.append({"elevacion_m": int(nivel), "geometry": LineString(v)})
    capa = gpd.GeoDataFrame(lineas, crs=CRS_TRABAJO)
    capa["geometry"] = capa.simplify(SIMPLIFICAR_M)
    capa = gpd.clip(capa, municipio).explode(index_parts=False)
    capa = capa[capa.geom_type == "LineString"].copy()
    capa["longitud_m"] = capa.to_crs("EPSG:2201").length.round(1)
    capa = capa[capa["longitud_m"] >= 2 * CELDA_M]
    capa["tipo"] = np.where(capa["elevacion_m"] % MAESTRA_M == 0, "maestra", "intermedia")
    capa["fuente"] = FUENTE
    capa["licencia"] = LICENCIA
    capa = capa[["elevacion_m", "tipo", "longitud_m", "fuente", "licencia", "geometry"]]
    return capa.to_crs("EPSG:4326").sort_values("elevacion_m").reset_index(drop=True)


def zonas_de_pendiente(pendiente, transformacion, municipio):
    clases = np.zeros(pendiente.shape, dtype="uint8")
    for n, (desde, hasta, _) in enumerate(CLASES_PENDIENTE, start=1):
        clases[(pendiente >= desde) & (pendiente < hasta)] = n
    dentro = ~geometry_mask([municipio.buffer(CELDA_M * 2)], pendiente.shape, transformacion)
    clases[~dentro] = 0
    clases = sieve(clases, size=int(MIN_HA * 1e4 / CELDA_M**2), connectivity=8)
    poligonos = [{"clase": int(v), "geometry": shape(g)}
                 for g, v in shapes(clases, mask=clases > 0, transform=transformacion, connectivity=8)]
    capa = gpd.GeoDataFrame(poligonos, crs=CRS_TRABAJO)
    capa = gpd.clip(capa, municipio).explode(index_parts=False)
    capa = capa[capa.geom_type == "Polygon"].copy()
    capa["geometry"] = capa.geometry.make_valid()
    capa = capa[capa.geom_type == "Polygon"]

    # Pendiente media de cada polígono.
    capa = capa.reset_index(drop=True)
    etiquetas = rasterize(((g, i + 1) for i, g in enumerate(capa.geometry)), out_shape=pendiente.shape,
                          transform=transformacion, fill=0, dtype="int32")
    medias = ndimage.mean(pendiente, labels=etiquetas, index=np.arange(1, len(capa) + 1))
    capa["pendiente_media_grados"] = np.round(medias, 1)
    capa["pendiente_media_grados"] = capa["pendiente_media_grados"].fillna(
        capa["clase"].map(lambda c: (CLASES_PENDIENTE[c - 1][0] + min(CLASES_PENDIENTE[c - 1][1], 45)) / 2))
    capa["rango"] = capa["clase"].map(lambda c: CLASES_PENDIENTE[c - 1][2])
    capa["area_ha"] = (capa.to_crs("EPSG:2201").area / 1e4).round(2)
    capa = capa[capa["area_ha"] > 0.01]
    capa["fuente"] = FUENTE
    capa["licencia"] = LICENCIA
    capa = capa[["clase", "rango", "pendiente_media_grados", "area_ha", "fuente", "licencia", "geometry"]]
    return capa.to_crs("EPSG:4326").sort_values(["clase", "area_ha"], ascending=[True, False]).reset_index(drop=True)


def guardar_raster(valores, transformacion, municipio, ruta, decimales, remuestreo, paso=1 / 3600):
    """Guarda un ráster en EPSG:4326 (por defecto, grilla de 1 segundo de arco), recortado al municipio."""
    oeste, sur, este, norte = gpd.GeoSeries([municipio], crs=CRS_TRABAJO).to_crs("EPSG:4326").total_bounds
    oeste, norte = np.floor(oeste / paso) * paso, np.ceil(norte / paso) * paso
    ancho, alto = int(np.ceil((este - oeste) / paso)), int(np.ceil((norte - sur) / paso))
    destino_t = from_origin(oeste, norte, paso, paso)
    destino = np.full((alto, ancho), np.nan, dtype="float32")
    reproject(valores, destino, src_transform=transformacion, src_crs=CRS_TRABAJO, src_nodata=np.nan,
              dst_transform=destino_t, dst_crs="EPSG:4326", dst_nodata=np.nan, resampling=remuestreo)
    limite = gpd.GeoSeries([municipio], crs=CRS_TRABAJO).to_crs("EPSG:4326")[0]
    destino[geometry_mask([limite], destino.shape, destino_t)] = np.nan
    escala = 10 ** decimales
    enteros = np.where(np.isnan(destino), -32768, np.round(destino * escala)).astype("int16")
    perfil = {"driver": "GTiff", "height": alto, "width": ancho, "count": 1, "dtype": "int16",
              "crs": "EPSG:4326", "transform": destino_t, "nodata": -32768, "compress": "deflate",
              "predictor": 2, "tiled": True, "blockxsize": 256, "blockysize": 256}
    with rasterio.open(ruta, "w", **perfil) as dst:
        dst.write(enteros, 1)
        if decimales:
            dst.scales = (1 / escala,)  # QGIS y GDAL multiplican por este factor al leer
        dst.update_tags(licencia=LICENCIA, fuente=FUENTE)


def actualizar_fecha(carpeta):
    paquete = carpeta / "datapackage.json"
    if paquete.exists():
        datos = json.loads(paquete.read_text(encoding="utf-8"))
        datos["descargado"] = datetime.date.today().isoformat()
        paquete.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        aplicar(carpeta)  # guarda en el GeoPackage el estilo para QGIS


def main():
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    municipio = limite_municipal(CRS_TRABAJO)
    print("Leyendo el DEM de Copernicus...", flush=True)
    dem, transformacion = leer_dem(municipio.buffer(MARGEN_M).bounds, CELDA_M, CRS_TRABAJO)
    dentro = ~geometry_mask([municipio], dem.shape, transformacion)
    print(f"  elevación en Junín: {np.nanmin(dem[dentro]):.0f} a {np.nanmax(dem[dentro]):.0f} m")

    print("Calculando pendiente y orientación...", flush=True)
    pendiente, orientacion = pendiente_y_orientacion(dem)

    print("Trazando curvas de nivel...", flush=True)
    curvas = curvas_de_nivel(dem, transformacion, municipio)
    CURVAS.mkdir(parents=True, exist_ok=True)
    curvas.to_file(CURVAS / "junin_curvas_nivel.geojson", driver="GeoJSON")
    curvas.to_file(CURVAS / "junin_curvas_nivel.gpkg", driver="GPKG", layer="curvas_nivel")
    print(f"  {len(curvas)} curvas, {curvas['longitud_m'].sum() / 1000:.0f} km")

    print("Clasificando la pendiente...", flush=True)
    zonas = zonas_de_pendiente(pendiente, transformacion, municipio)
    PENDIENTES.mkdir(parents=True, exist_ok=True)
    zonas.to_file(PENDIENTES / "junin_pendientes.geojson", driver="GeoJSON")
    zonas.to_file(PENDIENTES / "junin_pendientes.gpkg", driver="GPKG", layer="pendientes")
    total = zonas["area_ha"].sum()
    print(f"  {len(zonas)} polígonos")
    for (clase, rango), ha in zonas.groupby(["clase", "rango"])["area_ha"].sum().items():
        print(f"    {rango:<26} {ha / 100:7.1f} km²  {100 * ha / total:5.1f} %")
    print(f"  pendiente media del municipio: {np.nanmean(pendiente[dentro]):.1f}°")
    vale = dentro & (orientacion >= 0)
    rumbos = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"]
    sector = (((orientacion[vale] + 22.5) % 360) // 45).astype(int)
    print("  orientación de las laderas: " + ", ".join(
        f"{r} {100 * np.mean(sector == k):.0f} %" for k, r in enumerate(rumbos)))

    print("Guardando los rásters...", flush=True)
    guardar_raster(dem, transformacion, municipio, PENDIENTES / "junin_elevacion_m.tif", 0, Resampling.bilinear)
    guardar_raster(pendiente, transformacion, municipio, PENDIENTES / "junin_pendiente_grados.tif", 1,
                   Resampling.bilinear)
    guardar_raster(orientacion, transformacion, municipio, PENDIENTES / "junin_orientacion_grados.tif", 0,
                   Resampling.nearest)

    for carpeta in (CURVAS, PENDIENTES):
        actualizar_fecha(carpeta)


if __name__ == "__main__":
    main()
