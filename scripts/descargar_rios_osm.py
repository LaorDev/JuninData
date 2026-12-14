"""
Descarga los ríos, quebradas y canales del municipio Junín (Táchira, Venezuela)
desde la API de OpenStreetMap y los guarda en GeoJSON y GeoPackage (EPSG:4326).

Uso (desde la raíz del repositorio):
    pip install -r requirements.txt
    python scripts/descargar_rios_osm.py

Licencia de los datos: ODbL 1.0, © colaboradores de OpenStreetMap.
Cítalos así: © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright

Cómo funciona:
    1. Lee el límite municipal de OSM (datos/limites/municipio-osm).
    2. Parte la caja de Junín en cuadros pequeños y pide a la API de OSM
       (https://api.openstreetmap.org/api/0.6/map) todo lo que hay en cada uno.
       La API no deja pedir cajas grandes; si un cuadro tiene demasiados
       objetos, se parte en cuatro y se vuelve a pedir.
    3. Se queda con las vías (ways) etiquetadas como waterway=river, stream,
       canal o drain, arma sus líneas y las recorta al municipio con un margen
       de MARGEN_M, para no perder los ríos que forman el límite.

Se usa la API de OSM y no Overpass porque Overpass está bloqueado desde
algunas conexiones. Son unas 30 peticiones pequeñas; la API pide no abusar,
así que el script espera PAUSA_S segundos entre una y otra.
"""
import datetime
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

import geopandas as gpd
from shapely.geometry import LineString

from aplicar_estilos import aplicar
from comun import limite_municipal

RAIZ = Path(__file__).resolve().parent.parent
CARPETA = RAIZ / "datos" / "hidrografia" / "rios-osm"
NOMBRE = "junin_rios_osm"
API = "https://api.openstreetmap.org/api/0.6/map.json?bbox={:.5f},{:.5f},{:.5f},{:.5f}"
AGENTE = "JuninData/0.1 (portal de datos abiertos del municipio Junin)"

TIPOS = {"river": "río", "stream": "quebrada", "canal": "canal", "drain": "desagüe"}
LADO_GRADOS = 0.05  # tamaño de cada cuadro pedido a la API
MARGEN_M = 200  # margen alrededor del límite municipal al recortar
PAUSA_S = 1
LICENCIA = "ODbL 1.0, © colaboradores de OpenStreetMap"
FECHA = datetime.date.today().isoformat()


def pedir(caja, nodos, vias):
    """Pide un cuadro a la API; si es demasiado grande, lo parte en cuatro."""
    oeste, sur, este, norte = caja
    peticion = urllib.request.Request(API.format(oeste, sur, este, norte), headers={"User-Agent": AGENTE})
    try:
        with urllib.request.urlopen(peticion, timeout=180) as r:
            datos = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 400:  # demasiados nodos en el cuadro
            mx, my = (oeste + este) / 2, (sur + norte) / 2
            for sub in [(oeste, sur, mx, my), (mx, sur, este, my), (oeste, my, mx, norte), (mx, my, este, norte)]:
                pedir(sub, nodos, vias)
            return
        raise
    time.sleep(PAUSA_S)
    for e in datos["elements"]:
        if e["type"] == "node":
            nodos[e["id"]] = (e["lon"], e["lat"])
        elif e["type"] == "way" and e.get("tags", {}).get("waterway") in TIPOS:
            vias[e["id"]] = e


def main():
    municipio = limite_municipal("EPSG:2201")
    zona = gpd.GeoSeries([municipio.buffer(MARGEN_M)], crs="EPSG:2201")
    oeste, sur, este, norte = zona.to_crs("EPSG:4326").total_bounds

    nodos, vias = {}, {}
    cuadros = []
    x = oeste
    while x < este:
        y = sur
        while y < norte:
            cuadros.append((x, y, min(x + LADO_GRADOS, este), min(y + LADO_GRADOS, norte)))
            y += LADO_GRADOS
        x += LADO_GRADOS
    for i, caja in enumerate(cuadros, start=1):
        print(f"Cuadro {i} de {len(cuadros)}...", flush=True)
        pedir(caja, nodos, vias)

    filas = []
    for via in vias.values():
        puntos = [nodos[n] for n in via["nodes"] if n in nodos]
        if len(puntos) < 2:
            continue
        etiquetas = via.get("tags", {})
        filas.append({
            "osm_id": via["id"],
            "tipo": TIPOS[etiquetas["waterway"]],
            "waterway": etiquetas["waterway"],
            "nombre": etiquetas.get("name"),
            "intermitente": etiquetas.get("intermittent") == "yes",
            "geometry": LineString(puntos),
        })
    if not filas:
        raise SystemExit("No se encontró ningún río. ¿Respondió bien la API de OSM?")

    capa = gpd.GeoDataFrame(filas, crs="EPSG:4326").to_crs("EPSG:2201")
    capa = gpd.clip(capa, zona).explode(index_parts=False)
    capa = capa[capa.geom_type == "LineString"].copy()
    capa["dentro_del_limite"] = capa.geometry.map(lambda g: g.intersection(municipio).length / g.length > 0.5)
    capa["longitud_m"] = capa.length.round(1)
    capa = capa[capa["longitud_m"] > 1]
    capa["fecha_descarga"] = FECHA
    capa["licencia"] = LICENCIA
    capa = capa[["osm_id", "tipo", "waterway", "nombre", "intermitente", "dentro_del_limite",
                 "longitud_m", "fecha_descarga", "licencia", "geometry"]]
    capa = capa.to_crs("EPSG:4326").sort_values(["tipo", "nombre", "osm_id"]).reset_index(drop=True)

    CARPETA.mkdir(parents=True, exist_ok=True)
    capa.to_file(CARPETA / f"{NOMBRE}.geojson", driver="GeoJSON")
    capa.to_file(CARPETA / f"{NOMBRE}.gpkg", driver="GPKG", layer="rios_osm")

    print(f"Tramos: {len(capa)}; longitud total: {capa['longitud_m'].sum() / 1000:.1f} km")
    print((capa.groupby("tipo")["longitud_m"].sum() / 1000).round(1).to_string())
    nombres = capa.dropna(subset=["nombre"]).groupby("nombre")["longitud_m"].sum().sort_values(ascending=False)
    print("Ríos con nombre (km):")
    print((nombres / 1000).round(1).to_string())
    paquete = CARPETA / "datapackage.json"
    if paquete.exists():
        datos = json.loads(paquete.read_text(encoding="utf-8"))
        datos["descargado"] = FECHA
        datos["estado"] = "publicado"  # ya existen los archivos
        paquete.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
    aplicar(CARPETA)  # guarda en el GeoPackage el estilo para QGIS
