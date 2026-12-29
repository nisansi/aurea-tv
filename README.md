# Áurea TV 6.0 Élite

Repositorio de publicación de la PWA Áurea TV.

## Publicación actual

La aplicación está desplegada mediante GitHub Pages desde el workflow **Deploy Áurea TV to GitHub Pages**.

- Aplicación: https://nisansi.github.io/aurea-tv/
- Repositorio: https://github.com/nisansi/aurea-tv
- Paquete web: `Aurea-TV-6.0-Elite-AutoEPG-2h.zip`
- Directorio publicado: `dist/` dentro del paquete extraído.

El workflow se ejecuta al actualizar el ZIP o el propio workflow, y también admite ejecución manual desde GitHub Actions.

## Actualizar la aplicación

1. Sustituir en la raíz del repositorio `Aurea-TV-6.0-Elite-AutoEPG-2h.zip` por la nueva versión, conservando exactamente ese nombre.
2. Confirmar el cambio en la rama `main`.
3. Esperar a que el workflow termine correctamente.
4. Abrir la aplicación y comprobar la guía y los recursos estáticos.

## EPG

El paquete incluye el motor y los datos de guía. La actualización automática prevista en el cliente consulta de nuevo cuando corresponde mientras la aplicación está abierta. La disponibilidad de datos depende de las fuentes XMLTV; si una fuente falla, no se debe inventar programación ni sustituir datos válidos por contenido ficticio.

## Privacidad y seguridad

No publicar claves, credenciales, tokens ni configuraciones privadas. Revisar cualquier archivo añadido al paquete antes de subir una nueva versión.
