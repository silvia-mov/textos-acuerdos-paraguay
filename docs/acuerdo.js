/* Común a las páginas de cada acuerdo: buscador en los textos (textos.json) y buscador de productos (opcional). */
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
const sinT = s => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const fmt = n => n.toLocaleString("es-PY");
/* «ncm 1005.90.10» o «partida 0201» se buscan igual que el código solo. */
const sinPrefijo = v => v.replace(/^(?:ncm|naladisa|naladi|sa|codigo|item|posicion|partida|subpartida)\.?\s*:?\s*(?=\d[\d.\s-]*$)/, "").replace(/^(\d[\d.\s-]*\d)$/, x => x.replace(/-/g, ""));
const junta = s => sinT(s).replace(/\s+/g, " ").trim();

/* Lo común a los dos buscadores: carga con aviso y reintento, total anunciado (role=status) y botón «Ver más».
   buscar(texto) devuelve la lista de resultados; pintar(resultados visibles) los muestra. */
function buscador({q, salida, archivo, listo, buscar, pintar, paso, total, nada, errorCarga, espera, filtro, extra, revisar, corto}) {
  const aviso = document.createElement("div"), pie = document.createElement("div");
  aviso.className = pie.className = "chica";
  aviso.setAttribute("role", "status");
  aviso.style.margin = "8px 0";
  salida.before(aviso);
  salida.after(pie);
  const mas = document.createElement("div");
  if (extra) { mas.className = "chica"; aviso.after(mas); }
  let estado = "cargando", res = [], ver = paso, t0;
  const boton = (texto, accion) => {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = texto; b.className = "mas"; b.addEventListener("click", accion);
    pie.replaceChildren(b);
  };
  function cargar() {
    estado = "cargando"; mostrar();
    fetch(archivo).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(d => { if (!Array.isArray(d)) throw new Error("formato"); listo(d); estado = "listo"; })
      .catch(() => { estado = "error"; })
      .then(mostrar);
  }
  function mostrar() {
    const v = junta(q.value);
    res = []; ver = paso; salida.innerHTML = ""; pie.replaceChildren(); aviso.textContent = ""; mas.innerHTML = "";
    const solo = filtro && filtro.checked;
    if (!v && !solo) return;
    if (v && v.length < 3 && !(corto && corto.test(v))) { aviso.textContent = "Escribí al menos 3 letras o números."; return; }
    const mal = v && revisar && revisar(v);
    if (mal) { aviso.textContent = mal; return; }
    if (extra) extra(v, mas);
    if (estado === "cargando") { aviso.textContent = "Cargando… la búsqueda aparece sola cuando termine."; return; }
    if (estado === "error") { aviso.textContent = errorCarga; boton("Reintentar", cargar); return; }
    res = buscar(v);
    if (!res.length) { aviso.textContent = nada(); return; }
    dibujar();
  }
  function dibujar() {
    const n = Math.min(ver, res.length);
    aviso.textContent = total(res.length) + (n < res.length ? ` Se muestran los primeros ${fmt(n)}.` : "");
    pintar(salida, res.slice(0, n));
    if (n < res.length) boton(`Ver ${fmt(Math.min(paso, res.length - n))} más`, () => {
      ver += paso; dibujar();
      // El foco pasa al primer resultado nuevo.
      const nuevo = salida.querySelectorAll(".r, tbody tr")[n], f = nuevo && (nuevo.querySelector("a") || nuevo);
      if (f) { if (f === nuevo) f.tabIndex = -1; f.focus({preventScroll: true}); }
    });
    else pie.replaceChildren();
  }
  if (filtro) filtro.addEventListener("change", mostrar);
  q.addEventListener("input", () => { clearTimeout(t0); t0 = setTimeout(mostrar, espera); });
  cargar();
}

(function () {
  const q = document.getElementById("q-txt");
  if (!q) return;
  let T = [], L;
  /* window.LISTAS_TXT (opcional): archivo que dice en qué listas de productos está cada código. */
  const listas = !window.LISTAS_TXT ? null : (escrito, el) => {
    const v = sinPrefijo(escrito), cod = v.replace(/\D/g, "");
    if (!/^\d[\d.\s]*$/.test(v) || cod.length < 4 || cod.length > 8) return;
    const dibujar = () => {
      // El código figura tal cual (o es el comienzo de otros), o la lista solo trae una partida más corta que lo abarca.
      const todos = L[0].todos, lista = x => x.codigos === "todos" ? todos : x.codigos, esta = x => (" " + lista(x)).includes(" " + cod);
      const mayor = x => lista(x).split(" ").filter(c => c.length >= 4 && c.length < cod.length && cod.startsWith(c)).sort((a, b) => b.length - a.length)[0];
      const punto = c => c.length > 4 ? c.slice(0, 4) + "." + c.slice(4).replace(/(..)(?=.)/g, "$1.") : c.slice(0, 2) + "." + c.slice(2);
      const li = (x, n) => `<li><a href="textos/${x.id}.txt">${esc(x.titulo)}</a>${n}</li>`;
      const r = L.slice(1).filter(esta), p = L.slice(1).filter(x => !esta(x) && mayor(x));
      el.innerHTML = r.length || p.length ? (r.length ? `<p>El código ${esc(v)} está en estas listas de productos, que se abren aparte:</p><ul>` +
        r.map(x => li(x, "")).join("") + "</ul>" : `<p>El código ${esc(v)} no figura tal cual en las ${L.length - 1} listas de productos pasadas a texto.</p>`) +
        (p.length ? `<p>${r.length ? "En estas otras no está el código, sino" : "En estas está"} una partida o subpartida más amplia, que empieza igual:</p><ul>` +
        p.map(x => li(x, ` (${punto(mayor(x))})`)).join("") + "</ul>" : "")
        : `<p>El código ${esc(v)} no aparece en las ${L.length - 1} listas de productos pasadas a texto.</p>`;
    };
    if (L) return dibujar();
    fetch(window.LISTAS_TXT).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(d => { L = d; if (junta(q.value) === escrito) dibujar(); })
      .catch(() => { if (junta(q.value) === escrito) el.textContent = "No se pudo comprobar en qué listas está el código. Están más abajo, en «Los documentos»."; });
  };
  // Texto sin tildes ni mayúsculas, con el mismo largo que el original para poder resaltar el fragmento.
  const plano = s => { const p = sinT(s); return p.length === s.length ? p : Array.from(s, c => { const x = sinT(c); return x.length === c.length ? x : c; }).join(""); };
  buscador({
    q, salida: document.getElementById("r-txt"), archivo: "textos.json", paso: 15, espera: 200, extra: listas,
    listo: d => { T = d.map(x => ({...x, texto: x.texto.normalize("NFC")})); },
    buscar: v => {
      v = sinPrefijo(v);
      const cod = /^\d[\d.\s]*$/.test(v) ? v.replace(/\D/g, "") : "";
      // Entre palabras vale cualquier espacio o salto de línea; un código se encuentra con puntos o sin ellos.
      const re = new RegExp(cod.length >= 6 && cod.length <= 10 ? cod.split("").join("[. ]?") : v.replace(/\bdraw[ -]?back\b/g, "draw back").split(" ").map(x => x.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("\\s+").replace("draw\\s+back", "draw[\\s-]*back"), "g"), res = [];
      T.forEach(d => {
        d.plano = d.plano || plano(d.texto);
        let n = 0; const frag = [];
        for (const m of d.plano.matchAll(re)) { if (n++ < 3) frag.push([m.index, m[0].length]); }
        if (n) res.push({d, n, frag});
      });
      return res.sort((a, b) => b.n - a.n);
    },
    pintar: (el, res) => {
      const lim = s => esc(s.replace(/\s+/g, " "));
      el.innerHTML = res.map(({d, n, frag}) =>
        `<div class="r"><a href="textos/${d.id}.txt"><b>${esc(d.titulo)}</b></a> <span class="chica">· ${n === 1 ? "1 vez" : fmt(n) + " veces"}${n > 3 ? " (se muestran las 3 primeras)" : ""}</span>` +
        (d.aviso ? `<div class="det"><b>Nota:</b> ${esc(d.aviso)}</div>` : "") +
        frag.map(([i, l]) => `<div class="det">…${lim(d.texto.slice(Math.max(0, i - 110), i))}<mark>${lim(d.texto.slice(i, i + l))}</mark>${lim(d.texto.slice(i + l, i + l + 110))}…</div>`).join("") + "</div>").join("");
    },
    total: n => n === 1 ? "1 documento." : `${fmt(n)} documentos.`,
    nada: () => T.length === 1 ? "No aparece en el documento en el que se busca." : `No aparece en los ${fmt(T.length)} documentos en los que se busca.`,
    errorCarga: "No se pudieron cargar los textos. Puede ser un problema de conexión."
  });
})();

/* Buscador de productos: window.PRODUCTOS = {archivo, columnas: [títulos], fila: r => [celdas HTML],
   filtro (opcional): {texto, prueba: r => sí o no}, una casilla que se combina con lo escrito,
   preparar (opcional): lo leído => las filas, si el archivo viene resumido,
   digitos (opcional): {de, a, aviso}, largo que acepta un código,
   codigos (opcional): r => [todos los códigos con los que se encuentra],
   corto (opcional): búsquedas de menos de 3 letras que se aceptan, por ejemplo un capítulo,
   porCodigo (opcional): (lo escrito, las filas) => las filas de ese código, o null si no es un código}; código en r[0], descripción en r[1]. */
(function () {
  const cfg = window.PRODUCTOS, q = document.getElementById("q-prod");
  if (!cfg || !q) return;
  const t = document.getElementById("t-prod");
  let P = [], filtro;
  if (cfg.filtro) {
    const l = document.createElement("label");
    filtro = document.createElement("input"); filtro.type = "checkbox"; filtro.id = "f-prod";
    l.className = "casilla"; l.append(filtro, " " + cfg.filtro.texto);
    q.after(l);
  }
  buscador({
    q, filtro, corto: cfg.corto, salida: t.closest(".tw") || t, archivo: cfg.archivo, paso: 80, espera: 150,
    listo: d => { P = cfg.preparar ? cfg.preparar(d) : d; if (cfg.listo) cfg.listo(P); P.forEach(r => { r.busca = junta(r[1]); }); },
    buscar: v => {
      const crudo = v; v = sinPrefijo(v);
      const propio = cfg.porCodigo && cfg.porCodigo(v, P);
      if (propio) return propio;
      const dig = v.replace(/\D/g, ""), conNcm = /^ncm/.test(crudo) && crudo !== v && P.some(r => r.busca.includes(" ncm ")), esCod = /^\d[\d.\s]*$/.test(v);
      return P.filter(r => (!filtro || !filtro.checked || cfg.filtro.prueba(r)) && (conNcm ? r.busca.includes(" ncm " + dig) : esCod ? (cfg.codigos ? cfg.codigos(r) : [r[0]]).some(c => { const x = c.replace(/\D/g, ""); return x.startsWith(dig) || (x.length >= 4 && dig.startsWith(x)); }) : r.busca.includes(v)));
    },
    pintar: (el, res) => {
      el.innerHTML = '<table id="t-prod"><thead><tr>' + cfg.columnas.map(c => `<th>${c}</th>`).join("") + "</tr></thead><tbody>" +
        res.map(r => "<tr>" + cfg.fila(r).map((c, i) => `<td${i === 0 ? ' class="cod"' : ""}>${c}</td>`).join("") + "</tr>").join("") + "</tbody></table>";
    },
    total: n => n === 1 ? "1 resultado." : `${fmt(n)} resultados.`,
    revisar: v => { const n = v.replace(/\D/g, "").length; return cfg.digitos && /^\d[\d.\s]*$/.test(v) && (n < cfg.digitos.de || n > cfg.digitos.a) ? cfg.digitos.aviso : ""; },
    nada: () => "No hay productos con esa búsqueda.",
    errorCarga: "No se pudieron cargar los productos. Puede ser un problema de conexión."
  });
})();

/* Los bloques que se deslizan de costado también se pueden recorrer con el teclado. */
document.querySelectorAll(".tw, .tlx").forEach(b => {
  if (b.scrollWidth > b.clientWidth) { b.tabIndex = 0; b.setAttribute("role", "group"); b.setAttribute("aria-label", b.classList.contains("tlx") ? "Línea de tiempo, se desliza de costado" : "Tabla, se desliza de costado"); }
});
