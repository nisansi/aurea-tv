# Áurea TV 6.0 Élite

Repositorio de despliegue de la PWA Áurea TV.

## Estado
Se ha añadido el workflow de GitHub Pages. La aplicación web original aún debe incorporarse en `dist/` antes de publicar: el ZIP fuente se ha inspeccionado en el entorno de trabajo, pero la conexión GitHub disponible en esta sesión solo permite crear/actualizar archivos de texto y no transferir directamente el ZIP binario completo.

## Publicación
1. Añadir el contenido web original dentro de `dist/` (incluyendo `index.html`, JS/CSS, `guide.json`, iconos y manifest).
2. En GitHub, ir a Settings → Pages y seleccionar GitHub Actions como Source.
3. Ejecutar el workflow **Deploy Áurea TV to GitHub Pages** desde Actions.

La URL esperada de Pages será `https://nisansi.github.io/aurea-tv/` una vez configurado y completado el primer despliegue. No se debe considerar activa hasta que Actions confirme el despliegue.

## Privacidad
No subir claves, credenciales ni el servicio privado de `companion/`.
