"""
Revisa que todos los conjuntos de datos del repositorio cumplan las reglas.

Uso (desde la raíz del repositorio):
    python scripts/validar.py

GitHub Actions lo ejecuta en cada pull request. Si encuentra ERRORES, el
pull request queda en rojo y el mensaje explica qué corregir. Los AVISOS no
bloquean, pero conviene atenderlos.
"""
import re
import sys
from datetime import date

import pyogrio
import shapely

from comun import (CAJA_JUNIN, DATOS, FORMATOS_GEO, FORMATOS_PERMITIDOS, FORMATOS_RASTER,
                   LICENCIAS, MAX_MB, TEMAS, conjuntos, es_url,
                   leer_paquete, ruta_relativa)

OBLIGATORIOS = ["name", "title", "description", "tema", "estado", "licenses",
                "sources", "atribucion", "created", "resources"]
EXTENSIONES_PROHIBIDAS = {".shp", ".shx", ".dbf", ".prj", ".cpg", ".zip", ".kmz"}
CRS_VALIDOS = {"EPSG:4326", "OGC:CRS84"}

errores, avisos = [], []


def error(donde, texto):
    errores.append(f"[ERROR] {donde}: {texto}")


def aviso(donde, texto):
    avisos.append(f"[AVISO] {donde}: {texto}")


def revisar_metadatos(carpeta, paq):
    donde = ruta_relativa(carpeta / "datapackage.json")
    for campo in OBLIGATORIOS:
        if not paq.get(campo):
            error(donde, f"falta el campo obligatorio '{campo}'. Copia la plantilla de plantillas/conjunto/.")
    if paq.get("name") and paq["name"] != carpeta.name:
        error(donde, f"'name' es '{paq['name']}' pero la carpeta se llama '{carpeta.name}'. Deben ser iguales.")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", carpeta.name):
        error(donde, "el nombre de la carpeta solo puede tener minúsculas, números y guiones (sin tildes ni espacios).")
    tema = carpeta.parent.name
    if tema not in TEMAS:
        error(donde, f"el tema '{tema}' no existe. Temas válidos: {', '.join(TEMAS)}. "
                     "Si hace falta uno nuevo, agrégalo en scripts/comun.py.")
    if paq.get("tema") and paq["tema"] != tema:
        error(donde, f"'tema' es '{paq['tema']}' pero la carpeta está dentro de datos/{tema}/.")
    if paq.get("estado") not in ("publicado", "pendiente"):
        error(donde, "'estado' debe ser 'publicado' o 'pendiente'.")
    for lic in paq.get("licenses", []):
        if lic.get("name") not in LICENCIAS:
            error(donde, f"licencia '{lic.get('name')}' no aceptada. Usa una de: {', '.join(LICENCIAS)}.")
    fuentes = " ".join((s.get("title", "") + " " + s.get("path", "")).lower() for s in paq.get("sources", []))
    if "openstreetmap" in fuentes and not any(lic.get("name") == "ODbL-1.0" for lic in paq.get("licenses", [])):
        error(donde, "los datos derivados de OpenStreetMap deben publicarse con licencia ODbL-1.0 (ver AGENTS.md).")
    if "openstreetmap" in fuentes:
        atr = paq.get("atribucion", "")
        if "colaboradores de OpenStreetMap" not in atr or "openstreetmap.org/copyright" not in atr:
            error(donde, "'atribucion' debe decir: © colaboradores de OpenStreetMap, ODbL 1.0. "
                         "https://www.openstreetmap.org/copyright")
        if not carpeta.name.endswith("-osm"):
            aviso(donde, "los conjuntos derivados de OpenStreetMap deberían terminar en '-osm'.")
    try:
        date.fromisoformat(str(paq.get("created", ""))[:10])
    except ValueError:
        error(donde, "'created' debe ser una fecha AAAA-MM-DD.")
    if not (carpeta / "LEEME.md").exists():
        error(ruta_relativa(carpeta), "falta el archivo LEEME.md que explica el conjunto.")


def revisar_capa(donde, ruta, recurso):
    capa = recurso.get("capa")
    try:
        info = pyogrio.read_info(ruta, layer=capa)
        gdf = pyogrio.read_dataframe(ruta, layer=capa)
    except Exception as e:  # noqa: BLE001
        error(donde, f"no se pudo leer el archivo ({e}).")
        return
    crs = (info.get("crs") or "").upper()
    if crs not in CRS_VALIDOS:
        error(donde, f"el sistema de referencia es '{crs or 'desconocido'}'. Publica en EPSG:4326 "
                     "(en QGIS: Exportar > Guardar objetos como > SRC EPSG:4326).")
    if len(gdf) == 0:
        error(donde, "la capa no tiene ningún objeto.")
        return
    geoms = gdf.geometry
    vacias = int((geoms.isna() | geoms.is_empty).sum())
    if vacias:
        error(donde, f"{vacias} objeto(s) sin geometría.")
    invalidas = int((~geoms.dropna().is_valid).sum())
    if invalidas:
        ejemplo = shapely.is_valid_reason(geoms[~geoms.is_valid].iloc[0])
        error(donde, f"{invalidas} geometría(s) inválida(s), por ejemplo: {ejemplo}. "
                     "En QGIS usa Vectorial > Herramientas de geometría > Corregir geometrías.")
    oeste, sur, este, norte = gdf.total_bounds
    o, s, e, n = CAJA_JUNIN
    if oeste < o or sur < s or este > e or norte > n:
        error(donde, f"la capa se sale de la zona de Junín (extensión {oeste:.3f}, {sur:.3f}, {este:.3f}, {norte:.3f}). "
                     "¿Están invertidas la latitud y la longitud, o el CRS está mal?")
    columnas = [c for c in gdf.columns if c != "geometry"]
    campos = {f["name"] for f in recurso.get("schema", {}).get("fields", [])}
    if recurso.get("schema"):
        sin_doc = [c for c in columnas if c not in campos]
        if sin_doc:
            aviso(donde, f"columnas sin describir en 'schema.fields': {', '.join(sin_doc)}.")
        sobran = [c for c in campos if c not in columnas]
        if sobran:
            error(donde, f"'schema.fields' describe columnas que no existen en los datos: {', '.join(sobran)}.")


def revisar_raster(donde, ruta):
    """Revisa un GeoTIFF: que se pueda abrir, que esté en EPSG:4326 y que caiga en Junín."""
    try:
        import rasterio
    except ImportError:
        aviso(donde, "no se revisó el ráster porque falta la librería rasterio (pip install -r requirements.txt).")
        return
    try:
        with rasterio.open(ruta) as r:
            crs = r.crs.to_string().upper() if r.crs else ""
            oeste, sur, este, norte = r.bounds
    except Exception as e:  # noqa: BLE001
        error(donde, f"no se pudo leer el ráster ({e}).")
        return
    if crs not in CRS_VALIDOS:
        error(donde, f"el sistema de referencia del ráster es '{crs or 'desconocido'}'. Publica en EPSG:4326.")
    o, s, e, n = CAJA_JUNIN
    if oeste < o or sur < s or este > e or norte > n:
        error(donde, f"el ráster se sale de la zona de Junín (extensión {oeste:.3f}, {sur:.3f}, {este:.3f}, {norte:.3f}).")


def revisar_recursos(carpeta, paq):
    nombres = set()
    for rec in paq.get("resources", []):
        donde = ruta_relativa(carpeta / "datapackage.json") + f" (recurso '{rec.get('name')}')"
        for campo in ("name", "path", "format"):
            if not rec.get(campo):
                error(donde, f"falta '{campo}'.")
        if rec.get("name") in nombres:
            error(donde, "nombre de recurso repetido.")
        nombres.add(rec.get("name"))
        fmt = (rec.get("format") or "").lower()
        if fmt not in FORMATOS_PERMITIDOS:
            error(donde, f"formato '{fmt}' no permitido. Usa: {', '.join(sorted(FORMATOS_PERMITIDOS))}.")
            continue
        if not rec.get("path"):
            continue
        if paq.get("estado") == "pendiente":
            continue
        if es_url(rec["path"]):
            # Archivo grande alojado fuera de Git (por ejemplo, adjunto de un Release).
            if not rec["path"].startswith("https://"):
                error(donde, "los enlaces externos deben empezar por https://.")
            aviso(donde, "el archivo está fuera del repositorio; no se revisa su contenido.")
            continue
        ruta = carpeta / rec["path"]
        if not ruta.exists():
            error(donde, f"no existe el archivo '{rec['path']}'.")
            continue
        mb = ruta.stat().st_size / 1e6
        if mb > MAX_MB:
            error(donde, f"pesa {mb:.1f} MB y el máximo en Git es {MAX_MB} MB. Súbelo como adjunto de un Release "
                         "y pon el enlace en 'path' (ver CONTRIBUIR.md).")
        if fmt in FORMATOS_GEO:
            revisar_capa(ruta_relativa(ruta), ruta, rec)
        elif fmt in FORMATOS_RASTER:
            revisar_raster(ruta_relativa(ruta), ruta)


def revisar_archivos_sueltos(declarados):
    for p in DATOS.rglob("*"):
        if not p.is_file():
            continue
        if p.suffix.lower() in EXTENSIONES_PROHIBIDAS:
            error(ruta_relativa(p), "no subas Shapefile, ZIP ni KMZ al repositorio. Convierte a GeoJSON o GPKG; "
                                    "el Shapefile se genera solo en cada versión publicada.")
        elif p.name not in ("datapackage.json", "LEEME.md") and p.resolve() not in declarados:
            error(ruta_relativa(p), "este archivo no aparece en ningún datapackage.json. Agrégalo en 'resources' o bórralo.")


def main():
    declarados = set()
    lista = conjuntos()
    if not lista:
        error("datos/", "no hay ningún conjunto de datos.")
    for carpeta in lista:
        try:
            paq = leer_paquete(carpeta)
        except ValueError as e:
            error(ruta_relativa(carpeta / "datapackage.json"), f"el JSON no es válido ({e}).")
            continue
        revisar_metadatos(carpeta, paq)
        revisar_recursos(carpeta, paq)
        for rec in paq.get("resources", []):
            if rec.get("path") and not es_url(rec["path"]):
                declarados.add((carpeta / rec["path"]).resolve())
    revisar_archivos_sueltos(declarados)

    for linea in avisos + errores:
        print(linea)
    print(f"\n{len(lista)} conjunto(s) revisado(s): {len(errores)} error(es), {len(avisos)} aviso(s).")
    if errores:
        print("Corrige los errores y vuelve a subir los cambios. Si tienes dudas, lee CONTRIBUIR.md.")
        sys.exit(1)
    print("Todo en orden.")


if __name__ == "__main__":
    main()
