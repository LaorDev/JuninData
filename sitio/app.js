// Catálogo de datos del municipio Junín: lista de capas + mapa de vista previa.
const COLORES = ["#1d6b4f", "#b5462f", "#2f5fb5", "#8a5a00", "#6b2f8a"];
const AVISO_INICIAL = "Pulsa «Ver en el mapa» en cualquier tema de la lista.";
// "pedido" numera cada carga: si llega tarde una capa que ya no se quiere ver, se descarta.
const estado = { catalogo: null, capa: null, activo: null, pedido: 0 };
const $ = (id) => document.getElementById(id);
const esCelular = () => window.matchMedia("(max-width: 860px)").matches;

const mapa = L.map("mapa", { zoomControl: true }).setView([7.6, -72.36], 11);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">colaboradores de OpenStreetMap</a>',
}).addTo(mapa);

const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const tamano = (b) => (b == null ? "" : b < 1e6 ? `${Math.max(1, Math.round(b / 1e3))} KB` : `${(b / 1e6).toFixed(1)} MB`);

// ---- Buscador: compara desde el inicio de cada palabra, sin tildes y con sinónimos ----
const normal = (t) => String(t ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const palabrasDe = (t) => normal(t).split(/[^a-z0-9]+/).filter(Boolean);
// Las claves van en singular y sin tildes.
const SINONIMOS = {
  casa: ["vivienda", "edificacion"], edificio: ["edificacion"], techo: ["edificacion"],
  gente: ["poblacion"], habitante: ["poblacion"], persona: ["poblacion"],
  pueblo: ["poblado"], caserio: ["poblado"], ciudad: ["poblado"],
  carretera: ["via"], calle: ["via"], camino: ["via"], ruta: ["via"],
  quebrada: ["rio"], agua: ["rio", "lluvia"], calor: ["temperatura"], frio: ["temperatura"], tiempo: ["clima"],
  montana: ["relieve"], cerro: ["relieve"], altura: ["relieve"], derrumbe: ["deslizamiento", "pendiente"],
  crecida: ["inundacion"], arbol: ["bosque"], finca: ["cultivo"], siembra: ["cultivo"], frontera: ["limite"],
};

function variantes(palabra) {
  const formas = [palabra];
  if (palabra.length > 3 && palabra.endsWith("s")) formas.push(palabra.slice(0, -1));
  if (palabra.length > 5 && palabra.endsWith("es")) formas.push(palabra.slice(0, -2));
  return formas.flatMap((f) => [f, ...(SINONIMOS[f] || [])]);
}

function coincide(c, texto) {
  const propias = palabrasDe([c.titulo, c.tema_titulo, c.resumen, c.descripcion, ...c.palabras].join(" "));
  const buscadas = palabrasDe(texto);
  const utiles = buscadas.filter((p) => p.length > 2); // deja fuera «de», «la», «en»…
  return (utiles.length ? utiles : buscadas).every((b) =>
    variantes(b).some((v) => propias.some((p) => p.startsWith(v))));
}

// ---- Tarjetas de la lista ----
const FORMATOS = {
  GEOJSON: ["GeoJSON", "Para páginas web y programas de mapas."],
  GPKG: ["GeoPackage", "El mejor para abrir en QGIS: ya trae los colores."],
  "SHP (ZIP)": ["Shapefile", "Para programas de mapas más antiguos."],
  CSV: ["Tabla CSV", "Para abrir en Excel u otra hoja de cálculo."],
  TIF: ["Imagen TIF", "Para análisis en programas de mapas."],
};

function descarga(d) {
  const [nombre, ayuda] = FORMATOS[d.formato] || [d.formato, ""];
  return `<li><a href="${esc(d.url)}" download>${esc(nombre)}${d.titulo ? `: ${esc(d.titulo)}` : ""}</a>${d.bytes ? ` · ${tamano(d.bytes)}` : ""}
    <span>${esc(ayuda)}</span></li>`;
}

const resumenDe = (c) => c.resumen || c.descripcion.split(/(?<=[.!?])\s/)[0];
const aviso = (c) => (c.advertencia ? `<p class="advertencia"><strong>Ten en cuenta:</strong> ${esc(c.advertencia)}</p>` : "");

function tarjeta(c, i) {
  const pendiente = c.estado !== "publicado";
  const geojson = c.descargas.find((d) => d.formato === "GEOJSON");
  return `
    <article class="conjunto" id="${esc(c.id)}">
      <div class="etiquetas">
        <span class="etiqueta">${esc(c.tema_titulo)}</span>
        ${pendiente ? '<span class="etiqueta pendiente">Pendiente</span>' : ""}
      </div>
      <h2>${esc(c.titulo)}</h2>
      <p>${esc(resumenDe(c))}</p>
      ${aviso(c)}
      <div class="acciones">
        ${geojson ? `<button type="button" class="boton principal-b" data-ver="${i}">Ver en el mapa</button>` : ""}
        <button type="button" class="boton" data-ficha="${i}">Más información</button>
      </div>
      ${c.descargas.length ? `<details><summary>Descargar</summary><ul class="descargas">${c.descargas.map(descarga).join("")}</ul></details>` : ""}
      <details><summary>Leer más</summary><p>${esc(c.descripcion)}</p></details>
      <details><summary>Cómo citarlo</summary>
        <p class="cita">${esc(c.atribucion)}</p>
        <button type="button" class="boton" data-copiar="${i}">Copiar cita</button>
      </details>
      <p class="licencia">${licencias(c)}</p>
    </article>`;
}

function licencias(c) {
  return c.licencias.map((l) =>
    `<a href="${esc(l.url)}" title="${esc(l.titulo)}">Uso libre con condiciones</a> (${esc(l.id)})`).join(", ");
}

function sinResultados(texto) {
  const usados = new Set(estado.catalogo.conjuntos.map((c) => c.tema));
  const temas = Object.entries(estado.catalogo.temas).filter(([id]) => usados.has(id));
  return `<div class="vacio">
    <p><strong>No encontramos nada${texto ? ` con «${esc(texto)}»` : ""}.</strong> Prueba con uno de estos temas:</p>
    <div class="acciones">${temas.map(([id, t]) => `<button type="button" class="boton" data-tema="${esc(id)}">${esc(t)}</button>`).join("")}</div>
    <div class="acciones"><button type="button" class="boton principal-b" data-tema="">Ver todos los mapas</button></div>
  </div>`;
}

function pintar() {
  const texto = $("buscar").value.trim();
  const tema = $("tema").value;
  const total = estado.catalogo.conjuntos.length;
  const lista = estado.catalogo.conjuntos.map((c, i) => [c, i]).filter(([c]) =>
    (!tema || c.tema === tema) && (!texto || coincide(c, texto)));
  $("conjuntos").innerHTML = lista.map(([c, i]) => tarjeta(c, i)).join("") || sinResultados(texto);
  $("resumen").textContent = lista.length === total ? `${total} mapas disponibles` : `${lista.length} de ${total} mapas`;
  marcarActivo();
}

function marcarActivo() {
  const id = estado.catalogo.conjuntos[estado.activo]?.id;
  document.querySelectorAll(".conjunto").forEach((e) => e.classList.toggle("activo", e.id === id));
}

// ---- Ficha: la información de la capa, sin salir del sitio ----
function abrirFicha(i) {
  const c = estado.catalogo.conjuntos[i];
  const fuentes = c.fuentes.map((f) =>
    `<li>${f.path ? `<a href="${esc(f.path)}">${esc(f.title)}</a>` : esc(f.title)}</li>`).join("");
  $("ficha-cuerpo").innerHTML = `
    <h2 id="ficha-titulo">${esc(c.titulo)}</h2>
    ${aviso(c)}
    <p>${esc(c.descripcion)}</p>
    <h3>De dónde vienen los datos</h3>
    <ul>${fuentes}</ul>
    <h3>Condiciones de uso</h3>
    <p>${c.licencias.map((l) => `<a href="${esc(l.url)}">${esc(l.titulo)}</a> (${esc(l.id)})`).join(", ")}. Puedes usar los datos si citas la fuente y respetas la licencia.</p>
    <h3>Cómo citarlo</h3>
    <p class="cita">${esc(c.atribucion)}</p>
    <button type="button" class="boton" data-copiar="${i}">Copiar cita</button>
    <p><a href="${esc(c.leeme)}">Ver la ficha técnica completa en GitHub</a></p>`;
  $("ficha").showModal();
  $("ficha").scrollTop = 0;
}

async function copiarCita(boton) {
  try {
    await navigator.clipboard.writeText(estado.catalogo.conjuntos[boton.dataset.copiar].atribucion);
    boton.textContent = "Cita copiada";
  } catch (e) {
    boton.textContent = "No se pudo copiar: selecciona el texto";
  }
  setTimeout(() => { boton.textContent = "Copiar cita"; }, 2500);
}

// ---- Mapa ----
// Los estilos vienen del campo "estilo" de cada datapackage.json (anchos en milímetros).
const MM_A_PX = 3.78;

function categoria(estilo, props) {
  if (estilo.tipo !== "categorias") return estilo;
  return estilo.categorias.find((k) => String(k.valor) === String(props[estilo.campo])) || { color: "#888888" };
}

function simbolo(estilo, props) {
  const k = categoria(estilo, props);
  const ancho = k.ancho ?? estilo.ancho ?? 0.3;
  return {
    color: estilo.borde || k.color, fillColor: k.color, opacity: 1,
    weight: ancho > 0 ? Math.max(0.75, ancho * MM_A_PX) : 0, stroke: ancho > 0,
    fillOpacity: estilo.relleno ?? 0.12, dashArray: (k.guiones ?? estilo.guiones) ? "6 4" : null,
  };
}

// Muestra de la leyenda: un cuadro para zonas y un trazo (con su grosor y guiones) para líneas.
function muestra(estilo, k, esLinea) {
  if (!esLinea) return `<i style="background:${esc(k.color)}"></i>`;
  const s = simbolo({ ...estilo, tipo: "simple", ...k }, {});
  return `<i class="trazo" style="border-top:${Math.max(2, s.weight)}px ${s.dashArray ? "dashed" : "solid"} ${esc(k.color)}"></i>`;
}

function ponerLeyenda(estilo, features) {
  let filas = "";
  if (estilo?.tipo === "categorias") {
    const presentes = new Set(features.map((f) => String((f.properties || {})[estilo.campo])));
    const esLinea = /Line/.test(features[0]?.geometry?.type);
    filas = estilo.categorias.filter((k) => presentes.has(String(k.valor))).map((k) =>
      `<span class="leyenda-item">${muestra(estilo, k, esLinea)}${esc(k.etiqueta)}</span>`).join("");
  }
  $("leyenda-filas").innerHTML = filas;
  $("leyenda").hidden = !filas;
  $("leyenda").open = !esCelular();
}

// Nombre legible y unidad de cada columna. Las que no estén aquí se muestran con su nombre sin guiones bajos.
const MESES = { ene: "enero", feb: "febrero", mar: "marzo", abr: "abril", may: "mayo", jun: "junio", jul: "julio",
  ago: "agosto", sep: "septiembre", oct: "octubre", nov: "noviembre", dic: "diciembre" };
const COLUMNAS = {
  nombre: ["Nombre"], parroquia: ["Parroquia"], clase: ["Tipo"], tipo: ["Tipo"], rango: ["Pendiente"],
  poblacion_2011: ["Habitantes (2011)"], viviendas_2011: ["Viviendas (2011)"], hogares_2011: ["Hogares (2011)"],
  area_ha: ["Área", "hectáreas"], area_m2: ["Área", "m²"], area_km2_aprox: ["Área aproximada", "km²"],
  area_drenada_km2: ["Área que drena", "km²"], longitud_m: ["Longitud", "m"], altura_m: ["Altura", "m"],
  elevacion_m: ["Altura sobre el mar", "m"], elevacion_media_m: ["Altura media sobre el mar", "m"],
  pendiente_media_grados: ["Pendiente media", "grados"], hand_medio_m: ["Altura media sobre el río", "m"],
  susceptibilidad: ["Posibilidad de inundación"], descripcion: ["Qué significa"], edificaciones: ["Edificaciones"],
  rio_cercano: ["Río más cercano"], lluvia_anual_mm: ["Lluvia al año", "mm"],
  mes_mas_lluvioso: ["Mes más lluvioso"], mes_mas_seco: ["Mes más seco"],
  anio_mas_lluvioso: ["Año más lluvioso"], anio_mas_seco: ["Año más seco"], periodo: ["Período"],
  temp_media_c: ["Temperatura media", "°C"], temp_max_c: ["Temperatura máxima", "°C"], temp_min_c: ["Temperatura mínima", "°C"],
  orden_strahler: ["Tamaño del cauce (1 a 4)"], intermitente: ["Se seca parte del año"],
  sentido_unico: ["Un solo sentido"], puente: ["Es puente"], ref: ["Código de la vía"], superficie: ["Superficie"],
  verificacion: ["Confianza de la detección"],
};
for (const [m, mes] of Object.entries(MESES)) COLUMNAS[`lluvia_${m}_mm`] = [`Lluvia en ${mes}`, "mm"];
// Columnas técnicas: siguen en los archivos para descargar, pero no ayudan al leer el mapa.
const OCULTAS = new Set(["codigo", "codigo_ine", "ubigeo", "plus_code", "osm_id", "osm_version", "osm_fecha", "admin_level",
  "highway", "waterway", "nivel", "fuente", "fuente_nombre", "licencia", "fecha_descarga", "ndvi", "ndvi_medio", "confianza",
  "presencia_2023", "piezas_unidas", "fraccion_urbana", "dentro_del_limite"]);
const SUPERFICIES = { asphalt: "asfalto", concrete: "concreto", paved: "pavimentada", unpaved: "sin pavimentar",
  dirt: "tierra", ground: "tierra", gravel: "grava", paving_stones: "adoquines", "concrete:plates": "placas de concreto",
  "concrete:lanes": "franjas de concreto", compacted: "tierra compactada", unhewn_cobblestone: "piedra", chipseal: "asfalto delgado",
  fine_gravel: "grava fina", grass: "hierba", pebblestone: "piedra pequeña" };

function valorLegible(columna, v, unidad) {
  if (typeof v === "boolean") return v ? "Sí" : "No";
  if (columna.startsWith("mes_mas_")) return MESES[v] || v;
  if (columna === "superficie") return SUPERFICIES[v] || v;
  if (typeof v !== "number" || columna.startsWith("anio_")) return v; // los años van sin punto de miles
  const texto = v.toLocaleString("es-VE", { maximumFractionDigits: Math.abs(v) >= 100 ? 0 : 1 });
  return unidad ? `${texto} ${unidad}` : texto;
}

function popup(props) {
  const filas = Object.entries(props).filter(([k, v]) => {
    if (v == null || v === "" || OCULTAS.has(k)) return false;
    if (k === "clase" && typeof v === "number") return false; // código de clase: ya se explica en otra columna
    return !(k === "altura_m" && v === 0); // 0 = altura desconocida
  }).map(([k, v]) => {
    const [nombre, unidad] = COLUMNAS[k] || [k.charAt(0).toUpperCase() + k.slice(1).replace(/_/g, " ")];
    return `<tr><td>${esc(nombre)}</td><td>${esc(valorLegible(k, v, unidad))}</td></tr>`;
  }).join("");
  return `<table>${filas}</table>`;
}

function quitarCapa() {
  if (estado.capa) mapa.removeLayer(estado.capa);
  estado.capa = null;
  estado.activo = null;
  ponerLeyenda(null, []);
}

async function ver(i, desplazar = true) {
  const c = estado.catalogo.conjuntos[i];
  const d = c.descargas.find((x) => x.formato === "GEOJSON");
  const pedido = ++estado.pedido;
  $("mapa-nota").textContent = "Cargando…";
  // En celular el mapa queda fuera de la vista: hay que llevar a la persona hasta él.
  if (desplazar && esCelular()) $("zona-mapa").scrollIntoView({ behavior: "smooth", block: "start" });
  try {
    const respuesta = await fetch(d.ruta);
    if (!respuesta.ok) throw new Error(respuesta.status);
    const datos = await respuesta.json();
    if (pedido !== estado.pedido) return;
    quitarCapa();
    const estilo = c.estilo || { tipo: "simple", color: COLORES[i % COLORES.length], ancho: 0.5, relleno: 0.12 };
    estado.capa = L.geoJSON(datos, {
      style: (f) => simbolo(estilo, f.properties || {}),
      pointToLayer: (f, latlng) => {
        const s = simbolo(estilo, f.properties || {});
        return L.circleMarker(latlng, { radius: 6, color: "#ffffff", fillColor: s.fillColor, fillOpacity: 0.9, weight: 1 });
      },
      onEachFeature: (f, capa) => capa.bindPopup(() => popup(f.properties || {}), { maxWidth: 300, maxHeight: 240 }),
    }).addTo(mapa);
    mapa.fitBounds(estado.capa.getBounds(), { padding: [30, 30], maxZoom: 15 });
    estado.activo = i;
    const tipo = datos.features[0]?.geometry?.type || "";
    const que = /Point/.test(tipo) ? "un punto" : /Line/.test(tipo) ? "una línea" : "una zona";
    $("mapa-nota").innerHTML = `<strong>${esc(c.titulo)}.</strong> Toca ${que} para saber qué hay.`;
    ponerLeyenda(estilo, datos.features);
    marcarActivo();
  } catch (e) {
    if (pedido === estado.pedido) $("mapa-nota").textContent = "No se pudo cargar el mapa. Revisa tu conexión e inténtalo de nuevo.";
  }
}

function limpiarMapa() {
  estado.pedido++; // descarta una carga que todavía esté en camino
  quitarCapa();
  marcarActivo();
  $("mapa-nota").textContent = AVISO_INICIAL;
}

function verTodo() {
  const caja = estado.catalogo.conjuntos.find((c) => c.tema === "limites" && c.extension)?.extension;
  if (!caja) return mapa.setView([7.6, -72.36], 11);
  const [oeste, sur, este, norte] = caja;
  mapa.fitBounds([[sur, oeste], [norte, este]], { padding: [30, 30] });
}

function volverALista() {
  (document.querySelector(".conjunto.activo") || $("lista")).scrollIntoView({ behavior: "smooth", block: "start" });
}

async function iniciar() {
  estado.catalogo = await (await fetch("catalogo.json")).json();
  const repo = estado.catalogo.repositorio;
  $("enlace-repo").href = repo;
  $("enlace-contribuir").href = `${repo}/blob/main/CONTRIBUIR.md`;
  $("actualizado").textContent =
    new Date(estado.catalogo.actualizado).toLocaleDateString("es-VE", { dateStyle: "long" });
  const usados = new Set(estado.catalogo.conjuntos.map((c) => c.tema));
  $("tema").innerHTML += Object.entries(estado.catalogo.temas)
    .filter(([id]) => usados.has(id)).map(([id, t]) => `<option value="${esc(id)}">${esc(t)}</option>`).join("");
  $("buscar").addEventListener("input", pintar);
  $("tema").addEventListener("change", pintar);
  document.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.ver) ver(Number(b.dataset.ver));
    else if (b.dataset.ficha) abrirFicha(Number(b.dataset.ficha));
    else if (b.dataset.copiar) copiarCita(b);
    else if (b.dataset.tema != null) {
      $("buscar").value = "";
      $("tema").value = b.dataset.tema;
      pintar();
    }
  });
  $("btn-volver").addEventListener("click", volverALista);
  $("btn-todo").addEventListener("click", verTodo);
  $("btn-limpiar").addEventListener("click", limpiarMapa);
  pintar();
  const inicial = estado.catalogo.conjuntos.findIndex((c) => c.tema === "limites" && c.estado === "publicado");
  if (inicial >= 0) ver(inicial, false);
  else limpiarMapa();
}

iniciar();
