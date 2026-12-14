"""
Descarga las vías (calles, carreteras, caminos y senderos) del municipio Junín
(Táchira, Venezuela) desde la API de OpenStreetMap y las guarda en GeoJSON y
GeoPackage (EPSG:4326).

Uso (desde la raíz del repositorio):
    pip install -r requirements.txt
    python scripts/descargar_vias_osm.py

Licencia de los datos: ODbL 1.0, © colaboradores de OpenStreetMap.
Cítalos así: © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright

Cómo funciona (igual que scripts/descargar_rios_osm.py):
    1. Lee el límite municipal de OSM (datos/limites/municipio-osm).
    2. Parte la caja de Junín en cuadros pequeños y pide a la API de OSM
       (https://api.openstreetmap.org/api/0.6/map) todo lo que hay en cada uno.
       Si un cuadro tiene demasiados objetos (pasa en el centro de Rubio), se
       parte en cuatro y se vuelve a pedir.
    3. Se queda con las vías etiquetadas con highway=*, las agrupa en clases
       fáciles de entender (ver CLASES) y las recorta al límite del municipio.

Se usa la API de OSM y no Overpass porque Overpass está bloqueado desde
algunas conexiones. La API pide no abusar: el script espera PAUSA_S segundos
entre petición y petición.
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
CARPETA = RAIZ / "datos" / "vialidad" / "vias-osm"
NOMBRE = "junin_vias_osm"
API = "https://api.openstreetmap.org/api/0.6/map.json?bbox={:.5f},{:.5f},{:.5f},{:.5f}"
AGENTE = "JuninData/0.1 (portal de datos abiertos del municipio Junin)"

# Etiqueta highway de OSM -> clase en español. Lo que no está aquí (por ejemplo,
# vías en construcción o propuestas) no se descarga.
CLASES = {
    "motorway": "troncal", "trunk": "troncal", "motorway_link": "troncal", "trunk_link": "troncal",
    "primary": "principal", "primary_link": "principal",
    "secondary": "secundaria", "secondary_link": "secundaria",
    "tertiary": "terciaria", "tertiary_link": "terciaria",
    "residential": "calle", "unclassified": "calle", "living_street": "calle", "road": "calle",
    "service": "servicio",
    "track": "camino rural",
    "path": "sendero", "footway": "peatonal", "pedestrian": "peatonal", "steps": "escaleras",
    "cycleway": "ciclovía", "bridleway": "sendero",
}
LADO_GRADOS = 0.05  # tamaño de cada cuadro pedido a la API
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
        elif e["type"] == "way" and e.get("tags", {}).get("highway") in CLASES:
            vias[e["id"]] = e


def main():
    municipio = limite_municipal("EPSG:2201")
    zona = gpd.GeoSeries([municipio], crs="EPSG:2201")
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
        t = via.get("tags", {})
        filas.append({
            "osm_id": via["id"],
            "clase": CLASES[t["highway"]],
            "highway": t["highway"],
            "nombre": t.get("name"),
            "ref": t.get("ref"),
            "superficie": t.get("surface"),
            "sentido_unico": t.get("oneway") == "yes",
            "puente": t.get("bridge") not in (None, "no"),
            "geometry": LineString(puntos),
        })
    if not filas:
        raise SystemExit("No se encontró ninguna vía. ¿Respondió bien la API de OSM?")

    capa = gpd.GeoDataFrame(filas, crs="EPSG:4326").to_crs("EPSG:2201")
    capa = gpd.clip(capa, zona).explode(index_parts=False)
    capa = capa[capa.geom_type == "LineString"].copy()
    capa["longitud_m"] = capa.length.round(1)
    capa = capa[capa["longitud_m"] > 1]
    capa["fecha_descarga"] = FECHA
    capa["licencia"] = LICENCIA
    capa = capa[["osm_id", "clase", "highway", "nombre", "ref", "superficie", "sentido_unico", "puente",
                 "longitud_m", "fecha_descarga", "licencia", "geometry"]]
    capa = capa.to_crs("EPSG:4326").sort_values(["clase", "nombre", "osm_id"]).reset_index(drop=True)

    CARPETA.mkdir(parents=True, exist_ok=True)
    capa.to_file(CARPETA / f"{NOMBRE}.geojson", driver="GeoJSON")
    capa.to_file(CARPETA / f"{NOMBRE}.gpkg", driver="GPKG", layer="vias_osm")

    print(f"Tramos: {len(capa)}; longitud total: {capa['longitud_m'].sum() / 1000:.1f} km")
    print((capa.groupby("clase")["longitud_m"].sum() / 1000).round(1).sort_values(ascending=False).to_string())
    paquete = CARPETA / "datapackage.json"
    if paquete.exists():
        datos = json.loads(paquete.read_text(encoding="utf-8"))
        datos["descargado"] = FECHA
        datos["estado"] = "publicado"  # ya existen los archivos
        paquete.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    aplicar(CARPETA)  # guarda en el GeoPackage el estilo para QGIS


if __name__ == "__main__":
    main()
