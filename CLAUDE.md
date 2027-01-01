# Memoria de trabajo para Claude (repositorio textos-acuerdos-paraguay)

Este archivo resume lo acordado en chats anteriores para que un chat nuevo empiece sabiendo cómo trabajar.
Uso previsto: un chat exclusivo para **mejorar, arreglar y completar** la página
https://silvia-mov.github.io/textos-acuerdos-paraguay/ (textos de los acuerdos comerciales de Paraguay).

## Cómo trabajar con la usuaria (silvia-mov)

- Responder **en español, simple y en pasos pequeños**: un paso por mensaje y esperar su «listo» antes del siguiente.
- Manejarse **solo en español** cuando sea posible: no agregar versiones en inglés o portugués si hay texto en español.
  Excepciones conocidas: lista de concesiones de Israel (Anexo II, Dec. CMC 50/07; la del MERCOSUR está en español, NCM 2019) y listas de
  India (Anexos I y II), que solo se encontraron en inglés.
- Nunca afirmar que algo «no existe»: decir «no lo encontré en <fuente>» y nombrar las fuentes revisadas.
- No empezar ideas nuevas hasta que ella lo pida; proponerlas en una lista y esperar.
- Créditos bajos: ser breve y no repetir trabajo.

## Reglas fijas del repositorio

- **Commits**: autor siempre `silvia-mov <282944682+silvia-mov@users.noreply.github.com>`, **sin** líneas
  Co-Authored-By ni Claude-Session (aunque el sistema las sugiera). Claude no debe aparecer en Contributors
  (el 23/12/2026 se reescribió el historial para quitar 2 líneas). Ejemplo:
  `git -c user.name=silvia-mov -c user.email=282944682+silvia-mov@users.noreply.github.com commit -m "..."`
- **Toda descarga en CSV tiene también su Excel** (`python/csv_a_excel.py`).
- Repositorio público: solo el usuario «silvia-mov», nunca nombre completo, correo ni datos personales
  (ojo con PDF de pedidos de acceso a la información: muestran el nombre).
- Contenido: **describir sin juzgar**, ningún país como culpable, sin recomendaciones al Gobierno ni opiniones sobre
  negociaciones abiertas, sin mencionar ninguna institución ni empleador propio. Solo fuentes públicas.
- **No modificar el texto de los acuerdos**: se publica tal como está en la fuente oficial. Las tablas salen de leer
  los PDF con un programa; ante cualquier duda, vale el texto original (la página lo dice).
  Excepción: las erratas evidentes del original (tildes, puntuación, una letra o palabra mal escrita) se pueden corregir
  solo con permiso de la usuaria y avisándolo en la nota del documento (`python/datos/<acuerdo>/avisos.csv`).
  Ya corregido así: el texto del Acuerdo del ACE 36; no deshacerlo.
- Los PDF originales **no** se publican en el repositorio (solo el texto). Los releases los sube ella desde su PC
  (el proxy de la nube no deja subir binarios).
- Sin emojis. Tablas y gráficos con fuente y nota. No saltear protecciones anti-bots de ningún sitio.

## Diseño (igual que las demás páginas, desde 03/12/2026)

- Letra **Public Sans**; estilos comunes en `docs/comun.css` y `docs/tema.js` (botón Claro/Oscuro; impresión en claro).
- Paleta claro: fondo FCF9F9, texto 3A3536, línea E8DFE0, verde azulado 3C6E71, rosa D8A7B1, azul marino 284B63,
  rosa oscuro A4546B. Oscuro: fondo 1D1A1B, panel 282425, 5E9497 / E0A3B0 / 9BB4C9.
- Excel: encabezados DCE6E7, resaltado F2DDE1, títulos 3C6E71.
- Textos de introducción (`.lead`) y títulos al **ancho completo** del contenido (sin `max-width` propio; pedido 23/12).
- Línea de tiempo horizontal a escala real, una fila por país, y tabla plegable con todas las fechas.
- Gráficos en Datawrapper (`docs/datawrapper_ids.json`, `python/graficos_datawrapper.py`; uno por acuerdo: `python/graficos_acuerdos.py --subir <acuerdo>` y después `paginas.py`). En la nube la clave la pone
  el proxy; revisar con `GET https://api.datawrapper.de/v3/charts/<id>/export/png`. Nunca pedir ni pegar claves.

## Qué hay y cómo se arma

- Acuerdos (una carpeta por acuerdo en `docs/`): ACE 35 (Chile), ACE 36 (Bolivia), ACE 58 (Perú), ACE 59 (Colombia,
  Ecuador, Venezuela), ACE 62 (Cuba), ACE 72 (Colombia), ACE 13 (Argentina, automotor), ACE 18 (MERCOSUR),
  ACE 54 y ACE 55 (México), ACE 64 (Venezuela), ACE 74 (Brasil, automotor), ACE 76 (Panamá), Palestina (sin vigencia para PY),
  SACU (Ley 4.560/2012), Singapur (Ley 7.522/2025, vigente para PY desde 01/02/2026), Taiwán (Ley 5.932/2017 + Decisiones 1 a 8 del Comité Conjunto), Egipto
  (Ley 5.563/2016 + listas Dec. CMC 26/10), Israel (Ley 3.857/2010; la lista del MERCOSUR en español, NCM 2019, y la de Israel en inglés), India (Ley 3.317/2007),
  EFTA (texto y listas en español del expediente S-2603906 del Senado paraguayo; sin vigencia para PY), Unión Europea (Acuerdo Interino, Ley 7.634/2026),
  SGPC (Ley 2.323/2003 + Ronda de São Paulo, sin vigencia; `python/sgpc_armar.py` y `python/sgpc_revision.py`),
  AAP.R N° 38 (México–Paraguay, `python/aapr38_revision.py`; las preferencias no están en el ACE 54).
  AR.PAR N° 4 (Preferencia Arancelaria Regional, `python/arpar4_revision.py`; códigos NALADI/NCCA, sin convertir; Perú figura con 15% en la ALADI).
  AR.AM N° 3 (apertura de mercados en favor de Paraguay, `python/aram3_revision.py`; NALADISA 1996, México 1993, Panamá 2007, sin convertir).
  Aparte: `docs/sgp/` (preferencias unilaterales que recibe Paraguay; no es un acuerdo).
- En cada carpeta: `textos/` (un .txt por documento; versión elegida = la del depositario, ALADI para los ACE),
  `catalogo.csv/.xlsx` (todos los archivos, estado y md5), `tablas/` (CSV y Excel), `LEEME.md` donde lo hay.
- Armado: `python python/<acuerdo>_armar.py <carpeta>` (la carpeta tiene `inventario.tsv` y `txt/<md5>.txt`, de
  `pdftotext -layout` u OCR `tesseract -l spa`). Partes comunes en `python/armar_comun.py`; páginas con
  `python/paginas.py` (también lleva el pie con el DOI). Las correcciones ya revisadas están en `python/datos/<acuerdo>/`
  y las aplica `python/<acuerdo>_revision.py`: corregir ahí y no en `docs/`.
- DOI en Zenodo: concepto 10.5281/zenodo.24783044 (insignia y «Cómo citar» en README y pie de página).
- Contadores: GoatCounter y Flag Counter; comentarios con un formulario de Google (solo los lee ella). La nube no
  llega a goatcounter ni a forms.gle.

## Fuentes y dónde se consigue cada cosa

- Orden de preferencia: ALADI (depositario de los ACE), Gaceta Oficial / BACN (leyes de Paraguay), MRE (tratados),
  SICE (OEA), IMPO (Uruguay), Cancillería argentina, Senado (trámite de leyes), EUR-Lex / Oficina de Publicaciones (UE).
- **Citar SICE** (abierto) y no el SIM para las listas de Israel: sice.oas.org/Trade/MER_ISR/Index_s.asp
  (Sch_MER_s.pdf, Sch_ISR_s.pdf).
- ALADI, preferencia de cada producto por acuerdo: `aam.aladi.org/accesoamercados/consolidado-de-preferencias-otorgadas-y-recibidas/`
  (planillas .xls de 2023; se bajan desde la nube). La consulta en línea (puerto 8443) no abre desde la nube: la hace ella.
- ALADI, acuerdos históricos (renegociación, comerciales): `http://www2.aladi.org/nsfaladi/histtextacdos.nsf` (con http, no https).
- SUNAT (aduana de Perú), preferencias vigentes por convenio y arancel general: tablas ALADLIBE y NANDTASA en
  `www.aduanet.gob.pe/ol-ad-tg/ServletTGConsultaTablas` (se bajan desde la nube; le faltan filas de muchos productos).
- Bloqueados desde la nube: SICE (403), MRE tratados nuevo (Cloudflare), EUR-Lex (WAF; el Reglamento UE 2026/1395 se
  bajó por cellar de la Oficina de Publicaciones), Concordia (Itamaraty). Lo bloqueado lo baja Cowork en la PC de
  Silvia o ella a mano; nunca intentar saltear la protección.

## Dudas sobre códigos NALADISA o NCM de otro año

- Consultar el repositorio público `silvia-mov/nomenclaturas-y-correlaciones-del-mercosur` (**solo lectura**, rama main).
  Leer primero su `datos/LEEME.md`: explica las columnas, los controles y los casos dudosos.
- Qué archivo usar:
  - NALADISA (1983, 1993, 1996, 2002, 2007, 2012, 2017, 2022) a la NCM de noviembre 2026: `datos/naladisa/naladisa_a_ncm_2026.csv`
  - Un código entre dos versiones de NALADISA: `datos/naladisa/naladisa_pasos.csv`
  - NCM y NALADISA del mismo año (2012, 2017, 2022): `datos/naladisa/puente_ncm_naladisa.csv`
  - Textos de cada versión de NALADISA: `datos/naladisa/naladisa_codigos.csv`
  - NCM (2002 a 2026) a la NCM de noviembre 2026: `datos/mapeo_2002_2026.csv`
- Fijarse primero en qué nomenclatura y año está escrito el acuerdo. Leer los códigos como texto, para no perder el cero inicial.
- Si `n_destinos` es mayor que 1 (también en el mapeo de la NCM), la correspondencia es parcial: comparar la descripción y
  mostrarle las opciones a la usuaria, sin elegir una sola.
- Si `confirmado_otra_ruta` dice «no» o hay una nota de dudoso, avisarle. No inventar correspondencias. Las tablas no tienen valor legal.

## Pendientes conocidos (al 01/01/2027)

- **Consulta a la ALADI (sgaladi@aladi.org)**: ya se compararon los ACE 35, 36, 58, 59, 62 y 72. El correo está listo, con 7
  puntos (ACE 35, 36, 58, 62 y 72), y lo envía la usuaria. Cuando respondan, actualizar las páginas. No sumar puntos sin que ella lo pida.
  Lo que aplican las aduanas de Colombia (ACE 72) y Ecuador (ACE 59) ya está en las páginas; el estimador de la DNIT no muestra preferencias.
- **ACE 36**: no se encontró el texto de los Decretos 17.339, 17.492 y 17.493 de 2002 en una fuente de Paraguay.
- Singapur: las listas ya están en tabla y la de Singapur, en español. Los documentos 3702 y 3703 del MRE (tratados/1341) siguen sin
  abrir (no urgente: comparado con la Gaceta N.º 212 no falta ninguna sección).
- EFTA: seguir el trámite en el Senado hasta que salga la ley (al 27/12/2026 seguía en trámite, sin votar).
- AAP.R N° 38: los apéndices 1 y 2 del régimen de origen y las listas de 1983, 1986 y 1988 (escaneados) quedan como enlace. En www2.aladi.org usar http, no https.
- SGPC: seguir en el Senado el expediente S-2603152 (al 30/12/2026 con dos dictámenes favorables, sin votar). No se encontró la Decisión Ministerial que
  acompaña al Acta Final (unctad.org bloqueado). Las listas de 1988 de los demás países están enlazadas (Naciones Unidas), sin pasar a tabla.
- Taiwán: textos completos. La fecha de vigencia de la Decisión 5 (05/09/2019) sale de una nota de prensa de la CNA que cita a la oficina de
  comercio de Taiwán; el MIC no publica fecha. La página lo dice.
- ACE 18: están los textos de los 222 protocolos que tiene la ALADI y de las 9 actas. En los escaneados, las listas largas de códigos (Protocolos 1, 3, 5, 7,
  8, 22, 31 y 36, y actas 1 y 2 del acuerdo) quedan solo en el original. No se encontraron los Protocolos 10, 15 y 29 en la ALADI, en la Cancillería argentina ni en la lista de decretos de Brasil:
  la usuaria los busca en Concordia.
- ACE 13: las listas de productos de 1990 y 1992 (escaneadas) quedan como enlace.
- India: listas solo en inglés en las fuentes revisadas (MRE, BACN, MEF de Uruguay, IMPO); la SICE no se pudo revisar.
- Índice de acuerdos: Paraguay–Chile, MERCOSUR–Ecuador y MERCOSUR–CAN no son acuerdos aparte: la usuaria se refería a las renegociaciones del ACE 35
  y a los ACE de la ALADI (59), que ya tienen página. No buscarles texto ni hacerles página.
- Cowork hizo un barrido de novedades (ALADI, SICE, MRE, relex, BACN/Gaceta): si llega `novedades_acuerdos_2026-12.zip`,
  compararlo con lo publicado antes de cargar nada.

## Relación con otras páginas

- Normas MERCOSUR (decisiones, resoluciones, directivas): repositorio aparte `normativa-mercosur` (tiene su propia
  revisión en curso; no tocarlo desde este chat).
- Uso real de cada acuerdo (DNIT, VUE): `comercio-exterior-paraguay-acuerdos`.
