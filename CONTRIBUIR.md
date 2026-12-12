# Cómo contribuir

Gracias por querer sumar datos. Esta guía está pensada para quien nunca ha usado GitHub.

Hay tres formas de ayudar, de la más fácil a la más completa:

1. [Proponer datos o avisar de un error](#1-proponer-datos-o-avisar-de-un-error) (solo necesitas una cuenta de GitHub).
2. [Subir un conjunto desde el navegador](#2-subir-un-conjunto-desde-el-navegador) (sin instalar nada).
3. [Trabajar en tu computadora](#3-trabajar-en-tu-computadora) (con Git y Python; recomendado si vas a subir datos a menudo).

## Reglas básicas

- Los datos deben tener una **licencia abierta** y una **fuente clara**. Lee [LICENCIAS.md](LICENCIAS.md).
  Nada copiado de Google Maps.
- Formatos: **GeoJSON** y **GeoPackage**. No subas Shapefile ni ZIP: el Shapefile se genera solo.
- Sistema de referencia: **EPSG:4326**.
- Cada conjunto va en `datos/<tema>/<nombre-del-conjunto>/` con su `datapackage.json` y su `LEEME.md`.
- Nombres de carpetas y archivos: minúsculas, sin tildes, sin espacios, con guiones.
  Ejemplo: `datos/vialidad/vias-principales-osm/`.
- Temas disponibles: `limites`, `poblacion`, `vialidad`, `hidrografia`, `relieve`, `ambiente`,
  `servicios`, `edificaciones`, `riesgos`, `catastro`.

## 1. Proponer datos o avisar de un error

Ve a la pestaña **Issues** > **New issue** > **Proponer datos** y llena el formulario. Puedes adjuntar
archivos pequeños arrastrándolos al cuadro de texto. Alguien del equipo los revisará y los subirá.

## 2. Subir un conjunto desde el navegador

1. **Prepara los datos en QGIS.** Clic derecho en la capa > **Exportar** > **Guardar objetos como**:
   - Formato **GeoJSON**, SRC **EPSG:4326**.
   - Repite con formato **GeoPackage**, SRC **EPSG:4326**.
   - Si las geometrías dan error, usa **Vectorial > Herramientas de geometría > Corregir geometrías** antes de exportar.
2. **Prepara los metadatos.** Abre [plantillas/conjunto/](plantillas/conjunto/), copia el contenido de
   `datapackage.json` y `LEEME.md` y complétalos con los datos de tu conjunto. Los campos están explicados
   en la plantilla.
3. **Sube los archivos.** En la página principal del repositorio: **Add file** > **Upload files**. Arrastra
   tus archivos. GitHub no deja crear carpetas vacías; para ponerlos en la carpeta correcta, usa primero
   **Add file > Create new file** y escribe como nombre `datos/<tema>/<nombre-del-conjunto>/LEEME.md`
   (al escribir `/` se crean las carpetas). Luego entra a esa carpeta y sube el resto.
4. Abajo elige **Create a new branch** y pulsa **Propose changes** y luego **Create pull request**.
5. **Espera la revisión automática** (un par de minutos). Si sale una ❌ roja, pulsa **Details**: el mensaje
   dice qué corregir. Corrige el archivo desde el navegador (icono del lápiz) en la misma rama y la revisión
   corre otra vez.

## 3. Trabajar en tu computadora

### Instalar (una sola vez, en Windows)

1. Instala [Git](https://git-scm.com/download/win) y [Python 3.12](https://www.python.org/downloads/)
   (en el instalador de Python marca **Add python.exe to PATH**).
2. Abre **PowerShell** y ejecuta:

```powershell
git clone https://github.com/LaorDev/JuninData.git
cd JuninData
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> Si PowerShell no deja activar el entorno, ejecuta una vez
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y vuelve a intentarlo.

En Linux o macOS es igual, pero el entorno se activa con `source .venv/bin/activate`.

### Agregar un conjunto

```powershell
git switch -c agregar-vias-principales            # crea una rama para tu cambio
mkdir datos\vialidad\vias-principales-osm
copy plantillas\conjunto\* datos\vialidad\vias-principales-osm\
# copia tus .geojson y .gpkg a esa carpeta y completa datapackage.json y LEEME.md
python scripts\validar.py                         # revisa que todo esté bien
python scripts\generar_catalogo.py                # opcional: genera el sitio en _sitio\
git add datos\vialidad\vias-principales-osm
git commit -m "Agregar vías principales desde OSM"
git push -u origin agregar-vias-principales
```

Luego abre el enlace que muestra `git push` para crear el pull request.

Para ver el catálogo en tu computadora:

```powershell
python -m http.server 8000 --directory _sitio
```

y abre http://localhost:8000 en el navegador.

## Archivos de más de 50 MB

Git no es bueno para archivos grandes, así que el validador no acepta archivos de más de 50 MB.
Para un archivo grande:

1. Quien administra el repositorio lo sube como adjunto de un **Release** (hasta 2 GB por archivo).
2. En `datapackage.json`, el `path` del recurso es el enlace de descarga del adjunto, que empieza por `https://`,
   y se agrega `"bytes"` con su tamaño.
3. Los demás archivos del conjunto (por ejemplo, una versión simplificada para la vista previa) pueden
   quedarse en Git.

## ¿Dudas?

Abre un issue con la pregunta. No hay preguntas tontas.
