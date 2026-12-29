// Catálogo de datos del municipio Junín: lista de capas + mapa de vista previa.
const COLORES = ["#1d6b4f", "#b5462f", "#2f5fb5", "#8a5a00", "#6b2f8a"];
const AVISO_INICIAL = "Pulsa «Ver en el mapa» en cualquier tema de la lista.";
// "capas" guarda lo que está en el mapa: número del conjunto -> { capa, estilo, features, tipo }.
// "turno" cambia al empezar de nuevo (ver solo una capa o limpiar): lo que llegue de un turno viejo se descarta.
const estado = { catalogo: null, capas: new Map(), cargando: new Set(), ultimo: null, turno: 0 };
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
        ${geojson ? `<button type="button" class="boton principal-b" data-ver="${i}">Ver en el mapa</button>
        <button type="button" class="boton" data-capa="${i}">Añadir al mapa</button>` : ""}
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

// Resalta las tarjetas que están en el mapa y pone en sus botones la acción que corresponde.
function marcarActivo() {
  document.querySelectorAll("[data-capa]").forEach((boton) => {
    const i = Number(boton.dataset.capa);
    const puesta = estado.capas.has(i);
    const tarjeta = boton.closest(".conjunto");
    const ver = tarjeta.querySelector("[data-ver]");
    tarjeta.classList.toggle("activo", puesta);
    boton.textContent = puesta ? "Quitar del mapa" : "Añadir al mapa";
    boton.hidden = !puesta && !estado.capas.size; // sin nada en el mapa basta con «Ver en el mapa»
    ver.textContent = puesta ? "Ver solo esta" : "Ver en el mapa";
    ver.hidden = puesta && estado.capas.size === 1;
  });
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

// Muestra de la leyenda: un cuadro para zonas, un círculo para puntos y un trazo para líneas.
function muestra(estilo, k, tipo) {
  if (tipo !== "línea") return `<i class="${tipo === "punto" ? "circulo" : ""}" style="background:${estilo.relleno === 0 ? "none" : esc(k.color)};border-color:${esc(k.color)}"></i>`;
  const s = simbolo({ ...estilo, tipo: "simple", ...k }, {});
  return `<i class="trazo" style="border-top:${Math.max(2, s.weight)}px ${s.dashArray ? "dashed" : "solid"} ${esc(k.color)}"></i>`;
}

function filasLeyenda({ estilo, features }) {
  let clases = [{ ...estilo, etiqueta: "" }];
  if (estilo.tipo === "categorias") {
    const presentes = new Set(features.map((f) => String((f.properties || {})[estilo.campo])));
    clases = estilo.categorias.filter((k) => presentes.has(String(k.valor)));
  }
  return clases;
}

// Panel sobre el mapa: qué capas hay, sus colores, su transparencia y cómo quitarlas.
function pintarPanel() {
  const varias = estado.capas.size > 1;
  $("leyenda-filas").innerHTML = [...estado.capas].map(([i, x]) => {
    const c = estado.catalogo.conjuntos[i];
    const clases = filasLeyenda(x);
    const simple = x.estilo.tipo !== "categorias";
    return `<section class="leyenda-capa">
      <p class="leyenda-titulo">${simple ? muestra(x.estilo, clases[0], x.tipo) : ""}<strong>${esc(c.titulo)}</strong>
        ${varias ? `<button type="button" class="quitar" data-quitar="${i}" aria-label="Quitar ${esc(c.titulo)}">Quitar</button>` : ""}</p>
      ${simple ? "" : clases.map((k) => `<span class="leyenda-item">${muestra(x.estilo, k, x.tipo)}${esc(k.etiqueta)}</span>`).join("")}
      ${varias ? `<label class="transparencia">Transparencia
        <input type="range" min="0" max="90" step="10" value="${x.transparencia}" data-transparencia="${i}"></label>` : ""}
    </section>`;
  }).join("");
  $("leyenda-resumen").textContent = varias ? `Capas en el mapa (${estado.capas.size})` : "Colores del mapa";
  if ($("leyenda").hidden) $("leyenda").open = !esCelular(); // después se respeta si la persona la abrió o cerró
  $("leyenda").hidden = !estado.capas.size;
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

// Cada conjunto va en su propio panel de Leaflet: así se ordena y se hace transparente por separado.
// De abajo hacia arriba: zonas rellenas, edificaciones, contornos, líneas y puntos.
function panelDe(i, estilo, tipo) {
  const nombre = `conjunto-${i}`;
  const panel = mapa.getPane(nombre) || mapa.createPane(nombre);
  const nivel = tipo === "punto" ? 4 : tipo === "línea" ? 3 : (estilo.relleno ?? 0.12) < 0.3 ? 2 : estilo.tipo === "simple" ? 1 : 0;
  panel.style.zIndex = 410 + nivel;
  panel.style.opacity = 1;
  return nombre;
}

function ponerTransparencia(i, valor) {
  estado.capas.get(i).transparencia = valor;
  mapa.getPane(`conjunto-${i}`).style.opacity = 1 - valor / 100;
}

// Recuerda a qué dato pertenece cada zona dibujada, para saber qué hay donde se toca.
const zonas = new WeakMap();
function registrar(capa, i, props) {
  if (capa.eachLayer) capa.eachLayer((x) => registrar(x, i, props));
  else if (capa.getElement?.()) zonas.set(capa.getElement(), { i, props });
}

// Distancia en píxeles entre el toque y un punto, una línea o un grupo de ellos.
function distancia(capa, toque) {
  if (capa.eachLayer) return Math.min(...capa.getLayers().map((x) => distancia(x, toque)));
  if (capa.getLatLng) return mapa.latLngToLayerPoint(capa.getLatLng()).distanceTo(toque);
  return capa.closestLayerPoint(toque)?.distance ?? Infinity;
}

// Al tocar el mapa junta los datos de todas las capas en ese lugar, también las que quedan debajo.
// En líneas y puntos toma el más cercano, porque son finos para el dedo; en zonas, solo la que está justo ahí.
const MARGEN_PX = 12;
function consultar(e) {
  const halladas = new Map();
  for (const el of document.elementsFromPoint(e.originalEvent.clientX, e.originalEvent.clientY)) {
    const z = zonas.get(el);
    if (z && !halladas.has(z.i)) halladas.set(z.i, z.props);
  }
  for (const [i, x] of estado.capas) {
    if (x.tipo === "zona") continue;
    let minima = MARGEN_PX;
    x.capa.eachLayer((figura) => {
      const d = distancia(figura, e.layerPoint);
      if (d <= minima) {
        minima = d;
        halladas.set(i, figura.feature.properties || {});
      }
    });
  }
  if (!halladas.size) return;
  const varias = estado.capas.size > 1;
  const html = [...estado.capas.keys()].filter((i) => halladas.has(i)).map((i) =>
    (varias ? `<h3>${esc(estado.catalogo.conjuntos[i].titulo)}</h3>` : "") + popup(halladas.get(i))).join("");
  // La ventana no debe quedar debajo de la leyenda ni de los botones de zoom.
  if (esCelular()) $("leyenda").open = false;
  const libre = $("leyenda").open ? $("leyenda").offsetWidth + 25 : 50;
  L.popup({ maxWidth: Math.min(300, mapa.getSize().x - 110), maxHeight: 260, autoPanPaddingTopLeft: [libre, 10], autoPanPaddingBottomRight: [10, 10] })
    .setLatLng(e.latlng).setContent(html).openOn(mapa);
}

function sacar(i) {
  const x = estado.capas.get(i);
  if (x) mapa.removeLayer(x.capa);
  estado.capas.delete(i);
}

// Pone al día la nota, el panel y las tarjetas con lo que hay en el mapa.
function actualizarMapa() {
  const puestas = [...estado.capas.keys()];
  let nota = AVISO_INICIAL;
  if (estado.cargando.size) nota = "Cargando…";
  else if (puestas.length > 1) nota = `<strong>${puestas.length} capas en el mapa.</strong> Toca un lugar para comparar sus datos.`;
  else if (puestas.length) {
    const { tipo } = estado.capas.get(puestas[0]);
    nota = `<strong>${esc(estado.catalogo.conjuntos[puestas[0]].titulo)}.</strong> Toca ${tipo === "punto" ? "un punto" : `una ${tipo}`} para saber qué hay.`;
  }
  $("mapa-nota").innerHTML = nota;
  pintarPanel();
  marcarActivo();
}

async function cargar(i, { solo, desplazar = true }) {
  if (solo) {
    estado.turno++;
    estado.cargando.clear();
  } else if (estado.cargando.has(i)) return;
  const turno = estado.turno;
  const c = estado.catalogo.conjuntos[i];
  estado.ultimo = i;
  estado.cargando.add(i);
  $("mapa-nota").textContent = "Cargando…";
  // En celular el mapa queda fuera de la vista: hay que llevar a la persona hasta él.
  if (desplazar && esCelular()) $("zona-mapa").scrollIntoView({ behavior: "smooth", block: "start" });
  try {
    if (!estado.capas.has(i)) {
      const respuesta = await fetch(c.descargas.find((x) => x.formato === "GEOJSON").ruta);
      if (!respuesta.ok) throw new Error(respuesta.status);
      const datos = await respuesta.json();
      if (turno !== estado.turno) return;
      const estilo = c.estilo || { tipo: "simple", color: COLORES[i % COLORES.length], ancho: 0.5, relleno: 0.12 };
      const geometria = datos.features[0]?.geometry?.type || "";
      const tipo = /Point/.test(geometria) ? "punto" : /Line/.test(geometria) ? "línea" : "zona";
      const pane = panelDe(i, estilo, tipo);
      const capa = L.geoJSON(datos, {
        pane,
        // Los puntos ya traen su estilo; si se devolviera otro aquí, lo reemplazaría.
        style: (f) => (tipo === "punto" ? {} : simbolo(estilo, f.properties || {})),
        pointToLayer: (f, latlng) => {
          const s = simbolo(estilo, f.properties || {});
          return L.circleMarker(latlng, { pane, radius: 6, color: "#ffffff", fillColor: s.fillColor, fillOpacity: 0.9, weight: 1 });
        },
      }).addTo(mapa);
      if (tipo === "zona") capa.eachLayer((x) => registrar(x, i, x.feature.properties || {}));
      estado.capas.set(i, { capa, estilo, tipo, features: datos.features, transparencia: 0 });
    }
    if (solo) {
      [...estado.capas.keys()].filter((k) => k !== i).forEach(sacar);
      ponerTransparencia(i, 0);
      mapa.fitBounds(estado.capas.get(i).capa.getBounds(), { padding: [30, 30], maxZoom: 15 });
    }
    mapa.closePopup();
    estado.cargando.delete(i);
    actualizarMapa();
  } catch (e) {
    if (turno !== estado.turno) return;
    estado.cargando.delete(i);
    actualizarMapa();
    $("mapa-nota").textContent = `No se pudo cargar «${c.titulo}». Revisa tu conexión e inténtalo de nuevo.`;
  }
}

const verSolo = (i, desplazar = true) => cargar(i, { solo: true, desplazar });
const alternar = (i) => (estado.capas.has(i) ? quitar(i) : cargar(i, { solo: false }));

function quitar(i) {
  sacar(i);
  mapa.closePopup();
  actualizarMapa();
}

function limpiarMapa() {
  estado.turno++; // descarta las cargas que todavía estén en camino
  estado.cargando.clear();
  [...estado.capas.keys()].forEach(sacar);
  mapa.closePopup();
  actualizarMapa();
}

function verTodo() {
  const caja = estado.catalogo.conjuntos.find((c) => c.tema === "limites" && c.extension)?.extension;
  if (!caja) return mapa.setView([7.6, -72.36], 11);
  const [oeste, sur, este, norte] = caja;
  mapa.fitBounds([[sur, oeste], [norte, este]], { padding: [30, 30] });
}

function volverALista() {
  ($(estado.catalogo.conjuntos[estado.ultimo]?.id) || $("lista")).scrollIntoView({ behavior: "smooth", block: "start" });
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
    if (b.dataset.ver) verSolo(Number(b.dataset.ver));
    else if (b.dataset.capa) alternar(Number(b.dataset.capa));
    else if (b.dataset.quitar) quitar(Number(b.dataset.quitar));
    else if (b.dataset.ficha) abrirFicha(Number(b.dataset.ficha));
    else if (b.dataset.copiar) copiarCita(b);
    else if (b.dataset.tema != null) {
      $("buscar").value = "";
      $("tema").value = b.dataset.tema;
      pintar();
    }
  });
  $("leyenda-filas").addEventListener("input", (e) => {
    if (e.target.dataset.transparencia) ponerTransparencia(Number(e.target.dataset.transparencia), Number(e.target.value));
  });
  mapa.on("click", consultar);
  $("btn-volver").addEventListener("click", volverALista);
  $("btn-todo").addEventListener("click", verTodo);
  $("btn-limpiar").addEventListener("click", limpiarMapa);
  pintar();
  const inicial = estado.catalogo.conjuntos.findIndex((c) => c.tema === "limites" && c.estado === "publicado");
  if (inicial >= 0) verSolo(inicial, false);
  else limpiarMapa();
}

iniciar();
