# Áurea TV 6.0 Élite

Repositorio de publicación de la PWA Áurea TV.

## Aplicación

- Web: https://nisansi.github.io/aurea-tv/
- Repositorio: https://github.com/nisansi/aurea-tv
- Paquete principal: \`Aurea-TV-6.0-Elite-AutoEPG-2h.zip\`

## Actualización automática

El workflow **Deploy Áurea TV to GitHub Pages** se ejecuta al actualizar el ZIP, el workflow o los scripts de automatización; también está programado **cada hora, al minuto 17 UTC**, y admite ejecución manual.

La aplicación solicita una actualización de la guía cada hora mientras está visible. En segundo plano pausa las consultas de red, pero sigue comprobando recordatorios cuando el temporizador del navegador se ejecuta. Cada intento de despliegue usa un nombre de artefacto Pages distinto para permitir reintentos sin colisiones. La ejecución automática por cron ya está confirmada: el run 103 se lanzó con el evento `schedule` el 30-12-2026 a las 09:20 UTC y terminó correctamente. Esto verifica que GitHub Actions está disparando el proceso programado; no garantiza que futuras ejecuciones no sufran retrasos puntuales.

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

Ejecución automática correcta del 30-12-2026: [run 103](https://github.com/nisansi/aurea-tv/actions/runs/52720066534). Se lanzó por `schedule` y publicó correctamente GitHub Pages.

- Catálogo: 50 canales.
- Guía publicada: 29 canales con programación válida, 2.123 programas y 1.973 programas futuros en el momento de la validación.
- Evolución respecto al run 102: 52 programas más y 4 eventos deportivos más en la guía publicada.
- Orange TV: 27 identificadores verificados, 15 canales con programación útil y 95 programas añadidos.
- Movistar Plus: 40 identificadores de catálogo, 24 canales con programación útil, 7 programas nuevos, 84 bloques de relleno eliminados y 0 errores en las fichas HTML.
- Emisión detectada: 2 marcadores válidos «Ahora en emisión», mostrados en M+ LaLiga 1 y M+ Liga de Campeones 1 con el título y la hora de detección de Movistar. No se inventan horas de inicio.
- API OTT de Movistar: 27 canales asociados y 63 de 63 consultas correctas; no añadió programas porque los eventos válidos ya estaban cubiertos o se solapaban con la guía existente.
- Teleonline: 43 canales asociados, 27 con datos y 24 programas añadidos.
- JoomBall España: 13 canales asociados, 12 con datos y 0 programas nuevos.
- Centro deportivo: 50 eventos publicados, frente a los 46 del run 102.
- PWA: caché v13 con aviso cuando se muestra una guía guardada potencialmente desactualizada; las actualizaciones de red se pausan en segundo plano y los recordatorios siguen comprobándose cuando el navegador ejecuta el temporizador.
- Validación del run 103: 54 pruebas de integraciones y 9 pruebas del motor XMLTV correctas; sintaxis de todos los archivos JavaScript y de los bloques inline correcta; guía validada y publicación completada.
- La comprobación de escritorio y móvil en Chromium de navegación, búsqueda, filtros, fichas, centro deportivo y cine se realizó en el run 102.

La guía mantiene el catálogo de 50 canales, pero no todos tienen programación válida en cada ventana consultada. Los canales sin datos verificables permanecen sin horarios inventados.

## Actualizar la aplicación

1. Sustituir en la raíz el archivo \`Aurea-TV-6.0-Elite-AutoEPG-2h.zip\` por una versión nueva con el mismo nombre.
2. Confirmar el cambio en \`main\`.
3. Comprobar que el workflow termina correctamente.
4. Revisar la guía y los recursos de la web publicada.

## Privacidad y seguridad

No publicar claves, credenciales, tokens ni configuraciones privadas. Revisar cualquier archivo añadido al paquete antes de subir una nueva versión. El despliegue publica únicamente \`dist/\`, no las carpetas privadas o de desarrollo del ZIP.
