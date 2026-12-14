"""
Descarga los límites del municipio Junín (Táchira, Venezuela) y de sus cuatro
parroquias desde la API de OpenStreetMap y los guarda en GeoJSON (EPSG:4326).

Uso (desde la raíz del repositorio):
    python scripts/descargar_parroquias_osm.py

Escribe datos/limites/parroquias-osm/junin_parroquias_osm.geojson (municipio y
parroquias) y datos/limites/municipio-osm/junin_municipio_osm.geojson (solo el
límite del municipio, el que usan los demás scripts para recortar). Si están
instaladas las librerías de requirements.txt, también escribe los .gpkg y marca
los conjuntos como 'publicado'. Sin ellas solo necesita Python 3.8+.
Licencia de los datos: ODbL 1.0, © colaboradores de OpenStreetMap.
Cítalos así: © colaboradores de OpenStreetMap, ODbL 1.0. https://www.openstreetmap.org/copyright

Relaciones de OSM usadas:
    3324562  Municipio Junín          (admin_level 6, UBIGEO 201400)
    3406490  Parroquia Rubio          (admin_level 7, UBIGEO 201401)
    3450155  Parroquia La Petrólea    (admin_level 7, UBIGEO 201402)
    3450156  Parroquia Quinimarí      (admin_level 7, UBIGEO 201403)
    3450154  Parroquia Bramón         (admin_level 7, UBIGEO 201404)
"""
import datetime
import json
import math
import os
import sys
import urllib.request
from pathlib import Path

API = "https://api.openstreetmap.org/api/0.6/relation/{}/full.json"
RELACIONES = [3324562, 3406490, 3450155, 3450156, 3450154]
CARPETA = Path(__file__).resolve().parent.parent / "datos" / "limites" / "parroquias-osm"
SALIDA = CARPETA / "junin_parroquias_osm.geojson"
CARPETA_MUNICIPIO = CARPETA.parent / "municipio-osm"
SALIDA_MUNICIPIO = CARPETA_MUNICIPIO / "junin_municipio_osm.geojson"
FECHA = datetime.date.today().isoformat()
AGENTE = "JuninData/0.1 (portal de datos abiertos del municipio Junin)"


def descargar(rel_id):
    req = urllib.request.Request(API.format(rel_id), headers={"User-Agent": AGENTE})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def unir_anillos(segmentos):
    """Une los tramos (ways) de la relación en anillos cerrados."""
    segmentos = [s[:] for s in segmentos]
    anillos, abiertos = [], 0
    while segmentos:
        anillo = segmentos.pop(0)
        cambio = True
        while anillo[0] != anillo[-1] and cambio:
            cambio = False
            for i, s in enumerate(segmentos):
                if s[0] == anillo[-1]:
                    anillo = anillo + s[1:]
                elif s[-1] == anillo[-1]:
                    anillo = anillo + s[::-1][1:]
                elif s[-1] == anillo[0]:
                    anillo = s + anillo[1:]
                elif s[0] == anillo[0]:
                    anillo = s[::-1] + anillo[1:]
                else:
                    continue
                segmentos.pop(i)
                cambio = True
                break
        if anillo[0] != anillo[-1]:
            abiertos += 1
        anillos.append(anillo)
    return anillos, abiertos


def area_km2(anillo):
    """Área aproximada (proyección equirectangular a la latitud de Junín)."""
    a = 0.0
    for (x1, y1), (x2, y2) in zip(anillo, anillo[1:]):
        a += x1 * y2 - x2 * y1
    return abs(a) / 2 * 111.32 * 110.57 * math.cos(math.radians(7.6))


def main():
    features = []
    for rel_id in RELACIONES:
        datos = descargar(rel_id)
        nodos, vias, rel = {}, {}, None
        for e in datos["elements"]:
            if e["type"] == "node":
                nodos[e["id"]] = (round(e["lon"], 7), round(e["lat"], 7))
            elif e["type"] == "way":
                vias[e["id"]] = e["nodes"]
            elif e["type"] == "relation" and e["id"] == rel_id:
                rel = e
        tramos = [vias[m["ref"]] for m in rel["members"]
                  if m["type"] == "way" and m["role"] in ("outer", "")]
        anillos, abiertos = unir_anillos(tramos)
        coords = [[list(nodos[n]) for n in a] for a in anillos]
        area = sum(area_km2(a) for a in coords)
        t = rel["tags"]
        print(f"{t.get('name'):28s} UBIGEO {t.get('ref:VE:UBIGEO')}  "
              f"anillos={len(coords)} abiertos={abiertos}  área≈{area:.1f} km²")
        if abiertos:
            print("  AVISO: hay anillos sin cerrar; revisar la relación en OSM.", file=sys.stderr)
        geom = ({"type": "Polygon", "coordinates": coords} if len(coords) == 1 else
                {"type": "MultiPolygon", "coordinates": [[c] for c in coords]})
        features.append({
            "type": "Feature",
            "properties": {
                "nombre": t.get("name"),
                "nivel": "municipio" if t.get("admin_level") == "6" else "parroquia",
                "admin_level": int(t.get("admin_level", 0)),
                "ubigeo": t.get("ref:VE:UBIGEO"),
                "area_km2_aprox": round(area, 1),
                "osm_id": rel_id,
                "osm_version": rel["version"],
                "osm_fecha": rel["timestamp"],
                "fuente_nombre": t.get("source:name"),
                "licencia": "ODbL 1.0, © colaboradores de OpenStreetMap",
                "fecha_descarga": FECHA,
            },
            "geometry": geom,
        })
    os.makedirs(CARPETA, exist_ok=True)
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": features}, f, ensure_ascii=False)
    print(f"Guardado: {SALIDA}")
    guardar_municipio()
    guardar_gpkg()


def guardar_municipio():
    """Copia solo el polígono del municipio a su propio conjunto (limites/municipio-osm)."""
    with open(SALIDA, encoding="utf-8") as f:
        todo = json.load(f)
    municipio = [ft for ft in todo["features"] if ft["properties"]["nivel"] == "municipio"]
    os.makedirs(CARPETA_MUNICIPIO, exist_ok=True)
    with open(SALIDA_MUNICIPIO, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": municipio}, f, ensure_ascii=False)
    print(f"Guardado: {SALIDA_MUNICIPIO}")


def guardar_gpkg():
    """Escribe el GeoPackage y marca el conjunto como publicado (necesita geopandas)."""
    try:
        import geopandas
    except ImportError:
        print("geopandas no está instalado: no se escribió el .gpkg (pip install -r requirements.txt).")
        return
    from aplicar_estilos import aplicar

    for salida, carpeta, capa_gpkg in [(SALIDA, CARPETA, "parroquias"),
                                       (SALIDA_MUNICIPIO, CARPETA_MUNICIPIO, "municipio")]:
        gpkg = salida.with_suffix(".gpkg")
        capa = geopandas.read_file(salida).set_crs("EPSG:4326", allow_override=True)
        capa.to_file(gpkg, layer=capa_gpkg, driver="GPKG")
        print(f"Guardado: {gpkg}")
        paquete = carpeta / "datapackage.json"
        meta = json.loads(paquete.read_text(encoding="utf-8"))
        if meta.get("estado") != "publicado":
            meta["estado"] = "publicado"
            meta["version"] = "1.0.0"
            paquete.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"{paquete} marcado como 'publicado'.")
        aplicar(carpeta)


if __name__ == "__main__":
    main()
