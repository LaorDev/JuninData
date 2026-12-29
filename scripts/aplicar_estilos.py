"""
Guarda dentro de cada GeoPackage el estilo con el que se debe ver la capa, para
que QGIS la abra ya pintada (azul para ríos, un color por clase de cobertura...).

Uso (desde la raíz del repositorio):
    python scripts/aplicar_estilos.py          # todos los conjuntos

El estilo se describe una sola vez, en el campo "estilo" de cada
datapackage.json. Con esa misma descripción:
    - este script escribe el estilo de QGIS (QML) en la tabla layer_styles del
      GeoPackage, que QGIS lee solo al abrir la capa;
    - scripts/generar_catalogo.py lo pasa al portal web, que pinta igual el mapa.

Formato del campo "estilo":
    {"tipo": "simple", "color": "#1f78b4", "ancho": 0.6}
    {"tipo": "categorias", "campo": "codigo",
     "categorias": [{"valor": 10, "etiqueta": "Bosque", "color": "#006400", "ancho": 0.4}, ...]}
Opcionales: "relleno" (opacidad del relleno de 0 a 1), "borde" (color del borde),
"guiones" (true para línea discontinua; también vale dentro de una categoría).
"ancho" va en milímetros.
"""
import sqlite3
from xml.sax.saxutils import quoteattr

from comun import conjuntos, leer_paquete

TABLA = """CREATE TABLE IF NOT EXISTS layer_styles (
    id INTEGER PRIMARY KEY AUTOINCREMENT, f_table_catalog TEXT(256), f_table_schema TEXT(256),
    f_table_name TEXT(256), f_geometry_column TEXT(256), styleName TEXT(30), styleQML TEXT,
    styleSLD TEXT, useAsDefault BOOLEAN, description TEXT, owner TEXT(30), ui TEXT(30),
    update_time DATETIME DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')))"""


def rgba(color_hex, alfa=1.0):
    """'#1f78b4' -> '31,120,180,255' (formato de color de QGIS)."""
    h = color_hex.lstrip("#")
    return f"{int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{round(alfa * 255)}"


def opcion(nombre, valor):
    return f'<Option name="{nombre}" type="QString" value={quoteattr(str(valor))}/>'


def simbolo(nombre, geometria, color, ancho, estilo):
    """Un símbolo de QGIS (línea, relleno o punto) en XML."""
    if geometria == "line":
        capa = "SimpleLine"
        opciones = [opcion("line_color", rgba(color)), opcion("line_width", ancho),
                    opcion("line_width_unit", "MM"), opcion("capstyle", "round"),
                    opcion("joinstyle", "round"),
                    opcion("line_style", "dash" if estilo.get("guiones") else "solid")]
    elif geometria == "fill":
        capa = "SimpleFill"
        opciones = [opcion("color", rgba(color, estilo.get("relleno", 1.0))), opcion("style", "solid"),
                    opcion("outline_color", rgba(estilo.get("borde", color))),
                    opcion("outline_width", ancho), opcion("outline_width_unit", "MM"),
                    opcion("outline_style", "solid" if ancho else "no")]
    else:
        capa = "SimpleMarker"
        opciones = [opcion("color", rgba(color)), opcion("size", 2.5), opcion("size_unit", "MM"),
                    opcion("outline_color", "255,255,255,255"), opcion("outline_width", 0.3),
                    opcion("name", "circle")]
    return (f'<symbol type="{geometria}" name="{nombre}" alpha="1" clip_to_extent="1" force_rhr="0">'
            f'<layer class="{capa}" enabled="1" locked="0" pass="0"><Option type="Map">'
            + "".join(opciones) + "</Option></layer></symbol>")


def qml(estilo, geometria):
    """Arma el QML (estilo de QGIS) a partir del campo 'estilo' del datapackage."""
    if estilo["tipo"] == "categorias":
        categorias, simbolos = [], []
        for i, c in enumerate(estilo["categorias"]):
            categorias.append(f'<category symbol="{i}" value={quoteattr(str(c["valor"]))} '
                              f'label={quoteattr(c["etiqueta"])} render="true"/>')
            simbolos.append(simbolo(i, geometria, c["color"], c.get("ancho", estilo.get("ancho", 0.3)),
                                    {**estilo, "guiones": c.get("guiones", estilo.get("guiones"))}))
        render = (f'<renderer-v2 type="categorizedSymbol" attr={quoteattr(estilo["campo"])} symbollevels="0" '
                  f'enableorderby="0" forceraster="0"><categories>{"".join(categorias)}</categories>'
                  f'<symbols>{"".join(simbolos)}</symbols></renderer-v2>')
    else:
        render = ('<renderer-v2 type="singleSymbol" symbollevels="0" enableorderby="0" forceraster="0"><symbols>'
                  + simbolo(0, geometria, estilo["color"], estilo.get("ancho", 0.3), estilo)
                  + "</symbols></renderer-v2>")
    return ("<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>"
            f'<qgis version="3.28.0" styleCategories="Symbology">{render}</qgis>')


def tipo_geometria(conexion, capa):
    """Lee de los metadatos del GeoPackage si la capa es de puntos, líneas o polígonos."""
    fila = conexion.execute("SELECT column_name, geometry_type_name FROM gpkg_geometry_columns "
                            "WHERE table_name = ?", (capa,)).fetchone()
    nombre = fila[1].upper()
    geometria = "line" if "LINE" in nombre else "fill" if "POLYGON" in nombre else "marker"
    return fila[0], geometria


def aplicar(carpeta):
    """Escribe el estilo del datapackage en los GeoPackage del conjunto."""
    paquete = leer_paquete(carpeta)
    estilo = paquete.get("estilo")
    if not estilo:
        return
    for recurso in paquete["resources"]:
        ruta = carpeta / recurso["path"]
        if recurso.get("format") != "gpkg" or not ruta.exists():
            continue
        capa = recurso["capa"]
        with sqlite3.connect(ruta) as conexion:
            columna, geometria = tipo_geometria(conexion, capa)
            conexion.execute(TABLA)
            conexion.execute("DELETE FROM layer_styles WHERE f_table_name = ?", (capa,))
            conexion.execute(
                "INSERT INTO layer_styles (f_table_catalog, f_table_schema, f_table_name, f_geometry_column, "
                "styleName, styleQML, styleSLD, useAsDefault, description, owner, ui) "
                "VALUES ('', '', ?, ?, ?, ?, '', 1, ?, '', '')",
                (capa, columna, f"{capa} (JuninData)", qml(estilo, geometria), "Estilo del portal JuninData"))
            # Registra la tabla en el índice del GeoPackage, como pide el estándar.
            conexion.execute("INSERT OR IGNORE INTO gpkg_contents (table_name, data_type, identifier) "
                             "VALUES ('layer_styles', 'attributes', 'layer_styles')")
        print(f"Estilo guardado en {ruta.name} (capa {capa})")


def main():
    for carpeta in conjuntos():
        aplicar(carpeta)


if __name__ == "__main__":
    main()
