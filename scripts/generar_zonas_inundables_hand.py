"""
Estima las zonas que podrían inundarse en el municipio Junín (Táchira,
Venezuela) con el índice HAND ("altura sobre el drenaje más cercano"), a
partir del modelo de elevación Copernicus DEM GLO-30 y los ríos de
OpenStreetMap.

ES UNA ESTIMACIÓN, NO UN MAPA OFICIAL DE RIESGO. Ver el LEEME del conjunto.

Uso (desde la raíz del repositorio):
    pip install -r requirements.txt
    python scripts/generar_zonas_inundables_hand.py

Qué es HAND: para cada punto del terreno, se sigue el camino que tomaría el
agua cuesta abajo hasta llegar a un río, y se mide cuántos metros más alto está
ese punto que el río donde desemboca. Un terreno 1 m por encima del río se
inunda con una crecida pequeña; uno 15 m por encima, casi nunca.

Qué hace, paso a paso:
    1. Lee el DEM de Copernicus (30 m) con un margen de MARGEN_HIDROLOGIA_M
       alrededor de Junín y lo pasa a una grilla de CELDA_M metros en UTM 18N.
    2. "Graba" los ríos de OpenStreetMap en el DEM (los baja PROFUNDIDAD_GRABADO_M)
       para que el agua siga el cauce real y no uno desviado por errores del modelo.
    3. Rellena hoyos y zonas planas y calcula hacia dónde corre el agua en cada
       celda (método D8, librería pysheds).
    4. Calcula HAND: la diferencia de altura entre cada celda y la celda de río
       de OpenStreetMap a la que drena (sobre el DEM sin grabar).
    5. Clasifica en tres niveles (CLASES_HAND), une las manchas de menos de
       MIN_HA a sus vecinas, las convierte en polígonos, las recorta con el
       límite municipal de OpenStreetMap y cuenta las edificaciones de cada zona.

Licencia de esta capa: ODbL 1.0, porque usa los ríos y el límite municipal de
OpenStreetMap (© colaboradores de OpenStreetMap, ODbL 1.0.
https://www.openstreetmap.org/copyright). Además lleva el aviso obligatorio de
Copernicus: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and
© Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the
European Union and ESA; all rights reserved.
"""
import datetime
import json
import tempfile
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from pysheds.grid import Grid
from pysheds.sview import Raster, ViewFinder
from rasterio.features import geometry_mask, rasterize, shapes, sieve
from scipy import ndimage
from shapely.geometry import shape

# pysheds 0.5 todavía usa np.in1d, que NumPy eliminó en sus versiones recientes.
if not hasattr(np, "in1d"):
    np.in1d = np.isin

from aplicar_estilos import aplicar
from comun import RAIZ, leer_dem, limite_municipal
from generar_relieve_copernicus_dem import guardar_raster

CRS_TRABAJO = "EPSG:32618"  # UTM 18N
RIOS = RAIZ / "datos" / "hidrografia" / "rios-osm" / "junin_rios_osm.geojson"
EDIFICACIONES = RAIZ / "datos" / "edificaciones" / "edificaciones-google-osm" / "junin_edificaciones_google.gpkg"
CARPETA = RAIZ / "datos" / "riesgos" / "zonas-inundables-hand-osm"
NOMBRE = "junin_zonas_inundables_hand"

# --- Parámetros (ajústalos y vuelve a correr el script) ---
CELDA_M = 10  # grilla fina para que los bordes de las zonas no salgan en escalones de 30 m
MARGEN_HIDROLOGIA_M = 5000  # margen para contar el agua que llega desde fuera
PROFUNDIDAD_GRABADO_M = 10  # cuánto se bajan los ríos de OSM en el DEM
# Tipos de cauce de OSM que se usan como drenaje (los canales y desagües no).
TIPOS_DRENAJE = {"river", "stream"}
# Niveles de HAND en metros (desde, hasta, nivel, descripción).
CLASES_HAND = [
    (0, 2, "alta", "0 a 2 m sobre el río: se inundaría con crecidas frecuentes"),
    (2, 5, "media", "2 a 5 m sobre el río: se inundaría con crecidas fuertes"),
    (5, 10, "baja", "5 a 10 m sobre el río: solo con crecidas extraordinarias"),
]
MIN_HA = 0.2  # manchas más pequeñas se unen a la zona vecina

LICENCIA = "ODbL 1.0, © colaboradores de OpenStreetMap"
FUENTE = "Copernicus DEM GLO-30 y ríos de OpenStreetMap (índice HAND)"


def main():
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    municipio = limite_municipal(CRS_TRABAJO)
    print("Leyendo el DEM de Copernicus...", flush=True)
    dem, transformacion = leer_dem(municipio.buffer(MARGEN_HIDROLOGIA_M).bounds, CELDA_M, CRS_TRABAJO)
    print(f"  grilla de {dem.shape[1]} x {dem.shape[0]} celdas de {CELDA_M} m", flush=True)

    rios = gpd.read_file(RIOS).to_crs(CRS_TRABAJO)
    rios = rios[rios["waterway"].isin(TIPOS_DRENAJE)]
    es_rio = rasterize(((g, 1) for g in rios.geometry), out_shape=dem.shape, transform=transformacion,
                       fill=0, dtype="uint8", all_touched=True).astype(bool)
    print(f"  {len(rios)} tramos de río de OSM ({rios.length.sum() / 1000:.0f} km)")
    grabado = np.where(es_rio, dem - PROFUNDIDAD_GRABADO_M, dem)

    with tempfile.TemporaryDirectory() as tmp:
        perfil = {"driver": "GTiff", "height": dem.shape[0], "width": dem.shape[1], "count": 1,
                  "dtype": "float32", "crs": CRS_TRABAJO, "transform": transformacion, "nodata": -9999}
        rutas = {}
        for nombre, valores in (("grabado", grabado), ("dem", dem)):
            rutas[nombre] = Path(tmp) / f"{nombre}.tif"
            with rasterio.open(rutas[nombre], "w", **perfil) as dst:
                dst.write(np.nan_to_num(valores, nan=-9999).astype("float32"), 1)
        grid = Grid.from_raster(str(rutas["grabado"]))
        dem_grabado = grid.read_raster(str(rutas["grabado"]))
        dem_original = grid.read_raster(str(rutas["dem"]))

    print("Calculando la dirección del flujo (tarda unos minutos)...", flush=True)
    condicionado = grid.resolve_flats(grid.fill_depressions(grid.fill_pits(dem_grabado)))
    direccion = grid.flowdir(condicionado)
    print("Calculando HAND...", flush=True)
    # La altura se mide sobre el DEM original (sin grabar ni rellenar), para no
    # inventar diferencias. Las celdas que no drenan a ningún río de OSM quedan sin valor.
    mascara_rios = Raster(es_rio, viewfinder=ViewFinder(affine=dem_original.affine, shape=dem_original.shape,
                                                        crs=dem_original.crs, nodata=False))
    hand = np.array(grid.compute_hand(direccion, dem_original, mascara_rios), dtype="float32")
    hand[hand < 0] = 0
    hand[~np.isfinite(hand)] = np.nan

    dentro = ~geometry_mask([municipio], dem.shape, transformacion)
    print(f"  {np.isfinite(hand[dentro]).mean() * 100:.0f} % del municipio drena a un río de OSM")

    clases = np.zeros(dem.shape, dtype="uint8")
    for n, (desde, hasta, _, _) in enumerate(CLASES_HAND, start=1):
        clases[(hand >= desde) & (hand < hasta)] = n
    clases[~(~geometry_mask([municipio.buffer(CELDA_M * 3)], dem.shape, transformacion))] = 0
    clases = sieve(clases, size=int(MIN_HA * 1e4 / CELDA_M**2), connectivity=8)

    # Cada celda se asigna al río más cercano, para que las zonas de ríos distintos
    # queden en polígonos separados y cada una diga a qué río pertenece.
    nombres = [""] + sorted({n for n in rios["nombre"].fillna("") if n})
    codigo_rio = rios["nombre"].fillna("").map(nombres.index)
    etiqueta_rio = rasterize(((g, c + 1) for g, c in zip(rios.geometry, codigo_rio)), out_shape=dem.shape,
                             transform=transformacion, fill=0, dtype="int32", all_touched=True)
    _, (fi, co) = ndimage.distance_transform_edt(etiqueta_rio == 0, return_indices=True)
    rio_cercano = etiqueta_rio[fi, co] - 1  # índice en la lista de nombres
    combinado = np.where(clases > 0, clases.astype("int32") * 1000 + rio_cercano, 0).astype("int32")
    poligonos = [{"clase": int(v) // 1000, "rio_cercano": nombres[int(v) % 1000], "geometry": shape(g)}
                 for g, v in shapes(combinado, mask=combinado > 0, transform=transformacion, connectivity=8)]
    capa = gpd.GeoDataFrame(poligonos, crs=CRS_TRABAJO)
    capa = gpd.clip(capa, municipio).explode(index_parts=False)
    capa = capa[capa.geom_type == "Polygon"].copy()
    capa["geometry"] = capa.geometry.make_valid()
    capa = capa[capa.geom_type == "Polygon"].reset_index(drop=True)

    etiquetas = rasterize(((g, i + 1) for i, g in enumerate(capa.geometry)), out_shape=dem.shape,
                          transform=transformacion, fill=0, dtype="int32")
    capa["hand_medio_m"] = np.round(ndimage.mean(np.nan_to_num(hand), labels=etiquetas,
                                                 index=np.arange(1, len(capa) + 1)), 1)
    capa["susceptibilidad"] = capa["clase"].map(lambda c: CLASES_HAND[c - 1][2])
    capa["descripcion"] = capa["clase"].map(lambda c: CLASES_HAND[c - 1][3])
    capa["area_ha"] = (capa.to_crs("EPSG:2201").area / 1e4).round(2)
    capa = capa[capa["area_ha"] >= 0.05].copy()

    # Edificaciones (centroides) dentro de cada zona.
    edificios = gpd.read_file(EDIFICACIONES, layer="edificaciones_google").to_crs(CRS_TRABAJO)
    centros = gpd.GeoDataFrame(geometry=edificios.geometry.representative_point(), crs=CRS_TRABAJO)
    unidos = gpd.sjoin(centros, capa[["geometry"]], predicate="within")
    capa["edificaciones"] = unidos.groupby("index_right").size().reindex(capa.index).fillna(0).astype(int)

    capa["fuente"] = FUENTE
    capa["licencia"] = LICENCIA
    capa = capa[["clase", "susceptibilidad", "descripcion", "hand_medio_m", "area_ha", "edificaciones",
                 "rio_cercano", "fuente", "licencia", "geometry"]]
    capa = capa.to_crs("EPSG:4326").sort_values(["clase", "area_ha"], ascending=[True, False]).reset_index(drop=True)

    CARPETA.mkdir(parents=True, exist_ok=True)
    capa.to_file(CARPETA / f"{NOMBRE}.geojson", driver="GeoJSON")
    capa.to_file(CARPETA / f"{NOMBRE}.gpkg", driver="GPKG", layer="zonas_inundables_hand")
    # El ráster HAND se guarda hasta 30 m sobre el río (más arriba no interesa para inundaciones).
    hand_raster = np.where(hand <= 30, hand, np.nan)
    guardar_raster(hand_raster, transformacion, municipio, CARPETA / "junin_hand_m.tif", 1,
                   rasterio.enums.Resampling.bilinear, paso=1 / 10800)  # 1/3 de segundo, unos 10 m

    print(f"Zonas: {len(capa)} polígonos")
    for (clase, nivel), g in capa.groupby(["clase", "susceptibilidad"]):
        print(f"  {nivel:<6} {g['area_ha'].sum() / 100:6.2f} km²  {g['edificaciones'].sum():6d} edificaciones")
    print("Edificaciones por río y nivel:")
    tabla = capa.pivot_table(index="rio_cercano", columns="susceptibilidad", values="edificaciones",
                             aggfunc="sum", fill_value=0)
    tabla = tabla.loc[tabla.sum(axis=1).sort_values(ascending=False).index].head(10)
    print(tabla.rename(index=lambda r: r or "(sin nombre)").to_string())
    paquete = CARPETA / "datapackage.json"
    if paquete.exists():
        datos = json.loads(paquete.read_text(encoding="utf-8"))
        datos["descargado"] = datetime.date.today().isoformat()
        paquete.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        aplicar(CARPETA)  # guarda en el GeoPackage el estilo para QGIS


if __name__ == "__main__":
    main()
