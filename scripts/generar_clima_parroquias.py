"""
Arma la serie mensual de lluvia y temperatura del municipio Junín (Táchira,
Venezuela) y de cada una de sus parroquias, desde 1981 hasta el último mes
disponible, y un resumen del clima típico de cada parroquia para el mapa.

Uso (desde la raíz del repositorio):
    pip install -r requirements.txt
    python scripts/generar_clima_parroquias.py                  # descarga y procesa
    python scripts/generar_clima_parroquias.py --solo-descargar # solo baja los datos a _clima/

Fuentes:
    - Lluvia: CHIRPS v2.0 mensual (Climate Hazards Center, UC Santa Barbara),
      celdas de 0,05° (unos 5,5 km). Se lee de los mapas mensuales oficiales
      del CHC (GeoTIFF optimizados para la nube, COG), solo la ventana de
      Junín; si el servidor del CHC no responde, se usa el ERDDAP de NOAA.
      CHIRPS combina imágenes de satélite (infrarrojo) con pluviómetros. Es de
      dominio público (CC0).
    - Temperatura: ERA5-Land (Copernicus Climate Change Service / ECMWF),
      reanálisis de unos 9 km, leído con la API histórica de Open-Meteo. Se pide
      a la elevación media de cada parroquia (calculada con el Copernicus DEM),
      para que Open-Meteo corrija la temperatura según la altura.

Qué hace, paso a paso:
    1. Descarga (y guarda en _clima/, que no se sube a Git) la lluvia mensual de
       todas las celdas de CHIRPS que tocan Junín y la temperatura diaria de un
       punto representativo de cada parroquia.
    2. Lluvia por parroquia: promedio de las celdas de CHIRPS, pesado por la
       parte de cada celda que cae dentro de la parroquia (áreas en EPSG:2201).
    3. Temperatura por parroquia: promedio mensual de la media, la máxima y la
       mínima diarias.
    4. El municipio completo es el promedio de las cuatro parroquias pesado por
       su área.
    5. Guarda la serie mensual en CSV y el resumen del período 1991-2020 (la
       "normal climatológica" de la Organización Meteorológica Mundial) sobre
       los polígonos de las parroquias, en GeoJSON y GeoPackage (EPSG:4326).

Licencia de esta capa: ODbL 1.0, porque usa los polígonos de las parroquias de
OpenStreetMap (© colaboradores de OpenStreetMap, ODbL 1.0.
https://www.openstreetmap.org/copyright). Además se citan CHIRPS (Funk et al.,
2015), ERA5-Land ("Contains modified Copernicus Climate Change Service
information") y Open-Meteo (CC BY 4.0).
"""
import argparse
import csv
import datetime
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CACHE = RAIZ / "_clima"
PARROQUIAS = RAIZ / "datos" / "limites" / "parroquias-osm" / "junin_parroquias_osm.geojson"
CARPETA = RAIZ / "datos" / "clima" / "clima-mensual-chirps-era5-osm"
NOMBRE = "junin_clima"

ANIO_INICIO = 1981  # CHIRPS empieza en 1981
NORMAL = (1991, 2020)  # período de referencia de la OMM

# Caja de Junín con un margen de una celda de CHIRPS (oeste, sur, este, norte).
CAJA = (-72.50, 7.36, -72.23, 7.83)
URL_CHC = "https://data.chc.ucsb.edu/products/CHIRPS/v2.0/global_monthly/cogs/chirps-v2.0.{anio}.{mes:02d}.cog"
URL_ERDDAP = "https://coastwatch.pfeg.noaa.gov/erddap/griddap/chirps20GlobalMonthlyP05.csv"
URL_OPEN_METEO = "https://archive-api.open-meteo.com/v1/archive"
AGENTE = "JuninData/1.0 (datos abiertos del municipio Junin; https://github.com/LaorDev/JuninData)"

MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
LICENCIA = "ODbL 1.0, © colaboradores de OpenStreetMap"


def descargar(url, destino, intentos=6):
    """Descarga una URL a un archivo, reintentando si el servidor pide esperar."""
    for intento in range(intentos):
        try:
            peticion = urllib.request.Request(url, headers={"User-Agent": AGENTE})
            with urllib.request.urlopen(peticion, timeout=300) as r:
                destino.write_bytes(r.read())
            return
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and intento < intentos - 1:
                espera = 70 if e.code == 429 else 20
                print(f"    el servidor respondió {e.code}; espero {espera} s y reintento...", flush=True)
                time.sleep(espera)
            else:
                raise


def descargar_chirps():
    destino = CACHE / "chirps_mensual.csv"
    if destino.exists():
        print(f"  CHIRPS ya descargado ({destino.name})")
        return destino
    try:
        descargar_chirps_chc(destino)
    except Exception as e:  # noqa: BLE001
        print(f"  El servidor del CHC falló ({e}); pruebo con el ERDDAP de NOAA...", flush=True)
        oeste, sur, este, norte = CAJA
        consulta = (f"precip[({ANIO_INICIO}-01-01T00:00:00Z):1:(last)]"
                    f"[({sur}):1:({norte})][({oeste}):1:({este})]")
        descargar(f"{URL_ERDDAP}?{urllib.parse.quote(consulta, safe='[]():,')}", destino)
    return destino


def descargar_chirps_chc(destino):
    """
    Lee mes a mes la ventana de Junín de los mapas mensuales de CHIRPS (COG del
    CHC) y la guarda en un CSV con las mismas columnas que entrega el ERDDAP.
    """
    import numpy as np
    import rasterio
    from rasterio.windows import from_bounds

    print("  Leyendo la lluvia mensual de CHIRPS (mapas COG del Climate Hazards Center)...", flush=True)
    filas = []
    anio, mes = ANIO_INICIO, 1
    while True:
        url = URL_CHC.format(anio=anio, mes=mes)
        try:
            with rasterio.open(url) as src:
                ventana = from_bounds(*CAJA, transform=src.transform).round_offsets().round_lengths()
                lluvia = src.read(1, window=ventana).astype("float64")
                t = src.window_transform(ventana)
                nodata = src.nodata
        except rasterio.errors.RasterioIOError:
            if (anio, mes) == (ANIO_INICIO, 1):
                raise
            break  # se llegó al último mes publicado
        for i in range(lluvia.shape[0]):
            for j in range(lluvia.shape[1]):
                x, y = t.c + (j + 0.5) * t.a, t.f + (i + 0.5) * t.e
                valor = lluvia[i, j]
                if not (CAJA[0] <= x <= CAJA[2] and CAJA[1] <= y <= CAJA[3]):
                    continue
                if (nodata is not None and valor == nodata) or valor < 0 or np.isnan(valor):
                    continue
                filas.append((f"{anio}-{mes:02d}-01T00:00:00Z", round(y, 4), round(x, 4), round(valor, 4)))
        if mes == 1:
            print(f"    {anio}", flush=True)
        anio, mes = (anio + 1, 1) if mes == 12 else (anio, mes + 1)
    with open(destino, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["time", "latitude", "longitude", "precip"])
        w.writerow(["UTC", "degrees_north", "degrees_east", "mm/month"])
        w.writerows(filas)


def puntos_parroquias():
    """Punto representativo y elevación media (Copernicus DEM) de cada parroquia."""
    import geopandas as gpd
    import numpy as np
    from rasterio.features import geometry_mask

    from comun import leer_dem

    capa = gpd.read_file(PARROQUIAS)
    capa = capa[capa["nivel"] == "parroquia"].to_crs("EPSG:32618")
    dem, transformacion = leer_dem(capa.total_bounds, 30)
    puntos = []
    for _, fila in capa.iterrows():
        dentro = ~geometry_mask([fila.geometry], dem.shape, transformacion)
        punto = gpd.GeoSeries([fila.geometry.representative_point()], crs=capa.crs).to_crs("EPSG:4326")[0]
        puntos.append({"ubigeo": str(fila["ubigeo"]), "nombre": fila["nombre"],
                       "lat": round(punto.y, 4), "lon": round(punto.x, 4),
                       "elevacion_m": round(float(np.nanmean(dem[dentro])))})
    return puntos


def descargar_temperatura():
    destino = CACHE / "era5land_puntos.json"
    if destino.exists():
        print(f"  Temperatura ya descargada ({destino.name})")
        return destino
    print("  Calculando el punto y la elevación media de cada parroquia (Copernicus DEM)...", flush=True)
    puntos = puntos_parroquias()
    fin = datetime.date.today() - datetime.timedelta(days=10)  # ERA5-Land llega con unos días de atraso
    for p in puntos:
        p["dias"] = {}
        # Por décadas, para no pasar el límite de peticiones de la API gratuita.
        for inicio in range(ANIO_INICIO, fin.year + 1, 10):
            hasta = min(datetime.date(inicio + 9, 12, 31), fin)
            parametros = {
                "latitude": p["lat"], "longitude": p["lon"], "elevation": p["elevacion_m"],
                "start_date": f"{inicio}-01-01", "end_date": hasta.isoformat(),
                "daily": "temperature_2m_mean,temperature_2m_max,temperature_2m_min",
                "models": "era5_land", "timezone": "America/Caracas",
            }
            print(f"  ERA5-Land {p['nombre']}, {inicio}-{hasta.year}...", flush=True)
            tmp = CACHE / "_tmp.json"
            descargar(f"{URL_OPEN_METEO}?{urllib.parse.urlencode(parametros)}", tmp)
            diario = json.loads(tmp.read_text(encoding="utf-8"))["daily"]
            tmp.unlink()
            for i, dia in enumerate(diario["time"]):
                p["dias"][dia] = [diario["temperature_2m_mean"][i], diario["temperature_2m_max"][i],
                                  diario["temperature_2m_min"][i]]
            time.sleep(15)
    destino.write_text(json.dumps(puntos, ensure_ascii=False), encoding="utf-8")
    return destino


def lluvia_por_parroquia(ruta_chirps, parroquias):
    """Tabla (ubigeo, anio, mes, lluvia_mm) con el promedio pesado por área de las celdas."""
    import geopandas as gpd
    import pandas as pd
    from shapely.geometry import box

    tabla = pd.read_csv(ruta_chirps, skiprows=[1])  # la segunda fila trae las unidades
    tabla["time"] = pd.to_datetime(tabla["time"])
    tabla = tabla.dropna(subset=["precip"])
    celdas = tabla[["latitude", "longitude"]].drop_duplicates().reset_index(drop=True)
    medio = 0.025  # media celda de 0,05°
    celdas = gpd.GeoDataFrame(celdas, geometry=[box(x - medio, y - medio, x + medio, y + medio)
                                                for y, x in zip(celdas["latitude"], celdas["longitude"])],
                              crs="EPSG:4326").to_crs("EPSG:2201")
    partes = gpd.overlay(celdas, parroquias.to_crs("EPSG:2201")[["ubigeo", "geometry"]], how="intersection")
    partes["peso"] = partes.area
    unido = tabla.merge(partes[["latitude", "longitude", "ubigeo", "peso"]], on=["latitude", "longitude"])
    unido["lluvia_x_peso"] = unido["precip"] * unido["peso"]
    suma = unido.groupby(["ubigeo", "time"])[["lluvia_x_peso", "peso"]].sum().reset_index()
    suma["lluvia_mm"] = suma["lluvia_x_peso"] / suma["peso"]
    suma["anio"], suma["mes"] = suma["time"].dt.year, suma["time"].dt.month
    print(f"  CHIRPS: {len(celdas)} celdas, {tabla['time'].min():%Y-%m} a {tabla['time'].max():%Y-%m}")
    return suma[["ubigeo", "anio", "mes", "lluvia_mm"]]


def temperatura_por_parroquia(ruta_temp):
    """Tabla (ubigeo, anio, mes, temp_media_c, temp_max_c, temp_min_c) y elevación de cada punto."""
    import pandas as pd

    puntos = json.loads(ruta_temp.read_text(encoding="utf-8"))
    filas = [(p["ubigeo"], dia, *valores) for p in puntos for dia, valores in p["dias"].items()]
    tabla = pd.DataFrame(filas, columns=["ubigeo", "dia", "temp_media_c", "temp_max_c", "temp_min_c"])
    tabla["dia"] = pd.to_datetime(tabla["dia"])
    tabla["anio"], tabla["mes"] = tabla["dia"].dt.year, tabla["dia"].dt.month
    # Solo meses completos (un mes a medias daría un promedio engañoso).
    dias_mes = tabla.groupby(["ubigeo", "anio", "mes"])["temp_media_c"].count()
    mensual = tabla.groupby(["ubigeo", "anio", "mes"])[["temp_media_c", "temp_max_c", "temp_min_c"]].mean()
    completos = dias_mes >= dias_mes.index.map(lambda i: pd.Period(year=i[1], month=i[2], freq="M").days_in_month)
    elevaciones = {p["ubigeo"]: p["elevacion_m"] for p in puntos}
    return mensual[completos].reset_index(), elevaciones


def procesar():
    import geopandas as gpd
    import pandas as pd

    from aplicar_estilos import aplicar

    capa = gpd.read_file(PARROQUIAS)
    capa["ubigeo"] = capa["ubigeo"].astype(str)
    parroquias = capa[capa["nivel"] == "parroquia"].copy()
    parroquias["area_km2"] = parroquias.to_crs("EPSG:2201").area / 1e6

    lluvia = lluvia_por_parroquia(CACHE / "chirps_mensual.csv", parroquias)
    temperatura, elevaciones = temperatura_por_parroquia(CACHE / "era5land_puntos.json")
    serie = lluvia.merge(temperatura, on=["ubigeo", "anio", "mes"], how="outer")

    # Municipio: promedio de las parroquias pesado por área.
    pesos = parroquias.set_index("ubigeo")["area_km2"]
    variables = ["lluvia_mm", "temp_media_c", "temp_max_c", "temp_min_c"]
    serie["peso"] = serie["ubigeo"].map(pesos)
    municipal = (serie.groupby(["anio", "mes"])
                 .apply(lambda g: pd.Series({v: (g[v] * g["peso"]).sum() / g.loc[g[v].notna(), "peso"].sum()
                                             if g[v].notna().all() else None for v in variables}),
                        include_groups=False).reset_index())
    municipal["ubigeo"] = "201400"
    serie = pd.concat([serie.drop(columns="peso"), municipal], ignore_index=True)

    nombres = dict(zip(capa["ubigeo"], capa["nombre"]))
    serie["zona"] = serie["ubigeo"].map(nombres)
    serie["lluvia_mm"] = serie["lluvia_mm"].round(1)
    for v in variables[1:]:
        serie[v] = serie[v].astype(float).round(1)
    serie["licencia"] = LICENCIA
    serie = serie[["zona", "ubigeo", "anio", "mes", *variables, "licencia"]]
    serie = serie.sort_values(["ubigeo", "anio", "mes"]).reset_index(drop=True)

    # Resumen del período normal 1991-2020 para el mapa.
    normal = serie[serie["anio"].between(*NORMAL)]
    resumen = []
    for ubigeo, g in normal.groupby("ubigeo"):
        por_mes = g.groupby("mes")["lluvia_mm"].mean()
        anual = g.groupby("anio")["lluvia_mm"].sum()
        todos = serie[(serie["ubigeo"] == ubigeo)]
        anios_completos = todos.groupby("anio")["lluvia_mm"].count() == 12
        total_anual = todos.groupby("anio")["lluvia_mm"].sum()[anios_completos]
        fila = {
            "ubigeo": ubigeo,
            "lluvia_anual_mm": round(anual.mean()),
            "mes_mas_lluvioso": MESES[int(por_mes.idxmax()) - 1],
            "mes_mas_seco": MESES[int(por_mes.idxmin()) - 1],
            "temp_media_c": round(g["temp_media_c"].mean(), 1),
            "temp_max_c": round(g["temp_max_c"].mean(), 1),
            "temp_min_c": round(g["temp_min_c"].mean(), 1),
            "elevacion_media_m": elevaciones.get(ubigeo),
            "anio_mas_lluvioso": int(total_anual.idxmax()),
            "anio_mas_seco": int(total_anual.idxmin()),
        }
        fila.update({f"lluvia_{m}_mm": round(por_mes[i + 1]) for i, m in enumerate(MESES)})
        resumen.append(fila)
    resumen = pd.DataFrame(resumen)
    mapa = capa[["ubigeo", "nombre", "nivel", "geometry"]].merge(resumen, on="ubigeo")
    mapa["elevacion_media_m"] = mapa["elevacion_media_m"].fillna(
        (mapa["elevacion_media_m"] * parroquias.set_index("ubigeo").reindex(mapa["ubigeo"])["area_km2"].values).sum()
        / parroquias["area_km2"].sum()).round().astype(int)
    mapa["periodo"] = f"{NORMAL[0]}-{NORMAL[1]}"
    mapa["licencia"] = LICENCIA
    mapa = mapa.sort_values("ubigeo").reset_index(drop=True)

    CARPETA.mkdir(parents=True, exist_ok=True)
    mapa.to_file(CARPETA / f"{NOMBRE}_parroquias.geojson", driver="GeoJSON")
    mapa.to_file(CARPETA / f"{NOMBRE}_parroquias.gpkg", driver="GPKG", layer="clima_parroquias")
    serie.to_csv(CARPETA / f"{NOMBRE}_mensual.csv", index=False, encoding="utf-8")

    print(f"Serie mensual: {len(serie)} filas, {serie['anio'].min()} a {serie['anio'].max()}")
    for _, f in mapa.iterrows():
        print(f"  {f['nombre']:<24} lluvia {f['lluvia_anual_mm']:>5} mm/año, {f['temp_media_c']} °C "
              f"(máx {f['temp_max_c']}, mín {f['temp_min_c']}), {f['elevacion_media_m']} m, "
              f"más lluvioso {f['mes_mas_lluvioso']}, más seco {f['mes_mas_seco']}")
    paquete = CARPETA / "datapackage.json"
    if paquete.exists():
        datos = json.loads(paquete.read_text(encoding="utf-8"))
        datos["descargado"] = datetime.date.today().isoformat()
        paquete.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        aplicar(CARPETA)  # guarda en el GeoPackage el estilo para QGIS


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--solo-descargar", action="store_true", help="solo baja los datos a _clima/")
    args = parser.parse_args()
    CACHE.mkdir(exist_ok=True)
    print("Descargando datos de clima...", flush=True)
    descargar_chirps()
    descargar_temperatura()
    if not args.solo_descargar:
        print("Procesando...", flush=True)
        procesar()


if __name__ == "__main__":
    main()
