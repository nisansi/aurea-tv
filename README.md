# Áurea TV 6.0 Élite

Repositorio de publicación de la PWA Áurea TV.

## Aplicación

- Web: https://nisansi.github.io/aurea-tv/
- Repositorio: https://github.com/nisansi/aurea-tv
- Paquete principal: `Aurea-TV-6.0-Elite-AutoEPG-2h.zip`

## Actualización automática

El workflow **Deploy Áurea TV to GitHub Pages** se ejecuta al actualizar el ZIP, el workflow o los scripts de automatización; también se programa cada dos horas y admite ejecución manual.

En cada ejecución:
1. Extrae la aplicación.
2. Compila los módulos Python y ejecuta las pruebas del motor XMLTV y de la fusión de fuentes.
3. Consulta las tres fuentes primarias configuradas.
4. Consulta dos fuentes XMLTV complementarias (Teleonline y JoomBall España).
5. Fusiona solo emisiones no solapadas; los datos primarios existentes tienen prioridad.
6. Valida la guía antes de publicarla.
7. Publica únicamente el directorio web `dist/`.

Si una fuente complementaria falla, se conserva el resultado de las fuentes primarias. No se crean programas ni horarios ficticios.

## Última comprobación

Ejecución del 29-12-2026:
- 50 canales en el catálogo.
- 49 canales identificados por al menos una fuente primaria.
- 29 canales con programación en el periodo consultado.
- 2.021 emisiones válidas en la guía publicada.
- 20 emisiones en curso al generar la guía.
- 50 logotipos disponibles.
- Teleonline: 43 canales asociados, 27 con datos; 0 emisiones nuevas respecto a la guía primaria.
- JoomBall España: 13 canales asociados, 12 con datos; 0 emisiones nuevas respecto a la guía primaria.

Las dos fuentes complementarias han servido como contraste, pero en esta ejecución no han aumentado la cobertura. Los canales deportivos de señal adicional pueden no tener programación cuando no hay eventos simultáneos; no deben considerarse fallos permanentes ni rellenarse con horarios inventados.

## Actualizar la aplicación

1. Sustituir en la raíz el archivo `Aurea-TV-6.0-Elite-AutoEPG-2h.zip` por una versión nueva con el mismo nombre.
2. Confirmar el cambio en `main`.
3. Esperar a que el workflow termine correctamente.
4. Comprobar la guía y los recursos de la web publicada.

## Privacidad y seguridad

No publicar claves, credenciales, tokens ni configuraciones privadas. Revisar cualquier archivo añadido al paquete antes de subir una nueva versión. El despliegue publica únicamente `dist/`, no las carpetas privadas o de desarrollo del ZIP.
