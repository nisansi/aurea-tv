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
5. Contrasta también con Teleonline y JoomBall España.
6. Fusiona solo emisiones válidas que no solapen con las existentes; la programación primaria tiene prioridad.
7. Descarta los bloques genéricos que solo repiten el nombre del canal o mensajes promocionales de DAZN.
8. Valida la guía antes de publicar únicamente el directorio web `dist/`.

Las integraciones complementarias son tolerantes a fallos: si una fuente no responde o cambia su formato, se conserva la guía válida de las demás fuentes. No se crean programas ni horarios ficticios. Los canales de eventos simultáneos pueden no tener emisiones cuando no hay partidos concurrentes.

## Última comprobación

Ejecución correcta del 29-12-2026 (run [52635660754](https://github.com/nisansi/aurea-tv/actions/runs/52635660754)):

- 50 canales en el catálogo.
- 49 canales identificados por al menos una fuente primaria.
- 29 canales con programación en el periodo consultado.
- 2.116 emisiones válidas en la guía publicada.
- 20 emisiones en curso al generar la guía.
- 50 logotipos disponibles.
- Orange TV: 27 identificadores del catálogo de Áurea contrastados, 12 canales con programación útil y 84 emisiones nuevas.
- Movistar Plus: 19 canales deportivos contrastados, 9 con programación útil y 11 emisiones nuevas.
- Teleonline: 43 canales asociados, 27 con datos; 0 emisiones nuevas.
- JoomBall España: 13 canales asociados, 12 con datos; 0 emisiones nuevas.

Los resultados de Orange TV y Movistar Plus se fusionan sin sobrescribir emisiones previas. Los bloques de relleno de varias señales adicionales se descartan; por eso no se cuentan como programación útil. La cobertura total sigue siendo de 29 canales con emisiones reales: las señales restantes pueden no tener eventos programados en el periodo consultado.

## Pruebas

En la última ejecución:
- 9 pruebas del motor XMLTV: correctas.
- 18 pruebas de integraciones y utilidades: correctas.

## Actualizar la aplicación

1. Sustituir en la raíz el archivo `Aurea-TV-6.0-Elite-AutoEPG-2h.zip` por una versión nueva con el mismo nombre.
2. Confirmar el cambio en `main`.
3. Esperar a que el workflow termine correctamente.
4. Comprobar la guía y los recursos de la web publicada.

## Privacidad y seguridad

No publicar claves, credenciales, tokens ni configuraciones privadas. Revisar cualquier archivo añadido al paquete antes de subir una nueva versión. El despliegue publica únicamente `dist/`, no las carpetas privadas o de desarrollo del ZIP.
