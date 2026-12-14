// Catálogo de datos del municipio Junín: lista de capas + mapa de vista previa.
const COLORES = ["#1d6b4f", "#b5462f", "#2f5fb5", "#8a5a00", "#6b2f8a"];
const estado = { catalogo: null, capa: null, activo: null };

const mapa = L.map("mapa", { zoomControl: true }).setView([7.6, -72.36], 11);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">colaboradores de OpenStreetMap</a>',
}).addTo(mapa);

const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const tamano = (b) => (b == null ? "" : b < 1e6 ? `${Math.max(1, Math.round(b / 1e3))} KB` : `${(b / 1e6).toFixed(1)} MB`);

function tarjeta(c, i) {
  const pendiente = c.estado !== "publicado";
  const geojson = c.descargas.find((d) => d.formato === "GEOJSON");
  const descargas = c.descargas.map((d) =>
    `<a class="boton" href="${esc(d.url)}" download>${esc(d.formato)}${d.bytes ? ` · ${tamano(d.bytes)}` : ""}</a>`).join("");
  return `
    <article class="conjunto" id="${esc(c.id)}">
      <div class="etiquetas">
        <span class="etiqueta">${esc(c.tema_titulo)}</span>
        ${c.licencias.map((l) => `<a class="etiqueta" href="${esc(l.url)}">${esc(l.id)}</a>`).join("")}
        ${pendiente ? '<span class="etiqueta pendiente">Pendiente</span>' : ""}
      </div>
      <h2>${esc(c.titulo)}</h2>
      <p>${esc(c.descripcion)}</p>
      <p class="cita"><strong>Cómo citarlo:</strong> ${esc(c.atribucion)}</p>
      <div class="acciones">
        ${geojson ? `<button class="boton principal-b" data-ver="${i}">Ver en el mapa</button>` : ""}
        ${descargas}
        <a class="mas" href="${esc(c.leeme)}">Más información</a>
      </div>
    </article>`;
}

function pintar() {
  const texto = document.getElementById("buscar").value.trim().toLowerCase();
  const tema = document.getElementById("tema").value;
  const lista = estado.catalogo.conjuntos.map((c, i) => [c, i]).filter(([c]) =>
    (!tema || c.tema === tema) &&
    (!texto || [c.titulo, c.descripcion, ...c.palabras].join(" ").toLowerCase().includes(texto)));
  document.getElementById("conjuntos").innerHTML = lista.map(([c, i]) => tarjeta(c, i)).join("");
  document.getElementById("resumen").textContent =
    `${lista.length} de ${estado.catalogo.conjuntos.length} conjunto(s) de datos`;
  if (estado.activo != null) document.getElementById(estado.catalogo.conjuntos[estado.activo].id)?.classList.add("activo");
}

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
    fillOpacity: estilo.relleno ?? 0.12, dashArray: estilo.guiones ? "6 4" : null,
  };
}

function leyenda(estilo, features) {
  if (estilo.tipo !== "categorias") return "";
  const presentes = new Set(features.map((f) => String((f.properties || {})[estilo.campo])));
  const filas = estilo.categorias.filter((k) => presentes.has(String(k.valor))).map((k) =>
    `<span class="leyenda-item"><i style="background:${esc(k.color)}"></i>${esc(k.etiqueta)}</span>`).join("");
  return filas ? `<span class="leyenda">${filas}</span>` : "";
}

function popup(props) {
  const filas = Object.entries(props).map(([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join("");
  return `<table>${filas}</table>`;
}

async function ver(i) {
  const c = estado.catalogo.conjuntos[i];
  const d = c.descargas.find((x) => x.formato === "GEOJSON");
  const nota = document.getElementById("mapa-nota");
  nota.textContent = "Cargando…";
  nota.hidden = false;
  try {
    const datos = await (await fetch(d.ruta)).json();
    if (estado.capa) mapa.removeLayer(estado.capa);
    const estilo = c.estilo || { tipo: "simple", color: COLORES[i % COLORES.length], ancho: 0.5, relleno: 0.12 };
    estado.capa = L.geoJSON(datos, {
      style: (f) => simbolo(estilo, f.properties || {}),
      pointToLayer: (f, latlng) => {
        const s = simbolo(estilo, f.properties || {});
        return L.circleMarker(latlng, { radius: 6, color: "#ffffff", fillColor: s.fillColor, fillOpacity: 0.9, weight: 1 });
      },
      onEachFeature: (f, capa) => capa.bindPopup(popup(f.properties || {}), { maxWidth: 360 }),
    }).addTo(mapa);
    mapa.fitBounds(estado.capa.getBounds(), { padding: [30, 30], maxZoom: 15 });
    estado.activo = i;
    nota.innerHTML = `${esc(c.titulo)} · ${datos.features.length} objeto(s). Pulsa un objeto para ver sus datos.` +
      leyenda(estilo, datos.features);
    pintar();
  } catch (e) {
    nota.textContent = "No se pudo cargar la capa.";
  }
}

async function iniciar() {
  estado.catalogo = await (await fetch("catalogo.json")).json();
  const repo = estado.catalogo.repositorio;
  document.getElementById("enlace-repo").href = repo;
  document.getElementById("enlace-contribuir").href = `${repo}/blob/main/CONTRIBUIR.md`;
  document.getElementById("actualizado").textContent =
    new Date(estado.catalogo.actualizado).toLocaleDateString("es-VE", { dateStyle: "long" });
  const usados = new Set(estado.catalogo.conjuntos.map((c) => c.tema));
  document.getElementById("tema").innerHTML += Object.entries(estado.catalogo.temas)
    .filter(([id]) => usados.has(id)).map(([id, t]) => `<option value="${esc(id)}">${esc(t)}</option>`).join("");
  document.getElementById("buscar").addEventListener("input", pintar);
  document.getElementById("tema").addEventListener("change", pintar);
  document.getElementById("conjuntos").addEventListener("click", (e) => {
    const b = e.target.closest("[data-ver]");
    if (b) ver(Number(b.dataset.ver));
  });
  pintar();
  const inicial = estado.catalogo.conjuntos.findIndex((c) => c.tema === "limites" && c.estado === "publicado");
  if (inicial >= 0) ver(inicial);
}

iniciar();
