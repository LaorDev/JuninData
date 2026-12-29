"""
Arma el sitio web del catálogo y los metadatos para CKAN.

Uso (desde la raíz del repositorio):
    python scripts/generar_catalogo.py            # escribe la carpeta _sitio/

Produce:
    _sitio/index.html, app.js, estilo.css   la página (copiada de sitio/)
    _sitio/catalogo.json                    lista de conjuntos que lee la página
    _sitio/dcat.jsonld                      catálogo DCAT que CKAN puede cosechar
                                            con la extensión ckanext-dcat
    _sitio/datos/...                        copia de los archivos para descargarlos
                                            y verlos en el mapa
"""
import json
import shutil
from datetime import datetime, timezone

import pyogrio

from comun import (LICENCIAS, RAIZ, TEMAS, URL_REPO, URL_SITIO, conjuntos,
                   es_url, leer_paquete, ruta_relativa)

SALIDA = RAIZ / "_sitio"


def extension(carpeta, paq):
    """Caja [oeste, sur, este, norte] de todas las capas del conjunto."""
    cajas = []
    for rec in paq["resources"]:
        if rec.get("format") in ("geojson", "gpkg") and not es_url(rec["path"]) and (carpeta / rec["path"]).exists():
            info = pyogrio.read_info(carpeta / rec["path"], layer=rec.get("capa"), force_total_bounds=True)
            cajas.append(info["total_bounds"])
    if not cajas:
        return None
    return [round(min(c[0] for c in cajas), 5), round(min(c[1] for c in cajas), 5),
            round(max(c[2] for c in cajas), 5), round(max(c[3] for c in cajas), 5)]


def wkt_caja(c):
    o, s, e, n = c
    return f"POLYGON(({o} {s}, {e} {s}, {e} {n}, {o} {n}, {o} {s}))"


def describir(carpeta, paq):
    tema = paq["tema"]
    ruta = ruta_relativa(carpeta)
    nombre_shp = f"{paq['name']}_shp.zip"
    descargas = []
    for rec in paq["resources"]:
        if paq["estado"] != "publicado":
            break
        if es_url(rec["path"]):
            descargas.append({"nombre": rec["name"], "formato": rec["format"].upper(), "url": rec["path"],
                              "mediatype": rec.get("mediatype"), "bytes": rec.get("bytes"), "externo": True})
            continue
        descargas.append({
            "nombre": rec["name"], "formato": rec["format"].upper(),
            "titulo": rec.get("title"), "descripcion": rec.get("description"),
            "url": f"{URL_SITIO}/{ruta}/{rec['path']}",
            "ruta": f"{ruta}/{rec['path']}", "mediatype": rec.get("mediatype"),
            "bytes": (carpeta / rec["path"]).stat().st_size,
        })
    if paq["estado"] == "publicado" and any(r["format"] == "geojson" and not es_url(r["path"]) for r in paq["resources"]):
        descargas.append({
            "nombre": f"{paq['name']}-shapefile", "formato": "SHP (ZIP)",
            "url": f"{URL_REPO}/releases/latest/download/{nombre_shp}",
            "mediatype": "application/zip",
        })
    return {
        "id": paq["name"], "tema": tema, "tema_titulo": TEMAS.get(tema, tema),
        "titulo": paq["title"], "descripcion": paq["description"],
        "resumen": paq.get("resumen"), "advertencia": paq.get("advertencia"),  # textos cortos de la tarjeta
        "estado": paq["estado"], "version": paq.get("version"),
        "creado": paq["created"], "palabras": paq.get("keywords", []),
        "licencias": [{"id": lic["name"], "titulo": lic.get("title", lic["name"]),
                       "url": lic.get("path") or LICENCIAS.get(lic["name"]),
                       "uri": LICENCIAS.get(lic["name"])} for lic in paq["licenses"]],
        "fuentes": paq["sources"], "atribucion": paq["atribucion"],
        "temporal": paq.get("temporal"), "extension": extension(carpeta, paq),
        "leeme": f"{URL_REPO}/blob/main/{ruta}/LEEME.md",
        "metadatos": f"{URL_REPO}/blob/main/{ruta}/datapackage.json",
        "descargas": descargas,
        "estilo": paq.get("estilo"),  # colores del mapa (ver scripts/aplicar_estilos.py)
    }


def a_dcat(conjuntos_desc, ahora):
    """Catálogo DCAT (vocabulario W3C) en JSON-LD, legible por ckanext-dcat."""
    datasets = []
    for c in conjuntos_desc:
        ds = {
            "@id": f"{URL_SITIO}/#{c['id']}",
            "@type": "dcat:Dataset",
            "dct:identifier": c["id"],
            "dct:title": {"@value": c["titulo"], "@language": "es"},
            "dct:description": {"@value": c["descripcion"], "@language": "es"},
            "dcat:keyword": [{"@value": k, "@language": "es"} for k in c["palabras"]] + [c["tema_titulo"]],
            "dct:issued": {"@value": c["creado"], "@type": "xsd:date"},
            "owl:versionInfo": c["version"],
            "dct:license": {"@id": c["licencias"][0]["uri"]},
            "dct:rights": c["atribucion"],
            "dct:source": [f["path"] for f in c["fuentes"] if f.get("path")],
            "dcat:landingPage": {"@id": c["leeme"]},
            "dct:language": {"@id": "http://publications.europa.eu/resource/authority/language/SPA"},
            "dcat:distribution": [{
                "@id": f"{URL_SITIO}/#{c['id']}/{d['nombre']}",
                "@type": "dcat:Distribution",
                "dct:title": d["nombre"],
                "dct:format": d["formato"],
                "dcat:mediaType": d.get("mediatype"),
                "dcat:accessURL": {"@id": d["url"]},
                "dcat:downloadURL": {"@id": d["url"]},
                "dct:license": {"@id": c["licencias"][0]["uri"]},
                **({"dcat:byteSize": {"@value": d["bytes"], "@type": "xsd:nonNegativeInteger"}} if d.get("bytes") else {}),
            } for d in c["descargas"]],
        }
        if c["extension"]:
            ds["dct:spatial"] = {"@type": "dct:Location", "dcat:bbox": {
                "@value": wkt_caja(c["extension"]),
                "@type": "http://www.opengis.net/ont/geosparql#wktLiteral"}}
        if c.get("temporal"):
            ds["dct:temporal"] = {"@type": "dct:PeriodOfTime",
                                  "dcat:startDate": c["temporal"].get("inicio"),
                                  "dcat:endDate": c["temporal"].get("fin")}
        datasets.append(ds)
    return {
        "@context": {
            "dcat": "http://www.w3.org/ns/dcat#", "dct": "http://purl.org/dc/terms/",
            "foaf": "http://xmlns.com/foaf/0.1/", "owl": "http://www.w3.org/2002/07/owl#",
            "xsd": "http://www.w3.org/2001/XMLSchema#",
        },
        "@id": f"{URL_SITIO}/dcat.jsonld",
        "@type": "dcat:Catalog",
        "dct:title": {"@value": "Datos geoespaciales abiertos del municipio Junín (Táchira, Venezuela)", "@language": "es"},
        "dct:description": {"@value": "Capas geoespaciales abiertas para estudiar el municipio Junín.", "@language": "es"},
        "dct:modified": {"@value": ahora, "@type": "xsd:dateTime"},
        "foaf:homepage": {"@id": URL_SITIO},
        "dcat:dataset": datasets,
    }


def main():
    if SALIDA.exists():
        shutil.rmtree(SALIDA)
    shutil.copytree(RAIZ / "sitio", SALIDA)
    ahora = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    lista = []
    for carpeta in conjuntos():
        paq = leer_paquete(carpeta)
        lista.append(describir(carpeta, paq))
        if paq["estado"] == "publicado":
            destino = SALIDA / ruta_relativa(carpeta)
            destino.mkdir(parents=True, exist_ok=True)
            for rec in paq["resources"]:
                if es_url(rec["path"]):
                    continue
                shutil.copy2(carpeta / rec["path"], destino / rec["path"])
    catalogo = {"titulo": "Datos geoespaciales del municipio Junín", "actualizado": ahora,
                "repositorio": URL_REPO, "temas": TEMAS, "conjuntos": lista}
    (SALIDA / "catalogo.json").write_text(json.dumps(catalogo, ensure_ascii=False, indent=2), encoding="utf-8")
    dcat = [c for c in lista if c["estado"] == "publicado"]
    (SALIDA / "dcat.jsonld").write_text(json.dumps(a_dcat(dcat, ahora), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Sitio generado en {SALIDA} con {len(lista)} conjunto(s) ({len(dcat)} publicado(s)).")


if __name__ == "__main__":
    main()
