"""
Genera un Shapefile comprimido (ZIP) por cada conjunto publicado.

Uso (desde la raíz del repositorio):
    python scripts/exportar_shapefile.py          # escribe la carpeta _publicar/

El Shapefile no se guarda en Git: GitHub Actions lo crea y lo adjunta a cada
versión (Release). El formato solo admite nombres de columna de hasta 10
caracteres, así que cada ZIP incluye campos.csv con la equivalencia entre el
nombre original y el recortado, además de LEEME.md y LICENCIA.txt.
También crea junindata-completo.zip con toda la carpeta datos/.
"""
import csv
import shutil
import tempfile
import zipfile
from pathlib import Path

import pyogrio

from comun import RAIZ, conjuntos, es_url, leer_paquete

SALIDA = RAIZ / "_publicar"


def nombres_cortos(columnas):
    usados, mapa = set(), {}
    for col in columnas:
        corto = col[:10]
        i = 1
        while corto.lower() in usados:
            sufijo = f"_{i}"
            corto = col[:10 - len(sufijo)] + sufijo
            i += 1
        usados.add(corto.lower())
        mapa[col] = corto
    return mapa


def exportar(carpeta, paq, tmp):
    rec = next((r for r in paq["resources"] if r["format"] == "geojson" and not es_url(r["path"])), None)
    if rec is None:
        return None
    gdf = pyogrio.read_dataframe(carpeta / rec["path"])
    columnas = [c for c in gdf.columns if c != "geometry"]
    mapa = nombres_cortos(columnas)
    gdf = gdf.rename(columns=mapa)
    base = Path(tmp) / paq["name"]
    base.mkdir()
    stem = Path(rec["path"]).stem
    pyogrio.write_dataframe(gdf, base / f"{stem}.shp", encoding="UTF-8")
    with open(base / "campos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["columna_original", "columna_shapefile"])
        w.writerows(mapa.items())
    shutil.copy2(carpeta / "LEEME.md", base / "LEEME.md")
    lic = paq["licenses"][0]
    (base / "LICENCIA.txt").write_text(
        f"{lic.get('title', lic['name'])}\n{lic.get('path', '')}\n\nCómo citarlo: {paq['atribucion']}\n",
        encoding="utf-8")
    destino = SALIDA / f"{paq['name']}_shp.zip"
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(base.iterdir()):
            z.write(p, p.name)
    return destino


def main():
    if SALIDA.exists():
        shutil.rmtree(SALIDA)
    SALIDA.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        for carpeta in conjuntos():
            paq = leer_paquete(carpeta)
            if paq["estado"] != "publicado":
                continue
            zipf = exportar(carpeta, paq, tmp)
            if zipf:
                print(f"Generado: {zipf.relative_to(RAIZ)}")
    # Copia completa de la carpeta datos/ (GeoJSON, GPKG y metadatos) para esta versión.
    completo = SALIDA / "junindata-completo.zip"
    with zipfile.ZipFile(completo, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted((RAIZ / "datos").rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(RAIZ).as_posix())
    print(f"Generado: {completo.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
