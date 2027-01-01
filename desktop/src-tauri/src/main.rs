#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use tauri::webview::PageLoadEvent;

const APP_VERSION: &str = env!("CARGO_PKG_VERSION");

fn update_notice_script() -> String {
    format!(r##"
(() => {{
  if (window.__AUREA_UPDATE_CHECK_STARTED__) return;
  window.__AUREA_UPDATE_CHECK_STARTED__ = true;
  const current = "{version}";
  const parse = value => String(value || "").replace(/^[^0-9]*/, "").split(".").map(x => parseInt(x, 10) || 0);
  const newer = (a, b) => {{
    const x = parse(a), y = parse(b);
    for (let i = 0; i < Math.max(x.length, y.length); i++) {{
      if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0);
    }}
    return false;
  }};
  const check = async () => {{
    try {{
      const response = await fetch("https://api.github.com/repos/nisansi/aurea-tv/releases/latest", {{
        headers: {{ "Accept": "application/vnd.github+json" }},
        cache: "no-store"
      }});
      if (!response.ok) return;
      const release = await response.json();
      const latest = String(release.tag_name || "").replace(/^desktop-v|^v/, "");
      if (!latest || !newer(latest, current) || !document.body) return;
      const banner = document.createElement("aside");
      banner.id = "aurea-desktop-update";
      banner.setAttribute("role", "status");
      banner.innerHTML = '<div><small>ÁUREA TV · ACTUALIZACIÓN DISPONIBLE</small><strong>La versión ' + latest + ' ya está lista</strong><span>Descárgala cuando quieras. La instalación no se hará automáticamente.</span></div><a href="' + String(release.html_url || "https://github.com/nisansi/aurea-tv/releases/latest") + '" target="_blank" rel="noopener noreferrer">Ver actualización ↗</a><button type="button" aria-label="Cerrar aviso">×</button>';
      Object.assign(banner.style, {{
        position: "fixed", zIndex: "2147483647", left: "50%", bottom: "22px",
        transform: "translateX(-50%)", width: "min(680px, calc(100vw - 32px))",
        display: "flex", alignItems: "center", gap: "18px", padding: "16px 18px",
        border: "1px solid rgba(218,184,116,.58)", borderRadius: "16px",
        background: "rgba(10,19,29,.97)", color: "#f4ead5",
        boxShadow: "0 18px 55px rgba(0,0,0,.42)", fontFamily: "Segoe UI, sans-serif"
      }});
      const copy = banner.querySelector("div");
      Object.assign(copy.style, {{display:"grid",gap:"4px",flex:"1",minWidth:"0"}});
      Object.assign(copy.querySelector("small").style, {{color:"#d9b66f",fontSize:"10px",letterSpacing:"1.4px",fontWeight:"700"}});
      Object.assign(copy.querySelector("strong").style, {{fontSize:"15px"}});
      Object.assign(copy.querySelector("span").style, {{fontSize:"12px",color:"#c4cbd0"}});
      const link = banner.querySelector("a");
      Object.assign(link.style, {{background:"#e8cc8d",color:"#17212a",padding:"11px 14px",borderRadius:"10px",fontSize:"12px",fontWeight:"700",textDecoration:"none",whiteSpace:"nowrap"}});
      const close = banner.querySelector("button");
      Object.assign(close.style, {{border:"0",background:"transparent",color:"#c7b58c",fontSize:"22px",cursor:"pointer"}});
      close.addEventListener("click", () => banner.remove());
      document.body.appendChild(banner);
    }} catch (_) {{
      // Update checks are best-effort and must never prevent Áurea TV from opening.
    }}
  }};
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", check, {{once:true}});
  else check();
}})();
"##, version = APP_VERSION)
}

fn main() {
    tauri::Builder::default()
        .on_page_load(|webview, payload| {
            if payload.event() != PageLoadEvent::Finished {
                return;
            }
            if payload.url().host_str() != Some("nisansi.github.io") {
                return;
            }
            let _ = webview.eval(&update_notice_script());
        })
        .run(tauri::generate_context!())
        .expect("No se pudo iniciar Áurea TV");
}
