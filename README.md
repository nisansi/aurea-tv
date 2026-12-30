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
4. Complementa la guía con Orange TV mediante sus segmentos EPG públicos, con el XMLTV diario de Movistar Plus publicado por [raulfdeztdo/epg](https://github.com/raulfdeztdo/epg) y con las fichas oficiales de programación de Movistar.
5. Consulta las fichas oficiales de los canales de Movistar para complementar las señales principales; Primera Federación conserva además su página específica de programación.
6. Contrasta los datos con Teleonline y JoomBall España.
7. Fusiona solo emisiones válidas que no solapen con las existentes; la programación primaria tiene prioridad.
8. Descarta los bloques genéricos que repiten el nombre del canal, promociones, `LOOP` y marcadores como `Próximo partido`.
9. Valida la guía antes de publicar únicamente el directorio web `dist/`.

Las integraciones complementarias son tolerantes a fallos: si una fuente no responde o cambia su formato, se conserva la guía válida de las demás fuentes. No se crean programas ni horarios ficticios.

## Última comprobación

Ejecución correcta del 30-12-2026 (run [52642960132](https://github.com/nisansi/aurea-tv/actions/runs/52642960132)):

- 50 canales en el catálogo.
- 49 canales identificados por al menos una fuente primaria.
- 29 canales con programación en el periodo consultado.
- 2.115 emisiones válidas en la guía publicada.
- 17 emisiones en curso al generar la guía.
- 50 logotipos disponibles.
- Orange TV: 27 identificadores contrastados, 12 canales con programación útil y 32 emisiones nuevas.
- Movistar Plus XMLTV y páginas oficiales: 40 identificadores reconocidos, 25 canales con programación útil, 92 emisiones nuevas y 32 bloques de relleno retirados. Las fichas oficiales aportaron programación adicional en varios canales deportivos.
- API OTT de Movistar Plus: 27 canales asociados; 60 consultas correctas en esta ejecución. Se añadieron 0 emisiones porque las válidas ya estaban cubiertas y las señales secundarias devolvieron bloques que repetían el nombre del canal. Se conserva como respaldo para futuras jornadas.
- El diagnóstico sigue distinguiendo canales con datos reales, canales asociados sin emisiones válidas y canales sin asociación a una fuente.
- Teleonline: 43 canales asociados, 27 con datos; 0 emisiones nuevas.
- JoomBall España: 13 canales asociados, 12 con datos; 0 emisiones nuevas.

No se copian horarios de un canal a otro. Las señales secundarias que solo devuelven títulos como el nombre del propio canal se mantienen sin programación inventada.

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
