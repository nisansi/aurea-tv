#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    tauri::Builder::default()
        // The signed updater is wired in the next setup stage. Its plugin is
        // included now so the native shell does not need restructuring later.
        .plugin(tauri_plugin_updater::Builder::new().build())
        .run(tauri::generate_context!())
        .expect("No se pudo iniciar Áurea TV");
}
