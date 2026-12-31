# ACE 58 – MERCOSUR–Perú

Textos y tablas del Acuerdo de Complementación Económica N° 58. Los PDF originales no se publican aquí: el catálogo
lleva el enlace de cada uno.

## Fuentes y orden

1. ALADI (depositaria), con sus dos actas de rectificación y los seis protocolos.
2. Textos oficiales de los países (Perú, Brasil).
3. Archivos Word y Excel del SICE (OEA), como base de la transcripción de lo que en la ALADI está escaneado.

Donde el SICE y la ALADI no coinciden se conserva la ALADI (por ejemplo, Artículo 20 y Artículo 38, literal j).

## Qué hay

- `catalogo.csv/.xlsx`: 54 documentos, con fecha de firma, de protocolización y de vigencia, estado, enlace al original,
  fuente del texto, rectificaciones y qué se verificó en cada uno.
- `textos/`: un TXT por documento, en UTF-8. Las listas tienen las columnas separadas por tabulaciones. **Estos TXT son
  la fuente**: los programas los leen y no los reescriben.
- `tablas/listas/`: las listas de los otros países y las planillas de Brasil, en CSV y Excel. Las de zonas francas usan la
  NALADISA 1993, no la de 1996.
- `tablas/paraguay_a_peru` (Apéndice I-B) y `tablas/peru_a_paraguay` (Apéndice II-B): listas originales de 2005,
  6.524 códigos NALADISA 1996 cada una.
- `tablas/tratamientos_apendices_VII_VIII`: una fila por tratamiento. En el texto original son 217 tratamientos de 105
  códigos (59 de Paraguay a Perú y 46 de Perú a Paraguay). Se agregan las 2 filas del Protocolo 4; las columnas
  `EN_LISTA_ORIGINAL` y `EN_LISTA_ACTUALIZADA` separan una versión de la otra.
- `tablas/protocolo_4_paraguay_peru`: los 12 productos que cambia el Protocolo 4 (vigente desde el 16/10/2007).
- `tablas/preferencias_paraguay_peru`: las dos listas juntas, con el Protocolo 4 aplicado.
- `tablas/requisitos_origen_paraguay_peru`: Apéndice 2 del Anexo V (290 códigos).
- `tablas/correlacion_naladisa96_ncm` y `tablas/preferencias_por_ncm`: correspondencia con la NCM de noviembre de 2026.

## Cómo leer las tablas

- Cronogramas (Anexo II-B): A, inmediata; B3 (Paraguay) y B4 (Perú), 100 % en 2012; C3.a a C3.g, patrimonio histórico,
  100 % en 2012; C3.h, 100 % desde el inicio; D5 y D6, 100 % en 2017.
- `CATEGORIA` describe la celda de la lista: desgravación inmediata, cronograma general, patrimonio histórico, otros
  cronogramas, remisión a otro apéndice, producto excluido, bien usado o información pendiente de verificación (hoy, ninguna).
- `TRATAMIENTO` agrega las condiciones: cronograma terminado, varios tratamientos, programa suspendido, preferencia
  condicionada, producto excluido o bien usado.
- `ALADI_PREFERENCIA`, `ALADI_OBSERVACION` y `ALADI_COINCIDE`: lo que registra la ALADI en su consolidado de preferencias
  (planillas de marzo de 2023) y si coincide con el texto. Es
  informativo: no reemplaza el Acuerdo.
- `PERU_SUNAT_PREFERENCIA`, `PERU_SUNAT_ARANCEL_GENERAL` y `PERU_SUNAT_COINCIDE`: lo que registra la aduana de Perú para
  Paraguay (tablas ALADLIBE, convenio 358, y NANDTASA, al 22/12/2026). El detalle está en
  `tablas/sunat_preferencias_para_paraguay`. Faltan filas vigentes de 4.793 códigos: no quiere decir que no haya preferencia.
- `PERU_SUNAT_COBERTURA_ARANCEL`: dice si el arancel general está completo, si falta el de alguna subpartida nacional
  («cobertura parcial»: 29322910 y 29379992) o si no hay ningún dato («sin dato»: 09095000, 20032000, 26080000 y 29163500).
  El arancel general, la preferencia, las condiciones y los cupos son datos distintos.
- Una celda vacía es falta de dato, no 0 % ni 100 %. El margen inicial es histórico, no la preferencia de hoy.
- Textiles (capítulos 50 a 63): 915 códigos; 202 tienen requisito de origen en el Apéndice 2 del Anexo V, 712 no lo tienen y uno
  (63090000) figura como bien usado. Para los 712 el programa está en suspenso y solo se mantiene lo que tenían en el AAP.R N° 20. Según su lista consolidada
  (Protocolo de Adecuación, 6/3/1995, archivo histórico de la ALADI), Perú no dio textiles y Paraguay dio 44 % a tres
  (61103000, 61113000 y 61130000 del arancel nacional de entonces), solo para chompas, sacos o suéteres de fibras acrílicas, de punto no
  elástico y sin cauchutar. En 61113000 y 61130000 el consolidado de la ALADI tiene dos líneas: 100 % sin detalle y 44 % para esas prendas.
- NCM: `TIPO` se lee siempre de NALADISA a NCM. La correspondencia es por código de 8 dígitos y sale de
  `datos/naladisa/naladisa_a_ncm_2026.csv` de
  [nomenclaturas-y-correlaciones-del-mercosur](https://github.com/silvia-mov/nomenclaturas-y-correlaciones-del-mercosur).
  `COINCIDENCIA_PARCIAL` dice «sí» cuando un código va a varios o viene de varios: el trato puede cambiar según el producto.
  `NCM_A_CONFIRMAR` y `NALADISA_96_A_CONFIRMAR` tienen los pasos que salen de una sola ruta o que son solo posibles. Los seis
  códigos de la partida 85.24 de la NCM no tienen antecedente en esa tabla. Es una referencia: no es la nomenclatura de Perú
  ni tiene valor legal.

## Pendiente o sin conciliar

- Acta de Rectificación N° 1, páginas 3 a 347 (versión en portugués): revisadas. El texto sale de los archivos digitales de
  Siscomex (Brasil), con las correcciones de los sellos de cada hoja. Se comparó fila por fila con la lectura con OCR del
  facsímil de la ALADI y lo que no coincidía se miró en la imagen. El índice (páginas 3 a 5) se transcribió de la imagen.
  La página 143 no tiene sello: su pie quedó sin corregir en el original.
  Los códigos y cronogramas de los Apéndices I-B, II-B, IV y VIII son los de las listas en español, menos el 02062910 del IV (abajo)
  y el 01029000 del VIII, que la hoja en portugués imprime como 01029001 y 01029002 en sus dos tratamientos.
  En el 33011200 del VIII los cronogramas están corridos una fila en la hoja en portugués: C3.g en el encabezado y B4 en
  «petit grain», sin nada en «excepto». En español son C3.g para «petit grain» y B4 para «excepto». Cada texto queda como está impreso.
- Apéndices VII y VIII: el texto viene del facsímil de la ALADI y sus 217 tratamientos se cotejaron uno por uno con él. No se
  cotejaron con el Excel del SICE.
- El texto del Acuerdo y la base de la ALADI no coinciden en 180 textiles con requisito de origen en el Apéndice 2 del
  Anexo V (los dos sentidos: la ALADI los registra sin preferencia) ni, de Perú a Paraguay, en 10059020 (maíz amarillo
  duro, 95 % con cupo) y 15132110 (90 %). Se muestran los datos de cada fuente.
- La SUNAT registra 100 % en 10059020 y 15132110 (los dos desde 2017), en 30 de los 180 textiles y en 346 textiles con el programa
  suspendido (343 de ellos, sin preferencia para la ALADI). No encontré en esas fuentes la razón de la diferencia.
- Además, la ALADI registra 100 % en 14 textiles suspendidos de Perú a Paraguay y 15 de Paraguay a Perú. Con eso se explica
  que su ficha (13/02/2026) cuente 5.634 ítems con preferencia en cada sentido y estas tablas, 5.800 con cronograma y sin suspensión. En las
  planillas (marzo de 2023) son 5.634 con algún margen de Perú a Paraguay y 5.635 con 100 % de Paraguay a Perú.
- Entre la versión en español y la portuguesa hay diferencias que no tocan a Paraguay: Apéndice III 08062010, IV 02062910,
  V 35079016, VI 32061100 y 52114200. Se conserva el español.
- Decretos 7.110 y 7.111 de Paraguay (06/02/2006): copias escaneadas del portal de decretos de la Presidencia, transcriptas mirando la imagen y
  comparadas con una lectura con OCR. El MIC cita el primero como «7.110/05».
- Protocolo 1: la ALADI no informa la fecha de vigencia. Protocolo 6: sin vigencia informada.

## Cómo se arma

    python python/ace58_armar.py [carpeta con los PDF de la ALADI, para comprobar las páginas]
    python python/ace58_aladi.py <carpeta con las planillas del consolidado de la ALADI, en .xlsx>
    python python/ace58_sunat.py <carpeta con ALADLIBE.zip y NANDTASA.zip de la SUNAT> <fecha AAAAMMDD>
    python python/ace58_listas.py
    python python/ace58_ncm.py <copia de nomenclaturas-y-correlaciones-del-mercosur>
    python python/paginas.py
