# ACE 35 – MERCOSUR–Chile

Textos y tablas del Acuerdo de Complementación Económica N° 35, armados con `python/ace35_armar.py` y revisados con
`python/ace35_revision.py` a partir de los archivos publicados por la ALADI (los PDF no se publican aquí).

- `catalogo.csv/.xlsx`: 141 documentos (Acuerdo, notas, 4 actas de rectificación, Anexos 1 a 15, Protocolo sobre Integración
  Física, Protocolos Adicionales 1 a 69 y 64.1 con sus anexos y apéndices, la ley de Paraguay y guías de Brasil), con fechas de
  firma, depósito y encabezado, vigencia, enlace al original y a la ficha de la ALADI, cómo se comprobó el texto y avisos.
- `textos/`: texto de cada documento. Si hay una advertencia, va arriba, separada del texto por una línea que lo indica.
- `estructura.json`: los 26 títulos del Acuerdo (57 artículos).
- `origen.json`: los requisitos de origen que usa el buscador de productos.

## Cómo se comprobaron los textos

- PDF con texto: comparados con el PDF de la ALADI.
- Acuerdo, notas complementarias (artículos 5, 6 y 7), Anexos 9, 13 y 14, Integración Física, Protocolos 1 a 14, actas de rectificación 1 a 3 del Acuerdo, Anexo 15 en portugués, Decisión 02/2024 Brasil–Chile y páginas escaneadas de otras cinco actas (la 4 del Acuerdo y las de los Protocolos
  21, 31, 39 y 53): dos lecturas con OCR y control con la imagen de cada página.
- Protocolos 61 y 66 (Acuerdos Comerciales Chile–Argentina y Chile–Paraguay): escaneados en la ALADI; se usan las copias digitales del
  World Trade Institute, comparadas página por página con dos lecturas del original de la ALADI.
- Protocolo 64 (Acuerdo de Libre Comercio Chile–Brasil): tres lecturas con OCR y control con la imagen de las palabras, números y títulos dudosos.
- Listas de 1996, Anexos 2, 3, 5 a 8, 10 y 11: dos lecturas con OCR y una tercera de códigos y números por la forma de cada cifra; lo que no coincidía se miró en la imagen. Al final se comparó la descripción de cada producto entre un anexo y otro.
- 1 documento escaneado sigue leído con OCR sin comprobar (Anexo 1, listas de 1996): lleva un aviso.
- Del SICE (OEA): Anexo 4, Anexo 12 (cuatro países), notas complementarias de Paraguay, Anexo 15 en español y listas del Anexo 10
  entre Chile y Paraguay.
- Los Protocolos 21, 31, 39, 52 y 53 están en la versión rectificada, que es la que publica la ALADI.

## Tablas

- `requisitos_especificos_origen`: Apéndice 1 del Régimen de Origen vigente (Protocolo 69, 2025), 805 requisitos.
- `origen_diferenciado_paraguay_a_chile`: Apéndice 2 del mismo régimen, 194 productos, hasta el 31/12/2038, prorrogable de a 5 años.
- `vigencia_protocolos`: los 69 protocolos (y el 64.1), con firma, vigencia entre Paraguay y Chile, otros países y norma de
  Paraguay, según las fichas de la ALADI (24/12/2026). Los Protocolos 27, 28, 39, 46 y 64.1 no entraron en vigor; el 45 y el 47,
  no entre Paraguay y Chile.
- `normas_paraguay`: ley y decretos con los que Paraguay incorporó el Acuerdo y sus protocolos, con la fuente de cada uno.
  Para los Decretos 3.293/2020 y 1.869/2019 las fichas de la ALADI ponen otro mes; se siguió a la Gaceta Oficial.
- `chile_a_paraguay_margenes_iniciales_1996` (243 productos) y `paraguay_a_chile_margenes_iniciales_1996` (95): Anexo 10.
- `paraguay_lista_adecuacion_anexo12`: Lista de Adecuación de Paraguay (298 productos, arancel para Chile 1996–2006).
- `naladisa_2012_preferencias_chile`: planilla de Siscomex (Brasil) con 100% en sus 6.811 códigos. La columna OBSERVACION marca los
  dos de mercaderías usadas, que la ALADI registra con 0% (Acuerdo, artículo 2, literal l).
- `aranceles_chile_omc`: aranceles de Chile según la OMC.
- `acuerdos_bilaterales_paraguay_chile`: 11 acuerdos bilaterales ligados al comercio (consulta de tratados del MRE, solo títulos).
