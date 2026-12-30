# ACE 59 – MERCOSUR–Colombia, Ecuador y Venezuela

Textos del Acuerdo de Complementación Económica N° 59, armados con `python/ace59_armar.py` (parte común en
`python/armar_comun.py`, revisión en `python/ace59_revision.py`) a partir de los archivos publicados por la ALADI (los
PDF no se publican aquí) y de las planillas y páginas del SICE (OEA).

- `catalogo.csv/.xlsx`: 67 documentos (66 de la ALADI y una guía de Brasil). La columna LECTURA dice de dónde sale el
  texto y la columna REVISION, qué se comprobó. AVISO trae las advertencias de esta página
  (también salen en la búsqueda y arriba del .txt, separadas del texto del documento). ENLACE_ORIGINAL lleva al PDF de
  la ALADI. Firma, depósito, encabezado y vigencia van en columnas distintas; VIGENCIA está por pares de países, según
  las fichas de la ALADI consultadas el 23/12/2026. Se pasaron a texto el Acuerdo, sus Anexos I a IX, los 10 protocolos y
  todas las listas en las que participa Paraguay:
  - Apéndice 1: preferencias de Colombia, Ecuador y Venezuela al MERCOSUR;
  - Apéndice 2: preferencias de Paraguay a los tres países andinos;
  - Apéndices 3.3, 3.7 y 3.11: Colombia, Ecuador y Venezuela a Paraguay con dos o más cronogramas;
  - Apéndices 4.7, 4.8 y 4.9: Paraguay a Colombia, Ecuador y Venezuela con dos o más cronogramas;
  - Anexo IV, Apéndices 3.7, 3.8 y 3.9: requisitos específicos de origen de Paraguay con cada país.
- `listas.json`: en qué listas está cada código; lo usa el buscador de textos.
- Las 30 listas entre otros países (por ejemplo, Colombia–Argentina) figuran en el catálogo como «no transcripta».

## Tablas de Ecuador a Paraguay (Apéndice 3.7)

Las arma `python/ace59_preferencias.py`. La preferencia es la rebaja sobre el arancel, no el arancel que se paga.

- `tablas/ecuador_a_paraguay_preferencias_congeladas`: 728 filas y 719 códigos con alguna preferencia fija según su nota (7 códigos
  siguen el Programa dentro del cupo). Un
  código se repite cuando la nota distingue productos. `PREFERENCIA_FIJA_PCT` es la preferencia sin cupo o fuera del
  cupo. La de adentro va en `PREFERENCIA_FIJA_DENTRO_CUPO_PCT` si no cambia, o en `PREFERENCIA_INICIAL_DENTRO_CUPO_PCT`
  si es la del comienzo y después sigue el Programa. `CUPO_TONELADAS` es la cantidad anual que comparten todos los
  códigos de un mismo `CUPO_GRUPO`: no se suma. En 02102000, la nota no aclara si las dos variantes comparten el cupo;
  figuran como dos grupos. `ALADI_2023_PCT` es el valor del consolidado de preferencias de la ALADI
  (planillas de 2023) para el producto de esa fila, dentro del cupo si lo hay; `ALADI_2023_FUERA_DEL_CUPO_PCT`, el de
  afuera. Vacío no significa 0%. Cuando el consolidado trae varias líneas para un código, se leyeron todas
  (`python/datos/ace59/aladi_ecuador_varias_lineas.csv`). `COMPROBACION` dice en qué coinciden y `ACLARACION` avisa de
  las diferencias con la aduana de Ecuador (cinco códigos, consultados el 30/12/2026), del cupo de 02102000 y de los
  productos usados.
- `tablas/ecuador_a_paraguay_preferencias_historicas`: 543 filas y 541 códigos que tuvieron una preferencia fija hasta
  una fecha y después siguieron el Programa de Liberación Comercial. En el consolidado de la ALADI figuran con 100%.
- `tablas/ecuador_a_paraguay_condiciones_especiales`: 17 códigos del Apéndice 1. 15 llevan la nota (1): el Programa no
  se aplica hasta que las Partes lo acuerden (10 del capítulo 17, sin porcentaje en el consolidado de la ALADI, y 5 con
  40% fijo según el Apéndice 3.7). Los otros 2, 05030000 y 05100049, remiten al Apéndice 3.7 pero no aparecen en él.
  La ALADI y la [consulta de arancel de la aduana de Ecuador](https://mesadeservicios.aduana.gob.ec/arancel/) muestran
  100% para Paraguay (consultado el 25/12/2026).
- Quedan fuera de las tablas de preferencias los productos sin nota y los que tienen un cronograma propio escrito en la nota (por
  ejemplo, 15071000, 15179010, 15179020 y 15179090, que llegaron al 100% el 01/01/2018).

## Franja de precios

Las arma `python/franja_precios.py` con dos fuentes oficiales, consultadas el 26/12/2026.

- `tablas/ecuador_franja_precios`: 296 filas y 207 subpartidas del arancel de Ecuador con franja de precios, como producto
  marcador o vinculado. Fuente: [consulta de arancel de la aduana de Ecuador](https://mesadeservicios.aduana.gob.ec/arancel/).
- `tablas/can_franja_precios_quincenal`: precio de referencia, derecho variable (negativo si es rebaja) y arancel total de
  los 13 productos marcadores en 346 circulares (4.498 filas), de agosto de 2012 a la primera quincena de enero de 2027.
  Fuente: [Comunidad Andina](https://www.comunidadandina.org/franja-de-precios/); `ENLACE_CIRCULAR` lleva al PDF de cada
  una. El arancel total es el general: no descuenta las preferencias del Acuerdo. Falta la circular 608 (segunda quincena
  de julio de 2020), que no se encontró en el sitio.
  En 182 circulares (417 a 442, 444, 446, 448, 450 a 600, 692 y 749) la tabla es una imagen escaneada; `LECTURA` lo indica.
  Las 180 primeras se leyeron dos veces y se miró la imagen en las 170 filas donde las lecturas no coincidían o faltaba un
  control. Los valores están en `python/datos/ace59/franja_circulares_escaneadas.csv`. Controles: arancel total igual a
  derecho más arancel del marcador, y precio igual al de la resolución del mismo PDF.
  Precios distintos entre el comunicado y la resolución del mismo PDF (la tabla usa el comunicado): los 13 productos de la
  circular 579 (carne de cerdo 2.021 y 1.861; trigo 243 y 222, y así los demás), el trigo de la 581 (225 y 255) y los
  aceites crudos de soya y de palma de la 667 (1.217 y 1.101 en el comunicado; 1.262 y 1.075 en la resolución).
  Los derechos del azúcar crudo y blanco en las circulares 457 y 458 (abril de 2014) se apartan de las quincenas vecinas:
  así están en el original. El PDF de la circular 635
  trae el comunicado de la primera quincena de septiembre de 2021 y la resolución de la segunda; la tabla usa el comunicado.

## Vigencia

Para Paraguay, la relación con Colombia se rige hoy por el ACE 72 (vigente para Paraguay desde 2019). El Decreto
N° 3959/2020 mantiene también el ACE 59 con Colombia hasta que se cumplan los artículos 39 y 43 del ACE 72. El Protocolo 4
(textiles entre Ecuador y Paraguay) no entró en vigor, según la ALADI (consultado el 23/12/2026).
