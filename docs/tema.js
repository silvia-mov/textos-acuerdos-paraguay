/* Botón Claro / Oscuro: la página recuerda la elección (si el navegador lo permite). */
(function () {
  var r = document.documentElement;
  var b = document.createElement("button");
  b.type = "button"; b.className = "boton-tema";
  var st = document.createElement("style");
  st.textContent = ".boton-tema{position:fixed;top:10px;right:12px;z-index:50;font:600 13px/1 'Public Sans',system-ui,sans-serif;padding:8px 12px;border-radius:99px;border:1px solid var(--line,#ccc);background:var(--panel,#fff);color:var(--text,#222);cursor:pointer;box-shadow:0 1px 4px rgba(0,0,0,.12)}@media print{.boton-tema{display:none}}@media (min-width:701px){.aviso-top{padding-right:150px!important;padding-left:150px!important}}@media (max-width:700px){.boton-tema{top:6px;right:8px;font-size:12px;padding:6px 9px}.aviso-top{padding-right:108px!important;text-align:left!important}}";
  document.head.appendChild(st);
  function sistema() { return matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"; }
  function aplicar(t) {
    if (t) r.setAttribute("data-theme", t); else r.removeAttribute("data-theme");
    var ef = t || sistema();
    document.querySelectorAll('picture source[media*="prefers-color-scheme"], picture source[data-orig]').forEach(function (s) {
      if (!s.dataset.orig) s.dataset.orig = s.media;
      s.media = t ? (ef === "dark" ? "all" : "not all") : s.dataset.orig;
    });
    b.textContent = ef === "dark" ? "Modo claro" : "Modo oscuro";
    b.setAttribute("aria-label", ef === "dark" ? "Cambiar a modo claro" : "Cambiar a modo oscuro");
  }
  var guardado = null;
  try { guardado = localStorage.getItem("tema"); } catch (e) {}
  aplicar(guardado === "light" || guardado === "dark" ? guardado : null);
  b.addEventListener("click", function () {
    var nuevo = (r.getAttribute("data-theme") || sistema()) === "dark" ? "light" : "dark";
    try { localStorage.setItem("tema", nuevo); } catch (e) {}
    aplicar(nuevo);
  });
  document.body.appendChild(b);
})();

/* Datawrapper: alto automático y modo claro/oscuro sincronizado con el botón de la página */
(function () {
  window.addEventListener("message", function (e) {
    var h = e.data && e.data["datawrapper-height"]; if (!h) return;
    document.querySelectorAll("iframe.dw-embed").forEach(function (f) { if (f.contentWindow === e.source) for (var k in h) f.style.height = h[k] + "px"; });
  });
  var mq = window.matchMedia("(prefers-color-scheme: dark)");
  function oscuro() { var t = document.documentElement.getAttribute("data-theme"); return t ? t === "dark" : mq.matches; }
  function aplicar() {
    var d = oscuro();
    document.querySelectorAll("iframe.dw-embed").forEach(function (f) {
      var u = f.getAttribute("data-dw") + "?dark=" + d; if (f.getAttribute("src") !== u) f.setAttribute("src", u);
    });
  }
  new MutationObserver(aplicar).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  if (mq.addEventListener) mq.addEventListener("change", aplicar);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", aplicar); else aplicar();
})();

/* Cifras en anillos: cada tarjeta .kpi pasa a un anillo (si es un porcentaje, se llena según el valor) */
(function () {
  function armar() {
    document.querySelectorAll(".kpi").forEach(function (k) {
      var v = k.querySelector(".v");
      if (!v || k.classList.contains("anillo-kpi")) return;
      var t = v.textContent.trim(), m = t.match(/^(\d{1,3}(?:,\d+)?)\s?%$/);
      var a = document.createElement("div");
      a.className = "anillo" + (m ? "" : " linea");
      if (m) a.style.setProperty("--p", Math.min(100, parseFloat(m[1].replace(",", "."))));
      v.style.fontSize = t.length <= 6 ? "30px" : t.length <= 9 ? "23px" : "18px";
      k.insertBefore(a, v); a.appendChild(v);
      k.classList.add("anillo-kpi");
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", armar); else armar();
  window.armarAnillos = armar;   // para las cifras que se dibujan después (por ejemplo, en «Consultá un dato»)
})();
(function () {
  if (document.querySelector(".boton-inicio")) return;
  var a = document.createElement("a");
  a.href = "https://silvia-mov.github.io/"; a.className = "boton-inicio";
  a.innerHTML = '<span class="bi-largo">Volver al inicio</span><span class="bi-corto">Inicio</span>';
  a.title = "Ir a la página principal con todos los proyectos";
  var st = document.createElement("style");
  st.textContent = ".boton-inicio{position:fixed;top:10px;left:12px;z-index:50;font:600 13px/1 'Public Sans',system-ui,sans-serif;padding:8px 12px;border-radius:99px;border:1px solid var(--line,#ccc);background:var(--panel,#fff);color:var(--text,#222);text-decoration:none;box-shadow:0 1px 4px rgba(0,0,0,.12)}.boton-inicio:hover{text-decoration:underline}.boton-inicio .bi-corto{display:none}@media print{.boton-inicio{display:none}}@media (max-width:700px){.boton-inicio{top:6px;left:8px;font-size:12px;padding:6px 9px}.boton-inicio .bi-largo{display:none}.boton-inicio .bi-corto{display:inline}.aviso-top{padding-left:72px!important}}";
  document.head.appendChild(st);
  function poner() { document.body.appendChild(a); }
  if (document.body) poner(); else document.addEventListener("DOMContentLoaded", poner);
})();
(function(){var s=document.createElement("script");s.src="https://silvia-mov.github.io/buscador/buscador.js";s.defer=true;document.head.appendChild(s);})();
