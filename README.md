# Áurea TV 6.0 Élite

Repositorio de publicación de la PWA Áurea TV.

## Aplicación

- Web: https://nisansi.github.io/aurea-tv/
- Repositorio: https://github.com/nisansi/aurea-tv
- Paquete principal: \`Aurea-TV-6.0-Elite-AutoEPG-2h.zip\`

## Actualización automática

El workflow **Deploy Áurea TV to GitHub Pages** se ejecuta al actualizar el ZIP, el workflow o los scripts de automatización; también está programado **cada hora, al minuto 17 UTC**, y admite ejecución manual.

La aplicación solicita una actualización de la guía cada hora mientras está visible. En segundo plano pausa las consultas de red, pero sigue comprobando recordatorios cuando el temporizador del navegador se ejecuta. Cada intento de despliegue usa un nombre de artefacto Pages distinto para permitir reintentos sin colisiones. El cron está configurado cada hora al minuto 17 UTC; todavía no aparece una ejecución con evento `schedule` en el historial consultado, así que la ejecución horaria automática sigue pendiente de confirmación.

En cada ejecución:
1. Extrae la aplicación, aplica las mejoras de PWA y comprueba el ciclo de actualización.
2. Comprueba la sintaxis de todos los archivos JavaScript y de los bloques JavaScript incrustados en \`index.html\`.
3. Compila los módulos Python y ejecuta las pruebas del motor XMLTV y de las integraciones.
4. Consulta las fuentes XMLTV configuradas.
5. Complementa la guía con Orange TV mediante sus segmentos EPG públicos, con el XMLTV diario de Movistar Plus publicado por [raulfdeztdo/epg](https://github.com/raulfdeztdo/epg) y con las fichas oficiales de programación de Movistar.
6. Consulta la API OTT pública de Movistar y contrasta datos adicionales con Teleonline y JoomBall España.
7. Fusiona solo emisiones válidas que no solapen con las existentes; la programación primaria conserva prioridad.
8. Descarta los bloques genéricos que repiten el nombre del canal, promociones, \`LOOP\` y marcadores como \`Próximo partido\`.
9. Valida la guía antes de publicar únicamente el directorio web \`dist/\`.

Las integraciones complementarias son tolerantes a fallos: si una fuente no responde o cambia su formato, se conserva la guía válida de las demás fuentes. No se crean programas ni horarios ficticios.

## Emisión en directo y caché PWA

Las fichas oficiales de Movistar pueden incluir el marcador **«Ahora en emisión»**. Cuando aparece, Áurea guarda el título, la hora de detección y una caducidad limitada, y lo muestra como estado de emisión sin inventar una hora de inicio. El estado caduca como máximo a los 90 minutos y puede prolongarse hasta 30 minutos después del siguiente horario publicado, siempre dentro de ese límite.

Si el dispositivo no puede descargar \`guide.json\` y tiene que recurrir a la copia local, el Service Worker añade la marca \`X-Aurea-Stale: 1\`. La interfaz informa entonces de que está mostrando una copia potencialmente desactualizada, en vez de indicar que acaba de actualizarse.

La información «Ahora en emisión» depende de que Movistar publique ese marcador en la ficha del canal. No equivale a una señal de vídeo en tiempo real ni garantiza sincronización segundo a segundo con la emisión.

## Última comprobación

Ejecución correcta del 30-12-2026: [run 102](https://github.com/nisansi/aurea-tv/actions/runs/52662630736).

- Catálogo: 50 canales.
- Guía publicada: 29 canales con programación válida, 2.071 programas y 1.977 programas futuros.
- Movistar Plus XMLTV y fichas oficiales: 40 identificadores reconocidos, 25 canales con programación útil, 48 programas nuevos y 88 bloques de relleno retirados.
- Fichas oficiales: los marcadores «Ahora en emisión» encontrados en esta ejecución solo llevaban al nombre del canal y a bloques de horarios genéricos; se descartaron y no se presentó ningún falso programa en directo.
- Orange TV: 27 identificadores contrastados, 15 canales con programación útil y 88 programas nuevos. El catálogo remoto de Orange no respondió en esta ejecución; se usaron los identificadores previamente verificados y los nueve segmentos EPG sí se descargaron correctamente.
- API OTT de Movistar: 27 canales asociados, 60 de 60 consultas correctas y 0 programas nuevos en esa ejecución; los eventos válidos ya estaban cubiertos o se solapaban con la guía existente.
- Teleonline: 43 canales asociados, 27 con datos y 0 programas nuevos.
- JoomBall España: 13 canales asociados, 12 con datos y 0 programas nuevos.
- Centro deportivo: 46 eventos publicados; las 56 asociaciones evento-canal disponían de un programa de guía que cubría la hora de inicio exacta en esta ejecución. Los botones de seguimiento anuncian su estado con `aria-pressed` y una etiqueta accesible «Seguir» / «Dejar de seguir».
- Publicación: artefacto Pages con nombre único por intento, para que un reintento no choque con artefactos del mismo run.
- Interfaz: comprobación de escritorio y móvil (390 px) en Chromium; navegación, búsqueda, filtros, fichas, centro deportivo y cine sin errores de JavaScript ni desbordamiento horizontal.
- PWA: caché v13 con aviso de copia potencialmente antigua; las pruebas cubren también el estado «En emisión» con un dato válido sintético. Los recordatorios siguen comprobándose aunque se pause la actualización de red en segundo plano.
- Validación: 54 pruebas de integraciones correctas y 9 pruebas del motor XMLTV; sintaxis de todos los archivos JavaScript y de los 2 bloques inline correcta.

El catálogo conserva 50 canales, pero no todos tienen programación válida en cada ventana consultada. Los canales sin datos verificables permanecen sin horarios inventados.

## Actualizar la aplicación

1. Sustituir en la raíz el archivo \`Aurea-TV-6.0-Elite-AutoEPG-2h.zip\` por una versión nueva con el mismo nombre.
2. Confirmar el cambio en \`main\`.
3. Comprobar que el workflow termina correctamente.
4. Revisar la guía y los recursos de la web publicada.

## Privacidad y seguridad

No publicar claves, credenciales, tokens ni configuraciones privadas. Revisar cualquier archivo añadido al paquete antes de subir una nueva versión. El despliegue publica únicamente \`dist/\`, no las carpetas privadas o de desarrollo del ZIP.
