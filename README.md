# Áurea TV 6.0 Élite

Repositorio de publicación de la PWA Áurea TV.

## Aplicación

- Web: https://nisansi.github.io/aurea-tv/
- Repositorio: https://github.com/nisansi/aurea-tv
- Paquete principal: \`Aurea-TV-6.0-Elite-AutoEPG-2h.zip\`

## Actualización automática

El workflow **Deploy Áurea TV to GitHub Pages** se ejecuta al actualizar el ZIP, el workflow, los scripts de automatización o este README; también está programado **cada hora, al minuto 17 UTC**, y admite ejecución manual.

La aplicación solicita una actualización de la guía cada hora mientras está visible. En segundo plano pausa las consultas de red, pero sigue comprobando recordatorios cuando el temporizador del navegador se ejecuta. Cada intento de despliegue usa un nombre de artefacto Pages distinto para permitir reintentos sin colisiones. Open-EPG España se descarga en la primera ejecución programada, manual o por `push` posterior a las 20:00 de Madrid si aún no existe caché para ese día; se guarda en caché por día local. El proveedor recomienda una descarga diaria y limita a 20 las descargas por archivo y día. La restauración de caché, la descarga, el guardado de caché y la importación son pasos no bloqueantes: una incidencia del proveedor o de la caché nunca debe impedir publicar la guía de las demás fuentes. El paso comprueba que el fichero descargado sea XMLTV válido y tenga un mínimo de canales y programas antes de guardarlo. Las ejecuciones por `push` anteriores a las 20:00 no activan esta descarga; una ejecución por `push` posterior a esa hora puede realizar la primera descarga del día, con la misma caché diaria que evita repetirla.

La ejecución manual (`workflow_dispatch`) también ejecuta el ciclo de Open-EPG y reutiliza la caché diaria. Antes de las 20:00 de Madrid, tanto las ejecuciones programadas como las manuales omiten la descarga sin registrar un fallo: es una espera prevista por la ventana diaria del proveedor. Desde las 20:00, se registra el fallo si la descarga no se completa, el XMLTV no supera la validación o la importación del feed (también cuando se restaura desde caché) falla. Así el panel no confunde una espera normal con una incidencia real. Las fuentes complementarias guardan `last_attempt_at`, `last_checked_at` y `last_success_at`; cuando una consulta falla se conserva la última fecha de éxito y se muestra el error reciente. El historial se conserva entre ejecuciones mediante la caché de GitHub Actions y se muestra en el panel «Última actualización de fuentes» de la aplicación. El CI comprueba además que los índices de Orange, Movistar XMLTV/HTML/API y Open-EPG siguen apuntando a los nombres exactos del catálogo de 56 canales.

En cada ejecución:
1. Extrae la aplicación, aplica las mejoras de PWA y comprueba el ciclo de actualización.
2. Comprueba la sintaxis de todos los archivos JavaScript y de los bloques JavaScript incrustados en \`index.html\`.
3. Compila los módulos Python y ejecuta las pruebas del motor XMLTV y de las integraciones.
4. Consulta las fuentes XMLTV configuradas.
5. Complementa la guía con Orange TV mediante sus segmentos EPG públicos, con el XMLTV diario de Movistar Plus publicado por [raulfdeztdo/epg](https://github.com/raulfdeztdo/epg) y con las fichas oficiales de programación de Movistar.
6. Consulta la API OTT pública de Movistar y contrasta datos adicionales con Teleonline, JoomBall España y FreeEPG España.
7. Fusiona solo emisiones válidas que no solapen con las existentes; la programación primaria conserva prioridad.
8. Descarta los bloques genéricos que repiten el nombre del canal, promociones, \`LOOP\` y marcadores como \`Próximo partido\`.
9. Descarga y cachea FreeEPG España una vez al día; asocia canales solo por nombre o alias exacto y no ambiguo, y descarta identidades dudosas, relleno y programas solapados.
10. En la primera ejecución programada, manual o por `push` posterior a las 20:00 de Madrid, descarga Open-EPG una vez al día si no existe caché, valida su estructura XMLTV y la integra solo con IDs y nombres coincidentes; filtra marcadores de no emisión y conserva los programas ya publicados ante solapes.
11. Valida la guía antes de publicar únicamente el directorio web \\`dist/\\`.

Open-EPG, Movistar Plus XMLTV y Orange TV filtran una ventana de siete días; las consultas HTML de Movistar se mantienen en tres días para limitar el volumen de peticiones. El diagnóstico de salud registra el horizonte de cada fuente. Las integraciones complementarias son tolerantes a fallos: si una fuente no responde o cambia su formato, se conserva la guía válida de las demás fuentes. No se crean programas ni horarios ficticios. Las consultas HTTP de Orange, Movistar, Teleonline y JoomBall reintentan hasta tres veces los fallos de red transitorios y las respuestas 429/5xx con espera progresiva; los errores 4xx permanentes no se reintentan.

## Emisión en directo y caché PWA

Las fichas oficiales de Movistar pueden incluir el marcador **«Ahora en emisión»**. Cuando aparece, Áurea guarda el título, la hora de detección y una caducidad limitada, y lo muestra como estado de emisión sin inventar una hora de inicio. El estado caduca como máximo a los 90 minutos y puede prolongarse hasta 30 minutos después del siguiente horario publicado, siempre dentro de ese límite.

Si el dispositivo no puede descargar \`guide.json\` y tiene que recurrir a la copia local, el Service Worker añade la marca \`X-Aurea-Stale: 1\`. La interfaz informa entonces de que está mostrando una copia potencialmente desactualizada, en vez de indicar que acaba de actualizarse.

La información «Ahora en emisión» depende de que Movistar publique ese marcador en la ficha del canal. No equivale a una señal de vídeo en tiempo real ni garantiza sincronización segundo a segundo con la emisión.

## Fuente adicional: FreeEPG España

Se integra como respaldo el feed XMLTV público de España de [FreeEPG](https://www.free-epg.de/playlists/es), documentado en su [referencia de API](https://www.free-epg.de/docs/api). La descarga diaria se guarda en caché por fecha local para no solicitar el mismo feed en cada ejecución horaria. La fuente declara 252 canales para España y advierte que no garantiza una cobertura completa.

La asociación con Áurea no se hace por coincidencias parciales ni por orden del catálogo: se exige coincidencia normalizada exacta con el nombre o un alias único de channels.json, tras retirar únicamente el prefijo regional `ES - `. Si un nombre es ambiguo, se omite. En el run 301 el feed validado permitió asociar 43 IDs a canales de Áurea (38 coincidencias exactas y cinco alias verificados), con 34 canales que aportaban programación válida. Se analizaron 1.907 programas y se incorporaron 43 horarios nuevos en esta ejecución. Los nombres deportivos sin correspondencia, sus IDs, el número de horarios vigentes y hasta diez títulos de ejemplo se conservan ahora en el diagnóstico de salud para inspección, sin mapearlos automáticamente. Los alias corresponden a M+ LaLigaTV para M+ LaLiga 1, LaLiga SmartbankTV 1/2 para HyperMotion 1/2 y M+ LaLigaTV 2/3 para M+ LaLiga 2/3. La correspondencia del canal principal se apoya en el ID oficial `mliga` y en el cambio de nombre de M+ LaLigaTV a M+ LALIGA. Los rótulos genéricos «LALIGA TV HYPERMOTION» se descartan. El ID `DAZNMotoGP.es` queda excluido temporalmente: en la prueba del 30-12-2026 entregó programación general ajena a MotoGP. Se descartan bloques de relleno, intervalos inválidos y programas solapados. La respuesta correcta se registra por separado de la cobertura obtenida, de modo que un feed válido sin programación coincidente no se muestra como un fallo de conexión.
## Fuente adicional: Open-EPG España

Se ha añadido un lector de respaldo para 31 identificadores explícitos de los canales de Áurea: señales DAZN, LaLiga, HyperMotion, M+ Liga de Campeones y Primera Federación. El índice público de Open-EPG España enumera 595 identificadores de canal (https://www.open-epg.com/merged/spain.xml.txt); la guía XMLTV descargable es otro fichero (https://www.open-epg.com/files/spain.xml.gz). El índice no garantiza que todos los canales tengan programas. El proveedor recomienda una descarga diaria alrededor de las 20:00 y limita a 20 las descargas por archivo y día (https://www.open-epg.com/app/guides.php).

La descarga real se verificó en el run 263 (30-12-2026, 20:30 hora de Madrid): se obtuvieron 595 canales y 33.872 registros de programa XMLTV, se validó el fichero y se guardó en la caché diaria. El lector compara cada ID con su `display-name`; además permite únicamente los 15 pares ID/`display-name` verificados explícitamente. En el run 301, usando la copia diaria, se reconocieron 31 IDs configurados sin discrepancias de identidad. De 118 emisiones candidatas tras el filtrado temporal, 9 canales aportaron emisiones válidas; se descartaron 230 títulos genéricos, 12 intervalos inválidos y 95 registros fuera de ventana. Solo se incorporó 1 horario que no se solapaba con la guía, en 0 canales nuevos. Los títulos que repiten el nombre del canal —incluso cuando el proveedor omite artículos como «de»— se descartan; también se filtran «Fuera de emisión» y «Sin señal». El ID `MotoGP.es` no se asigna a «DAZN MotoGP» porque esa identidad no está verificada.

## Auditoría de cobertura deportiva

La auditoría del catálogo base de 50 canales identificó 21 señales deportivas sin parrilla. En el run 293 se amplió el catálogo a 56 y las seis nuevas señales secundarias de baloncesto ya aparecen con programación válida. En la guía publicada del run 301 continúan sin programación válida 21 señales deportivas del catálogo original: las tres señales de LaLiga 4/5/6, HyperMotion 3/4/5, DAZN LaLiga 3/4/5, M+ Liga de Campeones 2–10, Primera Federación 2/3 y DAZN MotoGP. Se ha contrastado la cobertura individual de las nueve fuentes ya integradas, el índice público de Open-EPG España y páginas de programación por canal de TV Comunicazion:

- **9 de los 21** tienen un identificador específico de Open-EPG: M+ LaLiga 4, M+ LaLiga HyperMotion 3 y M+ Liga de Campeones 2, 3, 4, 5, 8, 9 y 10. La descarga real ya se ha probado: todos quedan como «mapeado sin emisiones válidas» en la ventana examinada. Los títulos genéricos que repetían el nombre de esos canales se excluyen y no rellenan la guía.
- **12 de los 21** no tienen un identificador específico compatible en Open-EPG: M+ LaLiga 5/6, HyperMotion 4/5, DAZN LaLiga 3/4/5, M+ Liga de Campeones 6/7, Primera Federación 2/3 y DAZN MotoGP. DAZN MotoGP sí está reconocido por nombre exacto en Teleonline y EPG dobleM, pero ambas fuentes carecen de emisiones válidas. La ruta HTML `dazmot` queda fuera del mapa de producción porque el endpoint consultado devolvió una página de otro canal en tres fechas consecutivas.
- El índice de Open-EPG incluye `MotoGP.es`, pero no acredita que sea la señal «DAZN MotoGP». El ID `DAZNMotoGP.es` de FreeEPG sigue excluido porque entregó programación general ajena a MotoGP. Aunque la web pública indexa páginas de DAZN MotoGP, la consulta automatizada `dazmot` no superó la validación de identidad del canal en las fechas 30/12/2026, 31/12/2026 y 01/01/2027; por eso no se incorpora al mapa de producción. Teleonline y EPG dobleM reconocen el nombre exacto «DAZN MotoGP», pero devuelven cero emisiones vigentes/futuras. No se importan los eventos de DAZN 1, que son otra señal del catálogo.
- El proyecto independiente [epg-dazn](https://github.com/exdelins/epg-dazn) confirma que no dispone de parrilla para DAZN F1, DAZN 1 de España ni LALIGA TV HYPERMOTION. No se incorpora como fuente porque no resuelve los huecos detectados.
- Se han añadido seis señales independientes al catálogo ampliado de 56 canales: **DAZN Baloncesto 2/3** y **M+ Baloncesto 2–5**. No son alias de «DAZN ACB» ni de «M+ Baloncesto»; cada una conserva su propia parrilla. El despliegue las añade al final mediante un parche idempotente y no mueve las 50 posiciones originales. FreeEPG, Movistar XMLTV y la API OTT de Movistar se consultan por sus nombres/IDs exactos. Open-EPG aporta IDs verificados para DAZN Baloncesto 2/3 y M+ Baloncesto 3/4/5; no se inventa una correspondencia Open-EPG para M+ Baloncesto 2, que no figura con ID exacto en su índice. En sus fichas de [M+ Liga de Campeones 6](https://tv.comunicazion.eu/es/canal/m-plus-liga-de-campeones-6/) y [M+ Liga de Campeones 7](https://tv.comunicazion.eu/es/canal/m-plus-liga-de-campeones-7/) solo aparecen rótulos «Programa por determinar», sin horarios de eventos reales.
- También se inspeccionaron fichas individuales de [M+ LaLiga 4](https://tv.comunicazion.eu/es/canal/m-plus-laliga-4/), [HyperMotion 3](https://tv.comunicazion.eu/es/canal/laliga-tv-hypermotion-3/), [M+ Liga de Campeones 2](https://tv.comunicazion.eu/es/canal/m-plus-liga-de-campeones-2/) y [DAZN LaLiga 6](https://tv.comunicazion.eu/es/canal/dazn-laliga-6/). Las fichas solo ofrecían bloques con el propio nombre del canal y «Programa por determinar», no emisiones reales. En cambio, la ficha de [DAZN 3](https://tv.comunicazion.eu/es/canal/dazn-3/) sí contenía una emisión de Premier League; ese canal del catálogo ya es distinto de DAZN LaLiga 3/4/5 y no sirve para rellenarlas.

El índice público de Open-EPG se puede revisar en https://www.open-epg.com/merged/spain.xml.txt; ofrece IDs para algunas señales secundarias, pero la presencia de un canal en el índice no garantiza que tenga programas en la guía diaria. Open-EPG recomienda descargar una vez al día alrededor de las 20:00 CET y limita cada fichero a 20 descargas diarias. Por eso la descarga de producción se mantiene después de esa hora. **La primera descarga e importación real quedó verificada en el run 263 (30-12-2026, 20:30 hora de Madrid)**: el XMLTV descargado contenía 595 canales y 33.872 programas y superó la validación antes de guardarse en caché diaria.

No se han creado horarios ficticios ni asignaciones por parecido de nombre. Las señales que aún carecen de horarios permanecen visibles en el diagnóstico individual para distinguir entre «sin correspondencia» y «mapeado sin emisiones válidas». La cifra de cobertura no aumenta por el mero hecho de encontrar un ID en un índice.


## Canales secundarios de baloncesto

Se amplía el catálogo de 50 a 56 señales manteniendo intactas las posiciones originales. Se incorporan como canales separados DAZN Baloncesto 2/3 y M+ Baloncesto 2–5. El paso scripts/patch_catalog.py añade estas entradas tanto a channels.json como al array de la interfaz dentro de dist/index.html; es idempotente y se ejecuta en cada despliegue, por lo que también se aplica al ZIP base de 50 canales sin editarlo manualmente. Las nuevas señales se consultan mediante coincidencias de nombre/ID exactas en las fuentes que las publican. Open-EPG se limita a los cinco IDs exactos que aparecen en su índice público; no se inventa un ID para M+ Baloncesto 2.

## Validación de interfaz móvil y PWA

Se ha ejecutado una comprobación de navegador Chromium sobre el artefacto del run 244, con la guía real del despliegue y servicios externos aislados. El run 247 añadió una prueba estática obligatoria en CI; el run 254 incorporó el listado de candidatos deportivos no asociados y el run 301 valida la extensión a 56 canales, el horizonte EPG de siete días y la caché PWA v24:

- Perfiles: móvil 390×844 y 360×740, móvil apaisado 844×390, tablet 768×1024 y escritorio 1440×900.
- Las cinco secciones principales se abren y cambian correctamente; no se observaron errores JavaScript ni desbordamiento horizontal del documento.
- La navegación táctil alcanza 54 px de alto en móvil vertical y tablet, y 50 px en el perfil apaisado.
- Los desplegables de cobertura y salud conservan desplazamiento interno; el panel de canales sin programación mantiene su límite de altura y puede recorrerse sin ensanchar la página.
- Se comprobó el Service Worker v24: instalación de recursos, migración desde la caché v23 y retirada de cachés anteriores, además de la respuesta de respaldo offline de `guide.json` marcada con `X-Aurea-Stale: 1`.
- La prueba del paquete validó 14 referencias locales, 19 recursos precargados por el Service Worker, 3 iconos del manifiesto, 5 reglas de accesibilidad/adaptación móvil y los 2 paneles EPG con scroll interno. El panel de salud muestra hasta ocho candidatos deportivos no asociados, con el ID, la cantidad de horarios y ejemplos de títulos; las señales secundarias no se mezclan automáticamente con canales distintos.

Esta comprobación emula tamaños de pantalla en Chromium; no sustituye pruebas físicas en un iPhone o Android real.

## Última comprobación

Snapshot de datos medido en la ejecución 301 (30-12-2026); las cifras de programación pueden variar en los refrescos horarios posteriores. El historial completo de validaciones y publicaciones está disponible en [GitHub Actions](https://github.com/nisansi/aurea-tv/actions/workflows/deploy.yml).

- Catálogo actual: 56 canales (las seis señales de baloncesto se añaden al final).
- Guía publicada en el run 301 (30-12-2026): 35 de los 56 canales tienen programación en curso o futura (62,5 %), con 2.473 registros y 2.161 emisiones vigentes/futuras. Las seis nuevas señales de baloncesto ya aportan horarios: DAZN Baloncesto 2 (5 programas), DAZN Baloncesto 3 (6), M+ Baloncesto 2 (5), M+ Baloncesto 3 (4), M+ Baloncesto 4 (3) y M+ Baloncesto 5 (3).
- Centro deportivo: 50 eventos publicados.
- Estado «Ahora en emisión»: 4 marcadores vigentes detectados en las fichas de Movistar durante esta ejecución.
- **EPG dobleM:** 56 diagnósticos individuales; 35 canales con emisiones válidas, 20 con correspondencia pero sin emisiones válidas en la ventana y 1 sin correspondencia.
- **EPGShare:** 56 diagnósticos individuales; 20 canales con emisiones válidas, 12 mapeados sin emisiones válidas y 24 sin correspondencia.
- **TDTChannels:** 56 diagnósticos individuales; 6 canales con emisiones válidas y 50 sin correspondencia.
- Orange TV: 34 IDs del bouquet contrastados, 15 canales con programación útil y 394 programas añadidos; **21 de 21 segmentos correctos y 0 fallidos** con horizonte de siete días. Los siete IDs adicionales `1059`, `11046`, `11114`, `11115`, `11033`, `11290` y `11291` corresponden a M+ LaLiga 5/6, HyperMotion 4/5 y DAZN LaLiga 3/4/5. Los siete quedan mapeados, pero sin emisiones válidas en esta ventana.
- Se han añadido al mapa otros cinco IDs exactos de Orange (`11229`, `11230`, `11231`, `11232` y `11270`) para DAZN MotoGP, Primera Federación 1 y las señales DAZN Baloncesto principal/2/3. Solo se consultarán cuando Orange los exponga en el bouquet; los IDs y nombres se contrastaron con el [catálogo público Orange de iptv-org/epg](https://github.com/iptv-org/epg/blob/master/sites/orangetv.orange.es/orangetv.orange.es.channels.xml). La consulta de siete días y el filtro de placeholders evitan convertir las etiquetas del canal o los mensajes de actualización pendiente en programas.
- Movistar Plus: 46 identificadores de catálogo, 30 canales con programación útil, 0 programas nuevos, 123 bloques de relleno eliminados y 4 marcadores de emisión detectados. XMLTV consulta siete días; las fichas HTML conservan tres días. La ruta HTML provisional `dazmot` se retiró tras respuestas con identidad de canal incorrecta.
- API OTT de Movistar: 33 canales asociados y 81 de 81 consultas correctas, 0 fallidas; 11 canales con datos válidos y 0 programas nuevos adicionales porque los datos válidos ya estaban cubiertos o se solapaban.
- Teleonline: 49 canales asociados y 33 con horarios vigentes/futuros; 16 canales mapeados sin horarios válidos y 7 sin correspondencia. JoomBall: 13 asociados y 12 con datos, sin horarios nuevos incorporados.
- FreeEPG España: 43 identificadores asociados, 34 canales con emisiones válidas, 1.907 programas analizados y 43 programas añadidos en el run 301; cinco alias deportivos verificados y 0 discrepancias de identidad. El alias M+ LaLigaTV alimenta el canal principal M+ LaLiga 1 sin cambiar la cobertura global, porque sus horarios ya estaban cubiertos. La lista de candidatos sin asociación se guarda en `unmatched_sports_channels` y no autoriza importaciones automáticas. Se eliminan los títulos genéricos de HyperMotion y se excluye el ID de DAZN MotoGP por ofrecer programación general en vez de contenido de MotoGP.
- Diagnóstico de cobertura: el desplegable cruza ahora los resultados individuales de **EPG dobleM, EPGShare, TDTChannels, Orange TV, Movistar Plus, API OTT de Movistar, Teleonline, JoomBall y FreeEPG España**. Ocho fuentes aportan 56 diagnósticos individuales; Movistar Plus aporta 43 diagnósticos de su catálogo deportivo. Se distinguen «sin correspondencia», «mapeado sin emisiones válidas», «datos válidos», «error al consultar», «error parcial con datos válidos» y «consulta omitida por cobertura existente». El estado de consulta de cada fuente se muestra por separado de su cobertura: una fuente puede responder correctamente sin aportar programas nuevos. La ficha individual de un canal vacío mantiene un estado neutral y no interpreta la falta de horarios como prueba de inactividad.
- PWA: Service Worker con caché de shell v24; las instalaciones existentes renuevan el shell y los desplegables de fuentes/canales usan desplazamiento interno en móvil. El panel muestra cobertura, actividad de fuentes, programas analizados y añadidos, alias verificados, IDs excluidos y candidatos deportivos no asociados con muestras de programación.
- Open-EPG: descarga real verificada después de las 20:00 y caché diaria guardada para `open-epg-spain-2026-12-30`; el XMLTV contenía 595 canales y 33.872 registros. En el run 301 se reconocieron 31 IDs explícitos, con 0 discrepancias de identidad gracias a las parejas M+ Baloncesto 3/4/5 verificadas contra el `display-name` real. Se analizaron 118 emisiones candidatas; 9 canales tenían programación válida, 230 títulos genéricos y 12 intervalos inválidos se descartaron, junto con 95 registros fuera de ventana. El importador añadió 1 horario neto, sin abrir canales nuevos. La descarga sigue limitada a una al día y la importación dispone de una ventana de siete días. El importador añadió **1 horario neto en 0 canales nuevos**. Los 9 canales con datos válidos fueron M+ LaLiga 1, DAZN LaLiga 1, Primera Federación 1, DAZN 1/2/3/4, DAZN F1 y DAZN ACB. Los IDs de M+ LaLiga 2/3/4, HyperMotion 1/2/3 y Liga de Campeones 1/2/3/4/5/8/9/10 quedaron mapeados pero sin emisiones válidas.
- Validación: 132 pruebas de integración/scripts y 9 pruebas del motor XMLTV (141 en total). Incluye pruebas para ampliar el catálogo de forma idempotente y mantener sincronizadas la guía y la interfaz, además de filtrar títulos genéricos que repiten el nombre del canal y para asegurar que los cambios en README activan la validación y el despliegue. También se comprobaron el mapa normalizado de IDs, los alias M+ autorizados, las señales dudosas, los solapes y la cobertura vigente. El paso PWA pasó con 14 referencias locales, 19 recursos de caché, 3 iconos, 5 comprobaciones móviles/accesibles y 2 paneles EPG; sintaxis JS correcta, guía validada y publicación completada.
- Última ejecución publicada: [run 306](https://github.com/nisansi/aurea-tv/actions/runs/52878571853); la validación y publicación terminaron correctamente. La ejecución 307 valida el test añadido para los candidatos deportivos no asociados. Historial completo: [GitHub Actions](https://github.com/nisansi/aurea-tv/actions/workflows/deploy.yml).

La guía mantiene el catálogo de 56 canales, pero no todos tienen programación válida en cada ventana consultada. Los canales sin datos verificables permanecen sin horarios inventados.


## Validación de publicación (run 314, 31-12-2026)

Las ejecuciones 313 y 314 finalizaron correctamente. La ejecución 313 volvió a pasar las 144 pruebas automatizadas (9 del motor XMLTV y 135 de scripts), las comprobaciones PWA y de sintaxis JavaScript, y publicó una guía válida con **35 canales, 2.478 programas y 2.371 emisiones vigentes o próximas**. La ejecución 314 volvió a validar y publicar el README actualizado; su snapshot quedó en **35 canales, 2.476 programas y 2.370 emisiones vigentes o próximas**. La diferencia de dos programas entre ejecuciones corresponde a la actualización temporal de la parrilla, no a una regresión de catálogo. Ambas publicaciones de GitHub Pages terminaron correctamente.

La validación PWA de ambas ejecuciones confirmó 14 referencias locales, 19 recursos del Service Worker, 3 iconos del manifiesto, 5 comprobaciones móviles/accesibles y 2 paneles EPG con scroll interno. La suite combinada de la ejecución 313 terminó con 144 pruebas superadas. Historial: [run 313](https://github.com/nisansi/aurea-tv/actions/runs/52880049460) y [run 314](https://github.com/nisansi/aurea-tv/actions/runs/52880173155).

## Diagnóstico actualizado de cobertura (run 311, 31-12-2026)

La ejecución 311 publicó una guía validada con **35 de 56 canales con programación y 2.478 programas**, de los cuales **2.371 estaban vigentes o próximos** en el momento de la generación. Los 21 canales restantes siguen sin programación útil verificable en esa ventana. La cifra de catálogo no se confunde con la cobertura real: un canal puede estar correctamente identificado por una fuente y, aun así, no tener emisiones publicadas.

La API OTT de Movistar respondió correctamente a **78 de 78 consultas**. Detectó nueve nombres deportivos adicionales no asociados al catálogo actual: M+ Liga de Campeones 11–19 (con los IDs CHAP10–CHAP16, CHAP18 y CHAP19). Se guardan en `unmatched_sports_channels` como candidatos de diagnóstico; no se importan ni se añaden al catálogo automáticamente, porque son señales adicionales y no corresponden a ninguno de los 56 canales actuales. Entre los canales ya asociados, la API aportó seis programas netos nuevos; HyperMotion 2 fue el único canal secundario de fútbol con eventos válidos añadidos en esa ejecución. Los resultados genéricos que repiten el nombre del canal se descartaron.

Movistar Plus XMLTV/HTML consultó 46 canales de catálogo y obtuvo programación útil en 30. FreeEPG España asoció 43 IDs y obtuvo programación válida en 34 canales, con cero discrepancias de identidad. Los feeds candidatos que entregan programación generalista, parrillas de clubes o títulos genéricos continúan excluidos. En particular, no se asigna `MotoGP.es` a DAZN MotoGP: sus muestras no demuestran una parrilla lineal inequívoca de esa señal. Tampoco se utiliza M+ LaLiga UHD para rellenar señales HD.

La ejecución 311 se realizó antes de la ventana diaria de Open-EPG (20:00, hora de Madrid), por lo que reutilizó la caché existente y no descargó un XMLTV nuevo. La próxima descarga real se debe evaluar en una ejecución posterior a las 20:00. El catálogo, los filtros de identidad y la guía permanecen sin horarios inventados.

La ejecución 312 añadió una prueba para validar el orden determinista de los candidatos OTT no asociados. La prueba detectó una expectativa ordenada incorrectamente, no un fallo de la importación: el orden real se basa en el nombre visible. La expectativa se corrigió en el commit `6bdde20`; la ejecución 313 terminó correctamente y validó 9 pruebas del motor XMLTV y 135 pruebas de scripts (144 en total). La ejecución 314 publicó después la misma revisión de README sin errores.

## Diagnóstico por canal de Movistar OTT

El diagnóstico de Movistar OTT distingue ahora cuatro resultados de consulta para cada canal asociado:

- `has_valid_events`: hay emisiones válidas vigentes o futuras.
- `mapped_no_programmes`: el identificador está asociado, pero las respuestas correctas no contienen emisiones utilizables.
- `partial_source_error`: algunas consultas diarias fallaron y otras respondieron, por lo que la cobertura es parcial.
- `source_error`: fallaron todas las consultas previstas para ese canal.
- `skipped_covered`: no se consulta porque la guía ya tiene al menos diez emisiones vigentes o futuras; sus contadores quedan en `0/0`, no en `0/3`. La lista `channels_skipped_as_already_covered` también queda guardada en el resumen de salud.

Cada diagnóstico incluye el número de consultas correctas y el total previsto. Los canales omitidos por cobertura suficiente se distinguen con `skipped_covered` y `0/0`. El resultado devuelto por el importador y el historial de salud utilizan los mismos estados. Así, una caída parcial de la API ya no se confunde con un canal vacío ni con un fallo completo. Los timestamps no finitos y las filas de eventos que no son objetos también se descartan de forma segura. Las respuestas JSON envueltas conservan correctamente las listas vacías, y el merge descarta filas previas con intervalos o títulos inválidos sin romper la importación. Las señales deportivas no asociadas siguen apareciendo solo como candidatos de diagnóstico y nunca se importan automáticamente. También se comprueban los límites de duración y los timestamps para descartar eventos malformados.


## Resiliencia del historial EPG (runs 357, 359–360, 31-12-2026)

La ejecución [357](https://github.com/nisansi/aurea-tv/actions/runs/52964571697) terminó correctamente con **9 pruebas XMLTV y 163 pruebas de scripts (172 en total)**. La guía validada contenía **35 canales, 2.447 programas y 2.290 emisiones vigentes o próximas**.

Se reforzó la restauración del historial de salud: un JSON corrupto o con una estructura superior inválida se considera caché opcional no utilizable y no debe bloquear una guía válida. Las ejecuciones [359](https://github.com/nisansi/aurea-tv/actions/runs/52964730021) y [360](https://github.com/nisansi/aurea-tv/actions/runs/52964763594) finalizaron correctamente. El run 360 superó **9 pruebas XMLTV y 165 pruebas de scripts (174 en total)** y publicó una guía válida con **35 canales, 2.447 programas y 2.286 emisiones vigentes o próximas**. Open-EPG se omitió deliberadamente por ejecutarse antes de las 20:00 de Madrid.

La caché opcional de historial tiene ahora un límite de lectura de **2 MiB** para evitar que un archivo anormalmente grande consuma recursos o interrumpa la publicación. Se están ampliando las pruebas para cubrir también registros malformados y entradas no válidas dentro del historial y de la guía; esos cambios posteriores se documentarán cuando sus ejecuciones de CI terminen correctamente.


## Resiliencia de registros de salud EPG (run 362, 31-12-2026)

La ejecución [362](https://github.com/nisansi/aurea-tv/actions/runs/52964935581) completó correctamente **9 pruebas del motor XMLTV y 166 pruebas de scripts (175 en total)**. La guía validada contenía **35 canales, 2.444 programas y 2.286 emisiones vigentes o próximas**. Open-EPG se omitió deliberadamente porque la ejecución tuvo lugar antes de las 20:00 de Madrid.

La restauración del historial de salud también se ha endurecido frente a entradas malformadas en la lista de fuentes y en los registros individuales. El guardado y la actualización de salud descartan elementos inválidos en vez de interrumpir la ejecución. Las mejoras posteriores añadieron validación de timestamps finitos, exclusión de booleanos, límites para mensajes de error y protección frente a enteros grandes. Quedaron verificadas en la ejecución 378, documentada a continuación.


## Publicación y endurecimiento adicional de salud EPG (run 366, 31-12-2026)

La ejecución [366](https://github.com/nisansi/aurea-tv/actions/runs/52965212156) completó correctamente **9 pruebas del motor XMLTV y 167 pruebas de scripts (176 en total)**. La guía publicada mantuvo **35 canales, 2.444 programas y 2.286 emisiones vigentes o próximas**. La descarga de Open-EPG se omitió deliberadamente antes de las 20:00 de Madrid.


## Validación final de resiliencia de salud EPG (run 378, 31-12-2026)

La ejecución [378](https://github.com/nisansi/aurea-tv/actions/runs/52965599949) finalizó correctamente y publicó GitHub Pages. Superó **9 pruebas XMLTV y 172 pruebas de scripts (181 en total)**. Entre las regresiones verificadas se incluyen la limpieza de listas de salud malformadas, el guardado seguro de entradas, el rechazo de timestamps booleanos/no finitos, el truncado de errores a 500 caracteres y el manejo de enteros grandes sin desbordamiento.

La guía publicada se validó con **35 canales, 2.444 programas y 2.286 emisiones vigentes o próximas**. Open-EPG se omitió deliberadamente porque la ejecución fue anterior a las 20:00 de Madrid; esa omisión no se registra como fallo de fuente.

Los runs 375 y 376 detectaron una expectativa incorrecta en una prueba de limpieza de registros; el comportamiento y la prueba se corrigieron y el run 378 confirmó el resultado correcto.

## Actualizar la aplicación

1. Sustituir en la raíz el archivo \`Aurea-TV-6.0-Elite-AutoEPG-2h.zip\` por una versión nueva con el mismo nombre.
2. Confirmar el cambio en \`main\`.
3. Comprobar que el workflow termina correctamente.
4. Revisar la guía y los recursos de la web publicada.

## Privacidad y seguridad

No publicar claves, credenciales, tokens ni configuraciones privadas. Revisar cualquier archivo añadido al paquete antes de subir una nueva versión. El despliegue publica únicamente \`dist/\`, no las carpetas privadas o de desarrollo del ZIP.


## Endurecimiento del diagnóstico OTT (31-12-2026)

Las respuestas de programación de la API OTT de Movistar se validan como listas antes de contabilizar una consulta como correcta o recorrer sus elementos. Si un endpoint devuelve `null`, un objeto, texto u otro tipo inesperado, esa petición se registra como error de origen y no como respuesta satisfactoria. El diagnóstico por canal mantiene así coherencia entre `requests_ok`, `requests_total`, el estado `source_error`/`partial_source_error` y el resumen global de salud. Las listas vacías siguen siendo respuestas válidas: significan que el endpoint respondió, aunque no haya programación disponible.


## Validación de respuestas OTT malformadas (run 325, 31-12-2026)

La ejecución 325 validó la corrección que impide contabilizar como satisfactoria una consulta de programación OTT cuando el resultado del proveedor no es una lista. Las respuestas inesperadas (`null`, objeto, texto o número) se registran como errores de petición; una lista vacía continúa siendo una respuesta correcta sin programas. Se añadieron pruebas que comprueban los cuatro tipos de respuesta malformada y verifican los contadores globales y por canal: 0/3 consultas correctas, 3/3 errores y estado `source_error`.

La suite del motor XMLTV superó 9 pruebas y la suite de scripts superó 146 pruebas (155 en total). También pasaron la comprobación PWA, la sintaxis JavaScript, la validación de la guía y la publicación de GitHub Pages. La guía publicada en esta ejecución quedó en **35 canales, 2.471 programas y 2.369 emisiones vigentes o próximas**. La API OTT de Movistar completó 78/78 peticiones, aportó seis programas netos y detectó nueve señales adicionales de Liga de Campeones como candidatas no asociadas, sin importarlas ni alterar el catálogo. Orange TV no entregó su catálogo remoto en esta ejecución; el proceso utilizó los identificadores verificados que ya tenía disponibles.

Historial: [run 325](https://github.com/nisansi/aurea-tv/actions/runs/52882992214).

## Validación de publicación (run 328, 31-12-2026)

La ejecución [328](https://github.com/nisansi/aurea-tv/actions/runs/52883530186), correspondiente al commit `0471426023372e7f47c96c766916e2b5d9615f56`, terminó correctamente y publicó GitHub Pages. La ejecución 327 quedó fallida por la prueba anterior que pasaba `None` como catálogo OTT malformado: ese valor activaba el parámetro predeterminado del descargador y no representaba una respuesta malformada aislada. La prueba se corrigió en el run 328 con objetos, texto y números explícitamente inválidos; no se revirtió la validación del catálogo ni se habilitó ninguna importación permisiva.

La ejecución 328 superó **9 pruebas del motor XMLTV y 148 pruebas de scripts (157 en total)**, además de las comprobaciones PWA, sintaxis JavaScript, restauración/guardado del historial de salud y validación de la guía previa a la publicación. La guía desplegada contenía **35 canales con programación, 2.468 programas y 2.369 emisiones vigentes o próximas**.

Resultados de las fuentes en esta ejecución:

- **Orange TV:** el catálogo remoto devolvió una respuesta no JSON, por lo que se recurrió a los 39 identificadores previamente verificados. Los 21 de 21 segmentos EPG consultados respondieron correctamente; 19 canales aportaron programación y se incorporaron 695 programas. La caída del catálogo se conserva como incidencia de disponibilidad y no se confunde con el éxito de los segmentos ni se usa para descubrir IDs nuevos.
- **Movistar Plus XMLTV/HTML:** 46 canales asociados, 30 con programación útil, 57 programas netos añadidos y 197 bloques de relleno eliminados. No hubo errores HTML registrados en esta ejecución.
- **API OTT de Movistar:** 78 de 78 consultas correctas, 33 canales asociados, 9 con eventos válidos y 6 programas netos añadidos. Los diagnósticos por canal separan los canales ya cubiertos, las respuestas con solo marcadores genéricos y los canales sin asociación.
- **FreeEPG España:** 43 IDs asociados, 34 canales con programación, 1.839 registros analizados, 43 programas añadidos y cero discrepancias de identidad. Se mantuvo excluido `DAZNMotoGP.es` porque su contenido no acredita una parrilla de DAZN MotoGP.
- **Open-EPG España:** esta ejecución se realizó antes de la ventana diaria de descarga (20:00, hora de Madrid); no se inició una descarga ni se importó un feed nuevo. Esto es una omisión programada, no un fallo de la fuente.

La auditoría de las señales deportivas continúa mostrando huecos reales: M+ LaLiga 4/5/6, HyperMotion 3/4/5, DAZN LaLiga 3/4/5, M+ Liga de Campeones 2–10, Primera Federación 2/3 y DAZN MotoGP no obtuvieron emisiones válidas en esta ventana. Los diagnósticos identifican para cada canal qué fuentes lo reconocen y si devuelven únicamente títulos genéricos, no programación útil o ninguna asociación. Los IDs OTT no asociados (incluidos los candidatos CHAP adicionales) siguen siendo datos de diagnóstico y no se importan automáticamente.

La guía se validó y el paso **Publish** terminó correctamente. La ejecución 327 se conserva como fallo de regresión de la prueba antigua; la ejecución 328 confirma la corrección sin relajar las validaciones de datos.

## Estado de salud de fuentes y validación (run 331, 31-12-2026)

La ejecución [331](https://github.com/nisansi/aurea-tv/actions/runs/52883902373), basada en el commit `37fcc51301536c5c1625dcf0d02ac74d246b1e3e`, completó **9 pruebas del motor XMLTV y 149 pruebas de scripts (158 en total)**. Las comprobaciones PWA, sintaxis JavaScript, restauración/guardado del historial de salud, validación de la guía y publicación de GitHub Pages terminaron correctamente.

La guía publicada contiene **35 canales, 2.468 programas y 2.369 emisiones vigentes o próximas**.

La corrección del estado de Orange TV quedó confirmada con datos reales: el catálogo remoto devolvió una respuesta no JSON, pero los 21/21 segmentos EPG funcionaron usando los 39 IDs previamente verificados. Se incorporaron 695 programas en 19 canales. El estado global se conserva como degradado (`ok: false`, `catalog_ok: false`, `request_ok: true`) y el error queda persistido en el historial; la disponibilidad de los segmentos no oculta la caída del catálogo.

Movistar Plus XMLTV/HTML aportó 57 programas netos y eliminó 197 bloques de relleno; 30 canales tuvieron programación útil. Movistar OTT completó 78/78 peticiones, identificó 33 canales y aportó seis programas netos en nueve canales con eventos válidos. FreeEPG asoció 43 IDs y detectó cero discrepancias de identidad; aportó 43 programas netos. El ID `DAZNMotoGP.es` siguió excluido por entregar programación general no relacionada con MotoGP. La descarga de Open-EPG no se ejecutó por estar fuera de su ventana diaria.

La auditoría por canal confirma que algunos canales deportivos tienen asociaciones de fuente pero solo devuelven títulos genéricos (por ejemplo, M+ LaLiga 4 y varias señales de Liga de Campeones); otros no tienen ninguna asociación en determinadas fuentes. Se mantienen separados los estados `mapped_but_empty` y `no_source_mapping`: no se convierten en emisiones ficticias ni se completan mediante asociaciones inferidas.

La ejecución 331 es la última publicación completa verificada de esta serie. Los cambios posteriores para separar disponibilidad de fuente y cobertura útil en los proveedores XMLTV secundarios están en validación y no deben considerarse publicados hasta que su ejecución de Actions termine correctamente.

## Límites de descarga y validación de fuentes (run 343, 31-12-2026)

La ejecución [343](https://github.com/nisansi/aurea-tv/actions/runs/52884570443), con el lector HTTP acotado y sus pruebas de regresión, terminó correctamente y publicó GitHub Pages. Superó **9 pruebas del motor XMLTV y 156 pruebas de scripts (165 en total)**. También finalizaron correctamente las verificaciones PWA, JavaScript, guía y publicación.

La guía publicada contiene **35 canales, 2.465 programas y 2.369 emisiones vigentes o próximas**. La variación de tres programas frente a la ejecución anterior procede de la actualización de los feeds y no de una reducción de canales.

Se incorporó `read_response_limited` para rechazar cuerpos HTTP que excedan un límite antes de procesarlos, tanto cuando el servidor declara un `Content-Length` excesivo como cuando el cuerpo llega por transferencia fragmentada. Los límites aplicados son:

- Orange TV y Movistar OTT JSON: 10 MiB por respuesta.
- Páginas HTML de Movistar Plus: 8 MiB por respuesta.
- XMLTV de Movistar Plus: 30 MiB.
- Feeds XMLTV secundarios: 30 MiB comprimidos y 100 MiB una vez descomprimidos.

Los feeds secundarios se descomprimen mediante lectura limitada, evitando una expansión gzip ilimitada en memoria. Se añadieron pruebas para respuestas justo en el límite, cuerpos sobredimensionados, cabeceras `Content-Length` excesivas y XMLTV gzip con expansión por encima del máximo.

En esta ejecución Orange TV volvió a presentar una incidencia de catálogo: respuesta no JSON. Sus 21/21 segmentos siguieron funcionando con IDs verificados, pero el estado global se mantuvo degradado y el error quedó registrado. Teleonline y JoomBall respondieron y aportaron cobertura útil (49 y 13 canales asociados, respectivamente); no añadieron programas netos porque sus emisiones ya estaban cubiertas por fuentes prioritarias. La disponibilidad del feed y su aportación neta se mantienen como métricas separadas.

## Validación de catálogos Orange incompletos (run 346, 31-12-2026)

La ejecución [346](https://github.com/nisansi/aurea-tv/actions/runs/52885097198), con las nuevas pruebas para catálogos remotos vacíos o inutilizables, terminó correctamente y publicó GitHub Pages. Superó **9 pruebas del motor XMLTV y 159 pruebas de scripts (168 en total)**.

El catálogo de Orange ahora se rechaza como no utilizable cuando la respuesta es una lista vacía, no contiene entradas válidas o no incluye ningún identificador previamente verificado. En esos casos se activa el respaldo con IDs conocidos y se registra el catálogo como degradado. Esto evita interpretar una respuesta JSON sintácticamente correcta pero vacía o ajena al catálogo esperado como una fuente plenamente sana. Los identificadores nuevos siguen sin importarse automáticamente.

La guía publicada contiene **35 canales, 2.465 programas y 2.367 emisiones vigentes o próximas**. Orange volvió a responder con un catálogo no JSON; los 21/21 segmentos EPG funcionaron con los 39 IDs verificados, 19 canales aportaron programación y se incorporaron 695 programas. La guía se validó y Pages se publicó correctamente.

## Publicación tras validar el respaldo de Orange (run 347, 31-12-2026)

La ejecución [347](https://github.com/nisansi/aurea-tv/actions/runs/52885511411) terminó correctamente y publicó GitHub Pages después de incorporar las pruebas de catálogo vacío, entradas inválidas y catálogos sin IDs verificados. Superó **9 pruebas del motor XMLTV y 159 pruebas de scripts (168 en total)**.

La guía publicada contiene **35 canales, 2.464 programas y 2.365 emisiones vigentes o próximas**. Orange sigue devolviendo una respuesta de catálogo no JSON en esta ejecución; el sistema activa el respaldo de 39 IDs verificados, procesa correctamente 21/21 segmentos y añade 695 programas en 19 canales. La incidencia queda reflejada como degradación del catálogo, sin marcar la fuente como plenamente sana.

## Restauración de caché y ventana Open-EPG (runs 349–352, 31-12-2026)

La ejecución [349](https://github.com/nisansi/aurea-tv/actions/runs/52915155511) terminó correctamente antes de las 20:00 de Madrid. Restauró la caché diaria de FreeEPG (free-epg-spain-2026-12-31) y el historial de salud guardado en la ejecución anterior. No encontró todavía una caché diaria de Open-EPG para el 31 de diciembre y, por la ventana horaria configurada, no intentó descargar el feed. La guía validada contenía **35 canales, 2.425 programas y 2.317 emisiones vigentes o próximas**.

Se ha hecho explícito el registro de esa omisión deliberada en el workflow: cuando la hora local de Madrid es anterior a las 20:00, Actions deja un mensaje de diagnóstico y no modifica el estado de salud de Open-EPG. La rama que registra un fallo queda reservada a los casos en que la descarga sí era elegible, pero falló o el XMLTV no superó la validación. Así se evita confundir «todavía no toca descargar» con una incidencia del proveedor.

La ejecución [350](https://github.com/nisansi/aurea-tv/actions/runs/52958735551) verificó el cambio y publicó la guía con **35 canales, 2.474 programas y 2.297 emisiones vigentes o próximas**. La ejecución [352](https://github.com/nisansi/aurea-tv/actions/runs/52958759484) añadió dos pruebas de regresión para la omisión antes de las 20:00 y el mensaje de error de descarga. Terminó correctamente con **9 pruebas del motor XMLTV y 161 pruebas de scripts (170 en total)**, comprobaciones PWA y JavaScript, guía válida y publicación de GitHub Pages.

Open-EPG se omitió de forma deliberada en estas ejecuciones diurnas; por tanto, todavía queda pendiente verificar en una ejecución posterior a las 20:00 que se descargue el XMLTV del día, se valide y se guarde en caché, y que una ejecución posterior restaure esa misma caché.

## Estado de salud de importaciones desde caché (runs 355–356, 31-12-2026)

La ejecución [355](https://github.com/nisansi/aurea-tv/actions/runs/52959996098) corrigió las pruebas que todavía esperaban el nombre anterior del paso de Open-EPG y confirmó que los fallos al importar un feed restaurado desde caché se registran como errores de fuente. Superó **9 pruebas del motor XMLTV y 162 pruebas de scripts (171 en total)**. La guía publicada quedó en **35 canales, 2.447 programas y 2.296 emisiones vigentes o próximas**.

La ejecución [356](https://github.com/nisansi/aurea-tv/actions/runs/52960160359) validó la documentación y volvió a publicar correctamente la misma guía. En ambas ejecuciones diurnas, Open-EPG se omitió deliberadamente por estar antes de las 20:00 de Madrid; todavía no se ha verificado la descarga diaria nocturna.


## Validación de fusión, diagnósticos deportivos y feeds (run 404, 31-12-2026)

La ejecución [404](https://github.com/nisansi/aurea-tv/actions/runs/52972764927) terminó correctamente y publicó GitHub Pages. Superó **9 pruebas del motor XMLTV y 188 pruebas de scripts (197 en total)**. La guía publicada quedó validada con **35 canales, 2.444 programas y 2.277 emisiones vigentes o próximas**.

Se reforzó la fusión de Movistar Plus: ahora descarta filas con títulos no textuales o vacíos, timestamps booleanos, no finitos o demasiado grandes; conserva la programación existente cuando hay solapamientos y elimina duplicados aunque cambien mayúsculas o acentos. Los feeds secundarios comparten la misma política de deduplicación normalizada. Se añadieron pruebas de regresión para intervalos inválidos, eventos adyacentes, solapamientos y títulos equivalentes entre proveedores.

Los diagnósticos de Movistar Plus ahora contabilizan explícitamente los registros XMLTV que son solo el nombre del canal. Esto distingue una fuente mapeada con programación real de otra que responde con bloques de relleno. En esta ejecución se detectaron 184 rellenos retirados; el proveedor tenía 46 canales en el catálogo, 24 con programación útil y añadió 3 emisiones. El endpoint de páginas oficiales no registró errores.

Movistar OTT respondió correctamente a **78/78 peticiones**, reconoció 33 canales y encontró programación útil en 8; incorporó 4 emisiones. Los identificadores CHAP10–CHAP19 que anuncian canales por encima del número 10 de la guía se mantienen como no asignados: no se desplazan a otros canales ni se importan por similitud de nombre.

FreeEPG España restauró su caché diaria, mapeó 43 canales, encontró programación actual o futura en 34, analizó 1.653 emisiones y registró cero discrepancias de identidad. El identificador DAZNMotoGP.es sigue excluido porque su programación observada no corresponde al canal. Los candidatos deportivos no verificados permanecen en diagnósticos y no se convierten en mappings.

Orange TV volvió a entregar un catálogo remoto no JSON. El respaldo siguió funcionando con **21/21 segmentos**, 39 IDs verificados, 19 canales con programación y 601 emisiones añadidas. La fuente queda correctamente marcada como degradada, sin impedir la publicación.

Open-EPG Spain se omitió deliberadamente porque esta ejecución ocurrió antes de las 20:00, hora local de Madrid. Por tanto, este run no demuestra una descarga nocturna ni una restauración de caché de Open-EPG; ambas comprobaciones temporales siguen pendientes.
