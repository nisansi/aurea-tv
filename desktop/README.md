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

## Actualizaciones

La web se carga desde `https://nisansi.github.io/aurea-tv/`, por lo que las publicaciones de la web aparecen en la app sin reinstalar el ejecutable.

El actualizador nativo de Tauri permanece desactivado en la versión 0.1.2 para evitar inicializarlo sin una clave pública ni endpoints configurados. Se activará en una versión posterior, cuando la clave de firma se genere y se guarde de forma segura en GitHub Secrets.


## Identidad visual

El SVG original está en `icons/aurea-tv-icon.svg`. El comando `npm run icons` genera los formatos que Tauri necesita, incluido `icon.ico` para Windows.
