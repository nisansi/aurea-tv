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

## Actualizaciones semimanuales

La aplicación comprueba al abrirse si existe una versión más reciente publicada en GitHub Releases.

- Si no hay una versión nueva, no muestra avisos.
- Si existe una versión nueva, aparece un aviso discreto dentro de Áurea TV.
- El usuario pulsa **Ver actualización** para abrir la publicación y descargar el instalador.
- La descarga y la instalación son manuales: la app no reemplaza ni instala el ejecutable por su cuenta.
- La web sigue actualizándose al publicar cambios en GitHub Pages, sin reinstalar el ejecutable.

El workflow `.github/workflows/release-windows-app.yml` compila el instalador NSIS y publica una release con el número de versión de `package.json`. Para la siguiente versión, se incrementa la versión en `package.json`, `src-tauri/Cargo.toml` y `src-tauri/tauri.conf.json`; el workflow genera el instalador y la publicación.

La comprobación de versiones es independiente del inicio de la aplicación y falla de forma silenciosa si GitHub no está disponible, para que un problema de conexión nunca impida abrir Áurea TV.

## Identidad visual

El SVG original está en `icons/aurea-tv-icon.svg`. El comando `npm run icons` genera los formatos que Tauri necesita, incluido `icon.ico` para Windows.
