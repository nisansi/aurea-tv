# Áurea TV 6.0 Élite

Repositorio de publicación de la PWA Áurea TV.

## Aplicación

- Web: https://nisansi.github.io/aurea-tv/
- Repositorio: https://github.com/nisansi/aurea-tv
- Paquete principal: `Aurea-TV-6.0-Elite-AutoEPG-2h.zip`

## Actualización automática

El workflow **Deploy Áurea TV to GitHub Pages** se ejecuta al actualizar el ZIP, el workflow o los scripts de automatización; también se programa cada dos horas y admite ejecución manual.

En cada ejecución:
1. Extrae la aplicación y comprueba el ciclo de actualización de la PWA.
2. Compila los módulos Python y ejecuta las pruebas del motor XMLTV y de las integraciones.
3. Consulta las tres fuentes XMLTV primarias configuradas.
4. Complementa la guía con Orange TV mediante sus segmentos EPG públicos y con el XMLTV diario de Movistar Plus publicado por [raulfdeztdo/epg](https://github.com/raulfdeztdo/epg).
5. Consulta las fichas oficiales de los canales de Movistar para complementar las señales principales; Primera Federación conserva además su página específica de programación.
6. Contrasta los datos con Teleonline y JoomBall España.
7. Fusiona solo emisiones válidas que no solapen con las existentes; la programación primaria tiene prioridad.
8. Descarta los bloques genéricos que repiten el nombre del canal, promociones, `LOOP` y marcadores como `Próximo partido`.
9. Valida la guía antes de publicar únicamente el directorio web `dist/`.

Las integraciones complementarias son tolerantes a fallos: si una fuente no responde o cambia su formato, se conserva la guía válida de las demás fuentes. No se crean programas ni horarios ficticios.

## Última comprobación

Ejecución correcta del 30-12-2026 (run [52641926280](https://github.com/nisansi/aurea-tv/actions/runs/52641926280)):

- 50 canales en el catálogo.
- 49 canales identificados por al menos una fuente primaria.
- 29 canales con programación en el periodo consultado.
- 2.115 emisiones válidas en la guía publicada.
- 17 emisiones en curso al generar la guía.
- 50 logotipos disponibles.
- Orange TV: 27 identificadores contrastados, 12 canales con programación útil y 32 emisiones nuevas.
- Movistar Plus: 40 identificadores de canal reconocidos mediante IDs verificados y coincidencias exactas con nombres/alias únicos del catálogo; 25 canales con programación útil y 92 emisiones añadidas en esta ejecución. El diagnóstico individual clasifica 12 canales deportivos con datos, 15 asociados pero sin emisiones válidas y 10 sin asociación a una fuente en esta ventana.
- Se consultan fichas oficiales de M+ LaLiga, DAZN LaLiga, Liga de Campeones y DAZN 1, además de la página de programación de Primera Federación. Se incorporan únicamente eventos con fecha, título y canal verificados; las señales secundarias que solo muestran relleno se descartan.
- DAZN MotoGP: no hay una fuente pública actual que supere la comprobación de identidad; no se le asigna programación de DAZN 1.
- Se retiraron 32 bloques de relleno o identificadores de canal, incluidos `LOOP` y `Próximo partido`; se validan y filtran antes de publicar.
- Teleonline: 43 canales asociados, 27 con datos; 0 emisiones nuevas.
- JoomBall España: 13 canales asociados, 12 con datos; 0 emisiones nuevas.

La cobertura permanece en 29 canales con emisiones reales. El diagnóstico distingue canales asociados pero sin emisiones válidas de aquellos sin asociación. Los bloques de relleno se eliminan también de la guía base. Las señales adicionales de LaLiga, HyperMotion, Champions y DAZN pueden carecer de emisiones propias en el periodo consultado o no disponer de una fuente pública fiable. No se rellenan con la programación de otros canales.

## Pruebas

En la última ejecución:
- 9 pruebas del motor XMLTV: correctas.
- 31 pruebas de integraciones y utilidades: correctas.

## Actualizar la aplicación

1. Sustituir en la raíz el archivo `Aurea-TV-6.0-Elite-AutoEPG-2h.zip` por una versión nueva con el mismo nombre.
2. Confirmar el cambio en `main`.
3. Esperar a que el workflow termine correctamente.
4. Comprobar la guía y los recursos de la web publicada.

## Privacidad y seguridad

No publicar claves, credenciales, tokens ni configuraciones privadas. Revisar cualquier archivo añadido al paquete antes de subir una nueva versión. El despliegue publica únicamente `dist/`, no las carpetas privadas o de desarrollo del ZIP.
