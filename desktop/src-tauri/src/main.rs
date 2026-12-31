#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    // Keep the first public desktop build deliberately minimal: no updater
    // plugin is initialized until its public key and endpoint are configured.
    tauri::Builder::default()
        .run(tauri::generate_context!())
        .expect("No se pudo iniciar Áurea TV");
}
