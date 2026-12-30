# Áurea TV 6.0 Élite

Repositorio de publicación de la PWA Áurea TV.

## Aplicación

- Web: https://nisansi.github.io/aurea-tv/
- Repositorio: https://github.com/nisansi/aurea-tv
- Paquete principal: \`Aurea-TV-6.0-Elite-AutoEPG-2h.zip\`

## Actualización automática

El workflow **Deploy Áurea TV to GitHub Pages** se ejecuta al actualizar el ZIP, el workflow o los scripts de automatización; también está programado **cada hora, al minuto 17 UTC**, y admite ejecución manual.

La aplicación solicita una actualización de la guía cada hora mientras está visible. En segundo plano pausa las consultas de red, pero sigue comprobando recordatorios cuando el temporizador del navegador se ejecuta. Cada intento de despliegue usa un nombre de artefacto Pages distinto para permitir reintentos sin colisiones. La ejecución automática por cron está confirmada por el run 103. Open-EPG España se descarga solo en ejecuciones programadas posteriores a las 20:00 de Madrid y se guarda en caché por día local; el proveedor recomienda una descarga diaria y limita a 20 las descargas por archivo y día. La restauración de caché, la descarga, el guardado de caché y la importación son pasos no bloqueantes: una incidencia del proveedor o de la caché nunca debe impedir publicar la guía de las demás fuentes. El paso comprueba que el fichero descargado sea XMLTV válido y tenga un mínimo de canales y programas antes de guardarlo. En el run 126, anterior a la ventana diaria, la descarga se omitió correctamente: Open-EPG aún no ha aportado programas a la guía.

En cada ejecución:
1. Extrae la aplicación, aplica las mejoras de PWA y comprueba el ciclo de actualización.
2. Comprueba la sintaxis de todos los archivos JavaScript y de los bloques JavaScript incrustados en \`index.html\`.
3. Compila los módulos Python y ejecuta las pruebas del motor XMLTV y de las integraciones.
4. Consulta las fuentes XMLTV configuradas.
5. Complementa la guía con Orange TV mediante sus segmentos EPG públicos, con el XMLTV diario de Movistar Plus publicado por [raulfdeztdo/epg](https://github.com/raulfdeztdo/epg) y con las fichas oficiales de programación de Movistar.
6. Consulta la API OTT pública de Movistar y contrasta datos adicionales con Teleonline y JoomBall España.
7. Fusiona solo emisiones válidas que no solapen con las existentes; la programación primaria conserva prioridad.
8. Descarta los bloques genéricos que repiten el nombre del canal, promociones, \`LOOP\` y marcadores como \`Próximo partido\`.
9. En la primera ejecución programada posterior a las 20:00 de Madrid, descarga Open-EPG una vez al día, valida su estructura XMLTV y la integra solo con IDs y nombres coincidentes; filtra marcadores de no emisión y conserva los programas ya publicados ante solapes.
10. Valida la guía antes de publicar únicamente el directorio web \\`dist/\\`.

Las integraciones complementarias son tolerantes a fallos: si una fuente no responde o cambia su formato, se conserva la guía válida de las demás fuentes. No se crean programas ni horarios ficticios.

## Emisión en directo y caché PWA

Las fichas oficiales de Movistar pueden incluir el marcador **«Ahora en emisión»**. Cuando aparece, Áurea guarda el título, la hora de detección y una caducidad limitada, y lo muestra como estado de emisión sin inventar una hora de inicio. El estado caduca como máximo a los 90 minutos y puede prolongarse hasta 30 minutos después del siguiente horario publicado, siempre dentro de ese límite.

Si el dispositivo no puede descargar \`guide.json\` y tiene que recurrir a la copia local, el Service Worker añade la marca \`X-Aurea-Stale: 1\`. La interfaz informa entonces de que está mostrando una copia potencialmente desactualizada, en vez de indicar que acaba de actualizarse.

La información «Ahora en emisión» depende de que Movistar publique ese marcador en la ficha del canal. No equivale a una señal de vídeo en tiempo real ni garantiza sincronización segundo a segundo con la emisión.

## Fuente adicional: Open-EPG España

Se ha añadido un lector de respaldo para 26 identificadores explícitos de los canales de Áurea: señales DAZN, LaLiga, Hypermotion, M+ Liga de Campeones y Primera Federación. El índice público de Open-EPG España enumera 595 identificadores de canal (https://www.open-epg.com/merged/spain.xml.txt); la guía XMLTV que se descarga es otro fichero (https://www.open-epg.com/files/spain.xml.gz). El índice no garantiza que todos los canales tengan programas en la guía. El proveedor recomienda descargar una vez al día alrededor de las 20:00 y publica un límite de 20 descargas por archivo y día (https://www.open-epg.com/app/guides.php).

La integración descarga el XML comprimido solo en la ejecución programada posterior a las 20:00 de Madrid y reutiliza la copia mediante una caché diaria. Solo acepta IDs concretos cuando el `display-name` normalizado coincide con el propio ID; rechaza las asociaciones que cambien o sean ambiguas. Descarta los títulos que repiten el nombre del canal, bloques como «Fuera de emisión» o «Sin señal», intervalos inválidos y programas que solapan con la guía existente. No asigna el ID `MotoGP.es` a «DAZN MotoGP» porque esa identidad no está verificada. La descarga real todavía está pendiente de la primera ejecución programada en esa franja; la fuente no se cuenta como aportación hasta que importe programas válidos.

## Última comprobación

Ejecución correcta del 30-12-2026: [run 145](https://github.com/nisansi/aurea-tv/actions/runs/52755136310). Publicación completada en GitHub Pages.

- Catálogo: 50 canales.
- Guía publicada: 29 canales con programación válida, 2.132 programas y 1.980 programas futuros en el momento de validar.
- Centro deportivo: 50 eventos publicados.
- Estado «Ahora en emisión»: 4 marcadores vigentes detectados en las fichas de Movistar durante esta ejecución.
- Orange TV: 27 identificadores contrastados, 15 canales con programación útil y 80 programas añadidos.
- Movistar Plus: 40 identificadores de catálogo, 24 canales con programación útil, 1 programa nuevo, 79 bloques de relleno eliminados, 0 errores en las fichas HTML y 4 marcadores de emisión detectados.
- API OTT de Movistar: 27 canales asociados y 63 de 63 consultas correctas; sin programas nuevos adicionales porque los datos válidos ya estaban cubiertos o se solapaban.
- Teleonline y JoomBall: ambas fuentes respondieron; no añadieron programas nuevos en esta ejecución porque los eventos válidos ya estaban cubiertos o no había huecos sin solape.
- Pie de aplicación: enlaces visibles a las siete fuentes ya utilizadas (EPG dobleM, EPGShare, TDTChannels, Orange TV, Movistar Plus, Teleonline y JoomBall), más Open-EPG España con acceso directo a su XMLTV diario. El resumen dinámico muestra canales con datos sobre el catálogo total, porcentaje de cobertura y número de programas («Guía disponible · X/Y canales · Z programas»). Un desplegable enumera los canales sin programación y añade el diagnóstico de Movistar: «sin correspondencia de canal», «sin emisiones válidas en esta ventana» o «hay datos; revisar la fusión con la guía». Las fichas de canales vacíos ya no muestran los textos ambiguos «Sin emisiones anunciadas» o «Sin fuente verificada»: usan mensajes neutrales basados en la evidencia disponible, distinguiendo entre falta de correspondencia en Movistar, ausencia de emisiones válidas publicadas en esa ventana o falta de programación en la guía. No se interpreta la ausencia de horarios como prueba de que el canal esté inactivo.
- PWA: Service Worker con caché de shell v17 para que las instalaciones existentes actualicen el nuevo HTML y el diagnóstico desplegable de cobertura.
- Open-EPG: lector y caché diaria integrados, con comprobación de identidad ID/nombre y filtro de títulos genéricos. La restauración de caché, descarga, guardado e importación no bloquean la publicación si la fuente falla. En el run 126 la descarga se omitió por estar fuera de la franja diaria; todavía no cuenta como fuente importada en la guía.
- Validación: 70 pruebas de integración correctas y 9 pruebas del motor XMLTV (79 en total); sintaxis de todos los archivos JavaScript y de los bloques inline correcta; guía validada y publicación completada.
- La comprobación de escritorio y móvil en Chromium de navegación, búsqueda, filtros, fichas, centro deportivo y cine se realizó en el run 102.

La guía mantiene el catálogo de 50 canales, pero no todos tienen programación válida en cada ventana consultada. Los canales sin datos verificables permanecen sin horarios inventados.

## Actualizar la aplicación

1. Sustituir en la raíz el archivo \`Aurea-TV-6.0-Elite-AutoEPG-2h.zip\` por una versión nueva con el mismo nombre.
2. Confirmar el cambio en \`main\`.
3. Comprobar que el workflow termina correctamente.
4. Revisar la guía y los recursos de la web publicada.

## Privacidad y seguridad

No publicar claves, credenciales, tokens ni configuraciones privadas. Revisar cualquier archivo añadido al paquete antes de subir una nueva versión. El despliegue publica únicamente \`dist/\`, no las carpetas privadas o de desarrollo del ZIP.
