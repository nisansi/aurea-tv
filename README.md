# Áurea TV 6.0 Élite

Repositorio de publicación de la PWA Áurea TV.

## Aplicación

- Web: https://nisansi.github.io/aurea-tv/
- Repositorio: https://github.com/nisansi/aurea-tv
- Paquete: `Aurea-TV-6.0-Elite-AutoEPG-2h.zip`

## Actualización automática de la guía

El workflow **Deploy Áurea TV to GitHub Pages** se ejecuta:
- Al actualizar el ZIP o el propio workflow en `main`.
- Automáticamente cada dos horas (GitHub Actions).
- Manualmente desde la pestaña Actions.

En cada ejecución:
1. Extrae la aplicación.
2. Ejecuta las pruebas del motor XMLTV y compila los módulos Python.
3. Consulta las fuentes XMLTV configuradas y valida los datos.
4. Si la actualización no supera las comprobaciones, conserva la guía anterior.
5. Publica el contenido de `dist/` en GitHub Pages.

La PWA también vuelve a consultar `guide.json` cada dos horas mientras está abierta y visible. El proceso programado del servidor permite actualizar la guía aunque nadie tenga la app abierta.

## Cobertura y límites

La ejecución del 29-12-2026 terminó correctamente: identificó 49 índices de canal, generó guía para 29 canales, con 2.328 emisiones, 47 eventos deportivos detectados y 50 logotipos disponibles. Son métricas de esa ejecución, no una garantía de cobertura futura. La disponibilidad depende de los proveedores XMLTV. No se fabrican horarios para canales sin datos.

## Actualizar la aplicación

1. Sustituir en la raíz el archivo `Aurea-TV-6.0-Elite-AutoEPG-2h.zip` por una versión nueva con el mismo nombre.
2. Confirmar el cambio en `main`.
3. Esperar a que el workflow finalice correctamente.
4. Comprobar la guía y los recursos en la web publicada.

## Privacidad y seguridad

No publicar claves, credenciales, tokens ni configuraciones privadas. Revisar cualquier archivo añadido al paquete antes de subir una nueva versión. El despliegue publica únicamente el directorio web `dist/`, no las carpetas privadas o de desarrollo del ZIP.
