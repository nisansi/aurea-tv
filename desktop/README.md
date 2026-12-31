# Áurea TV para Windows

Aplicación de escritorio basada en **Tauri 2**.

## Qué hace esta primera versión

- Abre Áurea TV en una ventana nativa independiente de Windows.
- Usa el nombre y el emblema solar propios de Áurea.
- Mantiene la web sincronizada: las publicaciones en GitHub Pages aparecen en la app al volver a cargarla, sin reinstalar el programa.
- Compila un instalador NSIS `.exe` para Windows x64 mediante GitHub Actions.

La ventana carga la web publicada en `https://nisansi.github.io/aurea-tv/`. Por tanto, necesita conexión a Internet para mostrar la interfaz y la programación.

## Compilar localmente

Requisitos: Node.js LTS, Rust estable y los requisitos de desarrollo de Tauri para Windows (incluido WebView2).

Desde esta carpeta:

```powershell
npm install
npm run icons
npm run build
```

El instalador aparecerá en `src-tauri/target/release/bundle/nsis/`.

## Actualizaciones nativas

La web ya se actualiza al publicar Áurea TV. Para actualizar el propio ejecutable de Windows sin volver a descargar el instalador, Tauri requiere paquetes firmados.

La clave privada debe generarse y conservarse en el equipo del propietario; **no debe subirse al repositorio ni compartirse en chats**. Cuando vayamos a activar las actualizaciones nativas:

1. Generar la pareja de claves con `npm run tauri signer generate -- -w "$HOME/.tauri/aurea-tv.key"`.
2. Guardar el contenido de la clave privada como secreto de GitHub `TAURI_SIGNING_PRIVATE_KEY` (y `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` si se protegió con contraseña).
3. Añadir la clave pública a `tauri.conf.json`, activar `createUpdaterArtifacts` y publicar los artefactos firmados en GitHub Releases.

El código nativo ya incorpora el plugin updater y comprueba si hay una actualización; esa comprobación no podrá encontrar paquetes hasta configurar la clave pública, el endpoint y los secretos indicados.

## Identidad visual

El SVG original está en `icons/aurea-tv-icon.svg`. El comando `npm run icons` genera los formatos que Tauri necesita, incluido `icon.ico` para Windows.
