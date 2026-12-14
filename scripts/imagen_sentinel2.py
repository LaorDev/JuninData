"""
Arma una imagen Sentinel-2 de Junín sin nubes, mezclando varias fechas, para
revisar las capas de edificaciones y cauces contra lo que se ve desde el
satélite.

Uso (desde la raíz del repositorio):
    python scripts/imagen_sentinel2.py

Escribe _imagenes/sentinel2_junin.tif (no se sube a Git: está en .gitignore).
Los scripts de edificaciones y cauces la crean solos si no existe.

Cómo funciona:
    1. Busca en el archivo público de Sentinel-2 en AWS (formato COG, nivel
       L2A, ya corregido de la atmósfera) las escenas de la cuadrícula 18NYP,
       que cubre todo Junín, en la época seca (diciembre a marzo).
    2. Con la banda SCL (clasificación de escena que trae cada imagen) mide qué
       parte de Junín está tapada por nubes o sombras, y se queda con las
       escenas que tengan menos de MAX_NUBES.
    3. En cada píxel toma la mediana de las fechas en que estaba despejado.
       Así desaparecen casi todas las nubes.

Bandas que guarda (10 m, reflectancia x 10000): B03 verde, B04 rojo,
B08 infrarrojo cercano, B11 infrarrojo de onda corta (remuestreada de 20 m).

Licencia: Copernicus Sentinel, libre y gratuita. Toda capa derivada debe decir
«Contains modified Copernicus Sentinel data [años]».
"""
import re
import warnings
import urllib.request
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "_imagenes" / "sentinel2_junin.tif"

BUCKET = "https://sentinel-cogs.s3.us-west-2.amazonaws.com"
CUADRICULA = "18/N/YP"
ANIOS = [2025, 2026]
MESES = [1, 2, 3, 12]  # época seca en los Andes tachirenses
MAX_NUBES = 0.70  # se aceptan escenas con hasta 70 % de Junín nublado
# Caja de Junín con un margen de unos 2 km (oeste, sur, este, norte).
CAJA = (-72.47, 7.39, -72.26, 7.81)
BANDAS = ["B03", "B04", "B08", "B11"]
# Clases de la banda SCL que se consideran «despejado»: 4 vegetación,
# 5 suelo desnudo, 6 agua.
DESPEJADO = [4, 5, 6]


def listar_escenas():
    escenas = []
    for anio in ANIOS:
        for mes in MESES:
            url = f"{BUCKET}/?list-type=2&prefix=sentinel-s2-l2a-cogs/{CUADRICULA}/{anio}/{mes}/&delimiter=/"
            with urllib.request.urlopen(url, timeout=60) as r:
                texto = r.read().decode()
            escenas += re.findall(r"<Prefix>([^<]+_L2A/)</Prefix>", texto)
    return escenas


def leer(url, banda_ref=None):
    """Lee la ventana de Junín de una banda; si se da banda_ref, la remuestrea a esa grilla."""
    with rasterio.open(url) as src:
        caja = transform_bounds("EPSG:4326", src.crs, *CAJA)
        ventana = from_bounds(*caja, transform=src.transform).round_offsets().round_lengths()
        if banda_ref is None:
            return src.read(1, window=ventana), src.window_transform(ventana), src.crs
        alto, ancho = banda_ref
        return src.read(1, window=ventana, out_shape=(alto, ancho), resampling=Resampling.nearest)


def main():
    # Los píxeles nublados en todas las fechas dan un aviso de NumPy; se marcan como 0 (sin dato).
    warnings.filterwarnings("ignore", message="All-NaN slice")
    SALIDA.parent.mkdir(exist_ok=True)
    pilas = {b: [] for b in BANDAS}
    fechas = []
    transformacion = crs = forma = None
    for prefijo in listar_escenas():
        base = f"{BUCKET}/{prefijo}"
        if forma is None:
            datos, transformacion, crs = leer(base + "B04.tif")
            forma = datos.shape
        scl = leer(base + "SCL.tif", forma)
        if (scl == 0).mean() > 0.5:
            continue  # esta pasada del satélite no cubre Junín
        despejado = np.isin(scl, DESPEJADO)
        if 1 - despejado.mean() > MAX_NUBES:
            continue
        nombre = prefijo.rstrip("/").split("/")[-1]
        print(f"  usando {nombre}: {despejado.mean():.0%} despejado", flush=True)
        fechas.append(nombre.split("_")[2])
        for b in BANDAS:
            valores = leer(base + f"{b}.tif", forma).astype("float32")
            valores[~despejado] = np.nan
            pilas[b].append(valores)
    if not fechas:
        raise SystemExit("No se encontró ninguna escena despejada.")

    print(f"Mediana de {len(fechas)} fechas...", flush=True)
    perfil = {"driver": "GTiff", "height": forma[0], "width": forma[1], "count": len(BANDAS),
              "dtype": "uint16", "crs": crs, "transform": transformacion, "nodata": 0,
              "compress": "deflate", "tiled": True}
    with rasterio.open(SALIDA, "w", **perfil) as dst:
        for i, b in enumerate(BANDAS, start=1):
            mediana = np.nanmedian(np.stack(pilas[b]), axis=0)
            dst.write(np.nan_to_num(mediana, nan=0).astype("uint16"), i)
            dst.set_band_description(i, b)
        dst.update_tags(fechas=",".join(sorted(fechas)),
                        atribucion=f"Contains modified Copernicus Sentinel data {min(fechas)[:4]}-{max(fechas)[:4]}")
    hueco = (np.nan_to_num(np.nanmedian(np.stack(pilas["B04"]), axis=0)) == 0).mean()
    print(f"Imagen guardada en {SALIDA.relative_to(RAIZ)} ({hueco:.1%} de píxeles sin ningún dato despejado)")


if __name__ == "__main__":
    main()
