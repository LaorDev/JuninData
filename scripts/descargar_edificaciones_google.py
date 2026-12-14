"""
Descarga las edificaciones del municipio Junín (Táchira, Venezuela) detectadas
con aprendizaje automático (ML) por Google Open Buildings v3, las revisa contra
imágenes de satélite y las guarda en GeoJSON y GeoPackage (EPSG:4326).

Uso (desde la raíz del repositorio):
    pip install -r requirements.txt
    python scripts/descargar_edificaciones_google.py

Qué hace, paso a paso:
    1. Lee el límite municipal de OpenStreetMap (datos/limites/municipio-osm),
       más exacto que el de Provita.
    2. Descarga, sin guardarlo en disco, el archivo de Open Buildings v3 de la
       celda S2 que cubre Junín (unos 125 MB comprimidos) y se queda con los
       edificios cuyo centro cae dentro del municipio.
    3. Cruza cada edificio con dos fuentes satelitales independientes:
       a) Open Buildings 2.5D Temporal 2023: otro modelo de Google que, a partir
          de imágenes Sentinel-2 de 2023, estima en cada punto la probabilidad de
          que haya un edificio («presencia») y su altura.
       b) Una imagen Sentinel-2 sin nubes de 2025-2026 (scripts/imagen_sentinel2.py),
          de la que se calcula el NDVI (índice de vegetación).
    4. Une las piezas de un mismo edificio grande (por ejemplo, la iglesia de
       Rubio salía en 7 polígonos): piezas que se tocan y miden 9 m o más de
       alto se unen en una sola. Las casas normales de Junín miden menos de 8 m
       (el 99 %), así que no se unen las casas pegadas de una cuadra.
    5. Las piezas de menos de AREA_MINIMA_M2 que tocan otro edificio se le
       suman; las que están solas se eliminan (bancas, estatuas, kioscos).
    6. Elimina las detecciones que ninguna de las dos fuentes satelitales
       confirma (ver la función verificar()).
    7. Calcula el área en EPSG:2201 (REGVEN / UTM 18N) y escribe la capa.

No usa nada de OpenStreetMap ni de Google Maps.

Licencia de los datos: ODbL 1.0. La capa se recorta con el límite municipal de
OpenStreetMap, así que se publica con ODbL (Google ofrece Open Buildings también
con ODbL).
Cítalos así:
    © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright
    Edificaciones: Google Open Buildings v3 y 2.5D Temporal, revisadas por
    JuninData. Contains modified Copernicus Sentinel data 2025-2026.
"""
import csv
import datetime
import gzip
import io
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.windows import from_bounds
import shapely
from shapely import wkt
from shapely.geometry import MultiPolygon

from aplicar_estilos import aplicar
from comun import limite_municipal

RAIZ = Path(__file__).resolve().parent.parent
CARPETA = RAIZ / "datos" / "edificaciones" / "edificaciones-google-osm"
NOMBRE = "junin_edificaciones_google"
IMAGEN_S2 = RAIZ / "_imagenes" / "sentinel2_junin.tif"

# --- Open Buildings v3 (polígonos) ---
# Los archivos están partidos por celdas S2 de nivel 6. Todos los edificios de
# Junín están en la celda 8e67 (comprobado en 2026-12). Para otro municipio, las
# celdas se calculan con la librería s2sphere (RegionCoverer de nivel 6).
URL_V3 = "https://storage.googleapis.com/open-buildings-data/v3/polygons_s2_level_6_gzip_no_header/{}_buildings.csv.gz"
CELDAS_S2 = ["8e67"]
COLUMNAS = ["latitud", "longitud", "area_m2_google", "confianza", "geometria", "plus_code"]
CONFIANZA_MINIMA = 0.65  # el umbral más bajo que publica Google

# --- Open Buildings 2.5D Temporal (raster de 0,5 m, aquí leído a 4 m) ---
URL_TEMPORAL = "https://storage.googleapis.com/open-buildings-temporal-data/v1/"
MANIFIESTOS = ["89", "8f"]  # índices de las celdas S2 en UTM 18N que tocan Junín
ANIO_TEMPORAL = 2023
RESOLUCION_M = 4  # la resolución efectiva del modelo es de unos 4 m

# --- Reglas de limpieza (ajústalas y vuelve a correr el script) ---
AREA_MINIMA_M2 = 20  # menos que esto: banca, estatua, kiosco o ruido
ALTURA_EDIFICIO_GRANDE_M = 9  # piezas que se tocan y miden esto o más se unen
SEPARACION_M = 0.5  # dos piezas «se tocan» si están a menos de esta distancia
PRESENCIA_MINIMA = 0.2  # por debajo, el modelo de 2023 no ve edificio ahí
CONFIANZA_SEGURA = 0.75  # con esta confianza no se descarta aunque no se confirme
NDVI_VEGETACION = 0.65  # NDVI más alto que esto es vegetación densa

LICENCIA = "ODbL 1.0, © colaboradores de OpenStreetMap"


def leer_celda(celda, caja):
    """Lee una celda en streaming y devuelve las filas que caen dentro de la caja."""
    oeste, sur, este, norte = caja
    filas = []
    print(f"Descargando Open Buildings v3, celda {celda}...", flush=True)
    with urllib.request.urlopen(URL_V3.format(celda), timeout=300) as r:
        texto = io.TextIOWrapper(gzip.GzipFile(fileobj=r), encoding="utf-8")
        for fila in csv.reader(texto):
            lat, lon = float(fila[0]), float(fila[1])
            if sur <= lat <= norte and oeste <= lon <= este and float(fila[3]) >= CONFIANZA_MINIMA:
                filas.append(dict(zip(COLUMNAS, fila)))
    print(f"  {len(filas)} edificios dentro de la caja de Junín")
    return filas


def leer_temporal(caja_utm):
    """
    Arma un mosaico de Open Buildings Temporal sobre la caja (en EPSG:32618).
    Devuelve (presencia, altura, transformación) en una grilla de RESOLUCION_M.
    """
    x0, y0, x1, y1 = caja_utm
    r = RESOLUCION_M
    ancho, alto = int((x1 - x0) / r) + 1, int((y1 - y0) / r) + 1
    mosaico = np.full((2, alto, ancho), np.nan, dtype="float32")
    print(f"Leyendo Open Buildings Temporal {ANIO_TEMPORAL}...", flush=True)
    for token in MANIFIESTOS:
        url = f"{URL_TEMPORAL}manifests/{token}_EPSG_32618_{ANIO_TEMPORAL}_06_30.json"
        manifiesto = json.load(urllib.request.urlopen(url, timeout=120))
        prefijo = manifiesto["uriPrefix"].replace("gs://open-buildings-temporal-data/v1/", "")
        for conjunto in manifiesto["tilesets"]:
            for fuente in conjunto["sources"]:
                a = fuente["affineTransform"]
                tx0, ty1 = a["translateX"], a["translateY"]
                tx1, ty0 = tx0 + a["scaleX"] * fuente["dimensions"]["width"], ty1 + a["scaleY"] * fuente["dimensions"]["height"]
                if tx0 >= x1 or tx1 <= x0 or ty0 >= y1 or ty1 <= y0:
                    continue  # este mosaico no toca Junín
                # Parte de la grilla de salida que cubre este mosaico.
                c0, c1 = int((max(tx0, x0) - x0) / r), int((min(tx1, x1) - x0) / r)
                f0, f1 = int((y1 - min(ty1, y1)) / r), int((y1 - max(ty0, y0)) / r)
                with rasterio.open(URL_TEMPORAL + prefijo + fuente["uris"][0]) as src:
                    ventana = from_bounds(x0 + c0 * r, y1 - f1 * r, x0 + c1 * r, y1 - f0 * r, src.transform)
                    # Bandas: 1 conteo fraccional, 2 altura, 3 presencia. Se promedian a 4 m.
                    datos = src.read([3, 2], window=ventana, out_shape=(2, f1 - f0, c1 - c0),
                                     resampling=Resampling.average, boundless=True, fill_value=-99)
                datos = np.where(datos < 0, np.nan, datos)
                parte = mosaico[:, f0:f1, c0:c1]
                mosaico[:, f0:f1, c0:c1] = np.where(np.isnan(parte), datos, parte)
    return mosaico[0], mosaico[1], from_origin(x0, y1, r, r)


def muestrear(raster, transformacion, puntos):
    """Valor del raster en cada punto (NaN si cae fuera)."""
    col = ((puntos.x - transformacion.c) / transformacion.a).astype(int)
    fila = ((puntos.y - transformacion.f) / transformacion.e).astype(int)
    dentro = (fila >= 0) & (fila < raster.shape[0]) & (col >= 0) & (col < raster.shape[1])
    valores = np.full(len(puntos), np.nan)
    valores[dentro] = raster[fila[dentro], col[dentro]]
    return valores


def leer_ndvi(puntos_4326):
    """NDVI de la imagen Sentinel-2 sin nubes en cada punto. La crea si no existe."""
    if not IMAGEN_S2.exists():
        print("No existe la imagen Sentinel-2; se crea ahora (tarda unos minutos)...", flush=True)
        subprocess.run([sys.executable, str(RAIZ / "scripts" / "imagen_sentinel2.py")], check=True)
    with rasterio.open(IMAGEN_S2) as src:
        puntos = puntos_4326.to_crs(src.crs)
        rojo = src.read(2).astype("float32")
        nir = src.read(3).astype("float32")
        ndvi = np.where(rojo + nir > 0, (nir - rojo) / (nir + rojo + 1e-6), np.nan)
        return muestrear(ndvi, src.transform, puntos)


def grupos_que_se_tocan(capa, seleccion):
    """Numera los grupos de polígonos de 'seleccion' que se tocan entre sí."""
    sub = capa[seleccion]
    unidos = gpd.GeoDataFrame(geometry=[sub.buffer(SEPARACION_M / 2).union_all()], crs=capa.crs)
    unidos = unidos.explode(index_parts=False).reset_index(drop=True)
    puntos = gpd.GeoDataFrame(geometry=sub.representative_point(), crs=capa.crs)
    cruce = gpd.sjoin(puntos, unidos, predicate="within")
    return cruce["index_right"]


def cerrar_huecos(geometria):
    """Une piezas separadas por una rendija: crece medio hueco y vuelve a encoger."""
    return geometria.buffer(SEPARACION_M / 2, join_style="mitre").buffer(-SEPARACION_M / 2, join_style="mitre")


def limpiar_geometria(geometria):
    """Corrige geometrías inválidas y deja un Polygon cuando el edificio tiene una sola parte."""
    geometria = shapely.make_valid(geometria, method="structure", keep_collapsed=False)
    partes = [g for g in getattr(geometria, "geoms", [geometria]) if g.geom_type == "Polygon" and g.area > 0]
    return partes[0] if len(partes) == 1 else MultiPolygon(partes)


def unir_edificios_grandes(capa):
    """Une las piezas altas que se tocan (iglesias, galpones, edificios partidos)."""
    altas = capa["altura_m"] >= ALTURA_EDIFICIO_GRANDE_M
    capa["grupo"] = -1 - np.arange(len(capa))  # cada pieza en su propio grupo
    if altas.any():
        capa.loc[altas, "grupo"] = grupos_que_se_tocan(capa, altas).reindex(capa.index[altas]).values
    capa["piezas_unidas"] = capa.groupby("grupo")["grupo"].transform("size")
    unidas = capa.dissolve(by="grupo", aggfunc={
        "plus_code": "first", "confianza": "max", "altura_m": "max", "presencia_2023": "max",
        "ndvi": "mean", "piezas_unidas": "first"})
    varias = unidas["piezas_unidas"] > 1
    unidas.loc[varias, "geometry"] = unidas.loc[varias, "geometry"].map(cerrar_huecos)
    return unidas.reset_index(drop=True)


def absorber_piezas_pequenas(capa):
    """Las piezas pequeñas que tocan otro edificio se le suman; las solas se eliminan."""
    capa["area_tmp"] = capa.area
    pequenas = capa[capa["area_tmp"] < AREA_MINIMA_M2]
    grandes = capa[capa["area_tmp"] >= AREA_MINIMA_M2]
    cerca = gpd.sjoin_nearest(pequenas[["geometry"]], grandes[["geometry"]],
                              max_distance=SEPARACION_M, distance_col="distancia")
    cerca = cerca[~cerca.index.duplicated()]
    for i_pequena, i_grande in cerca["index_right"].items():
        juntas = grandes.loc[i_grande, "geometry"].union(pequenas.loc[i_pequena, "geometry"])
        grandes.loc[i_grande, "geometry"] = cerrar_huecos(juntas)
        grandes.loc[i_grande, "piezas_unidas"] += 1
    print(f"  {len(cerca)} piezas pequeñas sumadas a un edificio vecino; "
          f"{len(pequenas) - len(cerca)} eliminadas por estar solas")
    return grandes.drop(columns="area_tmp")


def verificar(capa):
    """
    Clasifica cada edificio según lo que confirman los satélites:
      'alta'      confianza >= 0,75 y el modelo de 2023 ve un edificio (presencia >= 0,5)
      'media'     una de las dos fuentes lo confirma
      'descartada' ni la confianza ni el modelo de 2023 lo confirman, o está en
                   vegetación densa (NDVI alto) sin presencia en 2023
    """
    seguro = capa["confianza"] >= CONFIANZA_SEGURA
    visto = capa["presencia_2023"] >= PRESENCIA_MINIMA
    vegetacion = (capa["ndvi"] > NDVI_VEGETACION) & (capa["presencia_2023"] < 0.5)
    estado = np.where(seguro & (capa["presencia_2023"] >= 0.5), "alta", "media")
    estado = np.where((~seguro & ~visto) | (vegetacion & ~seguro), "descartada", estado)
    return pd.Series(estado, index=capa.index)


def main():
    municipio = limite_municipal("EPSG:4326")
    filas = []
    for celda in CELDAS_S2:
        filas += leer_celda(celda, municipio.bounds)
    if not filas:
        sys.exit("No se encontró ningún edificio. ¿Cambió la estructura de Open Buildings?")

    tabla = pd.DataFrame(filas)
    centros = gpd.points_from_xy(tabla["longitud"].astype(float), tabla["latitud"].astype(float))
    tabla = tabla[centros.within(municipio)].reset_index(drop=True)
    capa = gpd.GeoDataFrame(
        {"plus_code": tabla["plus_code"], "confianza": tabla["confianza"].astype(float).round(4)},
        geometry=tabla["geometria"].map(wkt.loads), crs="EPSG:4326")
    capa["geometry"] = capa.geometry.make_valid()
    print(f"Edificios de Open Buildings v3 en Junín: {len(capa)}")

    # Cruce con las fuentes satelitales (en UTM 18N, la zona de Junín).
    puntos = capa.representative_point()
    utm = capa.to_crs("EPSG:32618")
    presencia, altura, transformacion = leer_temporal(utm.total_bounds + np.array([-50, -50, 50, 50]))
    puntos_utm = puntos.to_crs("EPSG:32618")
    utm["presencia_2023"] = muestrear(presencia, transformacion, puntos_utm).round(3)
    utm["altura_m"] = muestrear(altura, transformacion, puntos_utm).round(1)
    utm["ndvi"] = leer_ndvi(puntos).round(3)

    # Limpieza (todo en metros, en EPSG:2201).
    capa = utm.to_crs("EPSG:2201")
    print("Uniendo piezas de edificios grandes...", flush=True)
    capa = unir_edificios_grandes(capa)
    print(f"  quedan {len(capa)} edificios")
    capa = absorber_piezas_pequenas(capa)
    capa["verificacion"] = verificar(capa)
    descartadas = capa["verificacion"] == "descartada"
    print(f"  {descartadas.sum()} descartadas porque los satélites no las confirman")
    capa = capa[~descartadas].copy()

    capa["geometry"] = capa.geometry.map(limpiar_geometria)
    capa["area_m2"] = capa.area.round(1)
    capa["fuente"] = "Google Open Buildings v3; verificación con Open Buildings Temporal 2023 y Sentinel-2"
    capa["licencia"] = LICENCIA
    capa = capa[["plus_code", "confianza", "area_m2", "altura_m", "presencia_2023", "ndvi",
                 "piezas_unidas", "verificacion", "fuente", "licencia", "geometry"]]
    capa["piezas_unidas"] = capa["piezas_unidas"].astype(int)
    capa = capa.to_crs("EPSG:4326").sort_values("plus_code").reset_index(drop=True)
    # Al reproyectar, algún vértice puede moverse y cruzarse: se corrige otra vez.
    capa["geometry"] = capa.geometry.map(limpiar_geometria)
    capa = capa[~capa.geometry.is_empty].reset_index(drop=True)

    CARPETA.mkdir(parents=True, exist_ok=True)
    capa.to_file(CARPETA / f"{NOMBRE}.geojson", driver="GeoJSON")
    capa.to_file(CARPETA / f"{NOMBRE}.gpkg", driver="GPKG", layer="edificaciones_google")

    # Resumen para el LEEME.
    print(f"Edificios finales en Junín: {len(capa)}")
    print(f"Área total construida: {capa['area_m2'].sum() / 1e6:.2f} km²")
    print(capa["verificacion"].value_counts().to_string())
    print(f"Edificios formados por varias piezas: {(capa['piezas_unidas'] > 1).sum()}")
    paquete = CARPETA / "datapackage.json"
    if paquete.exists():
        datos = json.loads(paquete.read_text(encoding="utf-8"))
        datos["descargado"] = datetime.date.today().isoformat()
        paquete.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
    aplicar(CARPETA)  # guarda en el GeoPackage el estilo para QGIS
