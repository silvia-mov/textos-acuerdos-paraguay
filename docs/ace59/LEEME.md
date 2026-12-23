# ACE 59 – MERCOSUR–Colombia, Ecuador y Venezuela

Textos del Acuerdo de Complementación Económica N° 59, armados con `python/ace59_armar.py` (parte común en
`python/armar_comun.py`, revisión en `python/ace59_revision.py`) a partir de los archivos publicados por la ALADI (los
PDF no se publican aquí) y de las planillas y páginas del SICE (OEA).

- `catalogo.csv/.xlsx`: 67 documentos (66 de la ALADI y una guía de Brasil). La columna LECTURA dice de dónde sale el
  texto y la columna REVISION, qué se comprobó. Se pasaron a texto el Acuerdo, sus Anexos I a IX, los 10 protocolos y
  todas las listas en las que participa Paraguay:
  - Apéndice 1: preferencias de Colombia, Ecuador y Venezuela al MERCOSUR;
  - Apéndice 2: preferencias de Paraguay a los tres países andinos;
  - Apéndices 3.3, 3.7 y 3.11: Colombia, Ecuador y Venezuela a Paraguay con dos o más cronogramas;
  - Apéndices 4.7, 4.8 y 4.9: Paraguay a Colombia, Ecuador y Venezuela con dos o más cronogramas;
  - Anexo IV, Apéndices 3.7, 3.8 y 3.9: requisitos específicos de origen de Paraguay con cada país.
- Las 30 listas entre otros países (por ejemplo, Colombia–Argentina) figuran en el catálogo como «no transcripta».

## Tablas de Ecuador a Paraguay (Apéndice 3.7)

Las arma `python/ace59_preferencias.py`. La preferencia es la rebaja sobre el arancel, no el arancel que se paga.

- `tablas/ecuador_a_paraguay_preferencias_congeladas`: 728 filas y 719 códigos con preferencia fija según su nota. Un
  código se repite cuando la nota distingue productos. `PREFERENCIA_FIJA_PCT` es la preferencia sin cupo o fuera del
  cupo; `PREFERENCIA_DENTRO_CUPO_PCT`, la de adentro. `CUPO_TONELADAS` es la cantidad anual que comparten todos los
  códigos nombrados en la nota: no se suma. `ALADI_2023_PCT` es el valor del consolidado de preferencias de la ALADI
  (planillas de 2023); vacío no significa 0%.
- `tablas/ecuador_a_paraguay_preferencias_historicas`: 543 filas y 541 códigos que tuvieron una preferencia fija hasta
  una fecha y después siguieron el Programa de Liberación Comercial. En el consolidado de la ALADI figuran con 100%.
- Quedan fuera de las dos tablas los productos sin nota y los que tienen un cronograma propio escrito en la nota (por
  ejemplo, 15071000, 15179010, 15179020 y 15179090, que llegaron al 100% el 01/01/2018).

## Pendiente

- Lista de Ecuador para el MERCOSUR (Apéndice 1, 270 páginas): lectura con OCR sin revisar.
- Protocolo 10 (Argentina y Ecuador, sector automotor): falta cotejar el texto y los cuadros con las páginas escaneadas.
- Acta de Rectificación N° 1 en portugués: faltan las páginas 4 a 30, que están escaneadas.
- Notas de los Apéndices 3.3, 3.11, 4.7, 4.8 y 4.9: no se cotejaron una por una.
- Anexos III a VIII: lectura con OCR.

Para Paraguay, la relación con Colombia se rige hoy por el ACE 72 (vigente para Paraguay desde 2019). El Protocolo 4
(textiles entre Ecuador y Paraguay) no entró en vigor, según la ALADI (consultado el 23/12/2026).
