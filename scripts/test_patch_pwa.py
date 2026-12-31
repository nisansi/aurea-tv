import unittest

from scripts.patch_pwa import (
    OLD_TICK, SAFE_TICK, LEGACY_SAFE_TICK, OLD_DECL, SAFE_DECL, OLD_FETCH, SAFE_FETCH,
    OLD_SUCCESS, SAFE_SUCCESS, OLD_LOAD, SAFE_LOAD, OLD_DATA, SAFE_DATA, OLD_RENDER, SAFE_RENDER, OLD_NOTE, SAFE_NOTE,
    OLD_CATCH_CACHE, SAFE_CATCH_CACHE,
    OLD_SEARCH, SAFE_SEARCH, OLD_BLOCK, SAFE_BLOCK, OLD_SOURCES, SAFE_SOURCES, OLD_GRID, SAFE_GRID,
    OLD_SW_CACHE, PREVIOUS_SW_CACHE, PREVIOUS_SW_CACHE_V20, PREVIOUS_SW_CACHE_V21, PREVIOUS_SW_CACHE_V22, PREVIOUS_SW_CACHE_V23, PREVIOUS_SW_CACHE_V24, SAFE_SW_CACHE, OLD_SW_FALLBACK, SAFE_SW_FALLBACK,
    OLD_TEAM, SAFE_TEAM,
    patch_content, patch_index_content, patch_elite_content, patch_sw_content,
)


class PwaPatchTests(unittest.TestCase):
    def test_patches_the_single_tick_function(self):
        self.assertEqual(patch_content(OLD_TICK), SAFE_TICK)

    def test_is_idempotent_for_safe_tick(self):
        self.assertEqual(patch_content(SAFE_TICK), SAFE_TICK)

    def test_reminders_are_checked_before_background_refresh_guard(self):
        self.assertLess(SAFE_TICK.index("reminders()"), SAFE_TICK.index("document.visibilityState"))
        self.assertIn("if(document.visibilityState!=='visible')return", SAFE_TICK)

    def test_upgrades_visibility_safe_two_hour_tick_to_hourly(self):
        from scripts.patch_pwa import patch_index_content
        source = ";".join([
            LEGACY_SAFE_TICK, SAFE_DECL, SAFE_FETCH, SAFE_SUCCESS, SAFE_LOAD,
            SAFE_DATA, SAFE_RENDER, SAFE_NOTE, SAFE_SEARCH, SAFE_BLOCK, SAFE_SOURCES, SAFE_CATCH_CACHE
        ])
        result = patch_index_content(source)
        self.assertIn(SAFE_TICK, result)
        self.assertNotIn(LEGACY_SAFE_TICK, result)

    def test_patches_index_for_stale_and_live_state(self):
        old = [OLD_TICK, OLD_DECL, OLD_FETCH, OLD_SUCCESS, OLD_LOAD, OLD_DATA,
               OLD_RENDER, OLD_NOTE, OLD_SEARCH, OLD_BLOCK, OLD_SOURCES, OLD_CATCH_CACHE]
        safe = [SAFE_TICK, SAFE_DECL, SAFE_FETCH, SAFE_SUCCESS, SAFE_LOAD, SAFE_DATA,
                SAFE_RENDER, SAFE_NOTE, SAFE_SEARCH, SAFE_BLOCK, SAFE_SOURCES, SAFE_CATCH_CACHE]
        self.assertEqual(patch_index_content(";".join(old)), ";".join(safe))

    def test_index_patch_is_idempotent(self):
        safe = [SAFE_TICK, SAFE_DECL, SAFE_FETCH, SAFE_SUCCESS, SAFE_LOAD, SAFE_DATA,
                SAFE_RENDER, SAFE_NOTE, SAFE_SEARCH, SAFE_BLOCK, SAFE_SOURCES, SAFE_CATCH_CACHE]
        source = ";".join(safe)
        self.assertEqual(patch_index_content(source), source)

    def test_footer_lists_all_integrated_epg_sources(self):
        safe_prefix = [SAFE_TICK, SAFE_DECL, SAFE_FETCH, SAFE_SUCCESS, SAFE_LOAD, SAFE_DATA,
                       SAFE_RENDER, SAFE_NOTE, SAFE_SEARCH, SAFE_BLOCK]
        source = ";".join(safe_prefix + [OLD_SOURCES, OLD_CATCH_CACHE])
        expected = ";".join(safe_prefix + [SAFE_SOURCES, SAFE_CATCH_CACHE])
        result = patch_index_content(source)
        self.assertEqual(result, expected)
        for provider in ("Orange TV", "Movistar Plus", "Teleonline", "JoomBall", "FreeEPG España", "Open-EPG España"):
            self.assertIn(provider, result)
        self.assertIn('href="https://www.open-epg.com/files/spain.xml.gz"', result)

    def test_local_storage_fallback_updates_coverage_summary(self):
        self.assertIn("renderEpgCoverage(true)", SAFE_CATCH_CACHE)
        self.assertIn("Copia local · ", SAFE_LOAD)
        self.assertIn("epg-missing", SAFE_LOAD)

    def test_footer_shows_live_guide_coverage(self):
        self.assertIn('id="epg-status"', SAFE_SOURCES)
        self.assertIn('id="epg-source-health"', SAFE_SOURCES)
        self.assertIn('id="epg-source-list"', SAFE_SOURCES)
        self.assertIn("last_checked_at", SAFE_LOAD)
        self.assertIn("last_success_at", SAFE_LOAD)
        self.assertIn("last_error", SAFE_LOAD)
        self.assertIn("source.request_ok", SAFE_LOAD)
        self.assertIn("consulta correcta", SAFE_LOAD)
        self.assertIn("respuesta parcial", SAFE_LOAD)
        self.assertIn("error de consulta", SAFE_LOAD)
        self.assertIn("request_errors_count", SAFE_LOAD)
        self.assertIn("source_channels_mapped", SAFE_LOAD)
        self.assertIn("programas analizados", SAFE_LOAD)
        self.assertIn("programas añadidos", SAFE_LOAD)
        self.assertIn("alias verificados", SAFE_LOAD)
        self.assertIn("identity_mismatch_channels", SAFE_LOAD)
        self.assertIn("IDs rechazados por identidad", SAFE_LOAD)
        self.assertIn("ID rechazado porque el rótulo no coincide", SAFE_LOAD)
        self.assertIn("IDs excluidos por identidad", SAFE_LOAD)
        self.assertIn("unmatched_sports_channels", SAFE_LOAD)
        self.assertIn("canales deportivos sin asociación", SAFE_LOAD)
        self.assertIn("sample_titles", SAFE_LOAD)
        self.assertIn("current_or_upcoming_rows", SAFE_LOAD)
        self.assertIn("max-height:min(65vh,480px)", SAFE_SOURCES)
        self.assertIn("overscroll-behavior:contain", SAFE_SOURCES)
        self.assertIn("segmentos fallidos", SAFE_LOAD)
        self.assertIn("consultas de páginas fallidas", SAFE_LOAD)
        self.assertIn("sin programación válida en esta fuente", SAFE_LOAD)
        self.assertIn('aria-live="polite"', SAFE_SOURCES)
        self.assertIn("renderEpgCoverage(stale)", SAFE_SUCCESS)
        self.assertIn("ready.length+'/'+total+' canales ('+percentage+'%)", SAFE_LOAD)
        self.assertIn("const validShow=show=>", SAFE_LOAD)
        self.assertIn("show.end>now", SAFE_LOAD)
        self.assertIn("emisiones vigentes/futuras", SAFE_LOAD)
        self.assertIn("missing.map(channel=>{", SAFE_LOAD)
        self.assertIn("Copia local · ", SAFE_LOAD)

    def test_coverage_counts_the_full_catalog_not_only_channels_present_in_guide(self):
        self.assertIn("guideChannels=Array.isArray(data.channels)?data.channels:[]", SAFE_LOAD)
        self.assertIn("new Map(guideChannels.map(channel=>[channel.name,channel]))", SAFE_LOAD)
        self.assertIn("(Array.isArray(catalog)?catalog:[]).map(item=>", SAFE_LOAD)
        self.assertNotIn("const channels=Array.isArray(data.channels)?data.channels:[]", SAFE_LOAD)

    def test_coverage_panel_lists_missing_channels_and_percentage(self):
        self.assertIn('id="epg-coverage"', SAFE_SOURCES)
        self.assertIn('id="epg-missing"', SAFE_SOURCES)
        self.assertIn("Math.round(ready.length*100/total)", SAFE_LOAD)
        self.assertIn("missing.map(channel=>{", SAFE_LOAD)
        self.assertIn("Todos los canales tienen programación", SAFE_LOAD)
        self.assertIn("channel_diagnostics", SAFE_LOAD)
        self.assertIn("no_source_mapping", SAFE_LOAD)
        self.assertIn("identity_mismatch", SAFE_LOAD)
        self.assertIn("mapped_but_empty", SAFE_LOAD)
        self.assertIn("source.channel_diagnostics", SAFE_LOAD)
        self.assertIn("source_error", SAFE_LOAD)
        self.assertIn("partial_source_error", SAFE_LOAD)
        self.assertIn("datos válidos, con errores parciales", SAFE_LOAD)
        self.assertIn("excluded_unverified_source", SAFE_LOAD)
        self.assertIn("asociación excluida por datos incoherentes", SAFE_LOAD)
        self.assertIn("mapped_no_programmes", SAFE_LOAD)
        self.assertIn("has_valid_events", SAFE_LOAD)
        self.assertIn("sin diagnóstico individual disponible", SAFE_LOAD)

    def test_footer_source_patch_is_idempotent(self):
        safe = [SAFE_TICK, SAFE_DECL, SAFE_FETCH, SAFE_SUCCESS, SAFE_LOAD, SAFE_DATA,
                SAFE_RENDER, SAFE_NOTE, SAFE_SEARCH, SAFE_BLOCK, SAFE_SOURCES, SAFE_CATCH_CACHE]
        self.assertEqual(patch_index_content(";".join(safe)), ";".join(safe))

    def test_empty_channel_note_does_not_claim_channel_is_inactive(self):
        self.assertIn("sourceDiagnostics", SAFE_NOTE)
        self.assertIn("Una o más fuentes no respondieron", SAFE_NOTE)
        self.assertIn("Fuentes consultadas sin emisiones válidas en esta ventana", SAFE_NOTE)
        self.assertIn("Sin programación disponible en la guía", SAFE_NOTE)
        self.assertNotIn("Sin emisiones anunciadas", SAFE_NOTE)
        self.assertNotIn("Sin fuente verificada", SAFE_NOTE)

    def test_patches_compact_channel_cards(self):
        self.assertEqual(patch_elite_content(OLD_GRID), SAFE_GRID)
        self.assertEqual(patch_elite_content(SAFE_GRID), SAFE_GRID)

    def test_patches_team_follow_state_for_screen_readers(self):
        from scripts.patch_pwa import patch_plus_content
        result = patch_plus_content(OLD_TEAM)
        self.assertEqual(result, SAFE_TEAM)
        self.assertIn("""aria-pressed="'+on+'""", result)
        self.assertIn('Dejar de seguir ', result)

    def test_team_follow_accessibility_patch_is_idempotent(self):
        from scripts.patch_pwa import patch_plus_content
        self.assertEqual(patch_plus_content(SAFE_TEAM), SAFE_TEAM)

    def test_pwa_shell_cache_version_is_bumped_for_ui_refresh(self):
        from scripts.patch_pwa import PREVIOUS_SW_CACHE, PREVIOUS_SW_CACHE_V20, PREVIOUS_SW_CACHE_V21, PREVIOUS_SW_CACHE_V22, PREVIOUS_SW_CACHE_V23, PREVIOUS_SW_CACHE_V24
        self.assertIn("aurea-shell-v25", SAFE_SW_CACHE)
        self.assertIn("aurea-shell-v24", PREVIOUS_SW_CACHE_V24)
        self.assertIn("aurea-shell-v23", PREVIOUS_SW_CACHE_V23)
        self.assertIn("aurea-shell-v22", PREVIOUS_SW_CACHE_V22)
        self.assertIn("aurea-shell-v21", PREVIOUS_SW_CACHE_V21)
        self.assertIn("aurea-shell-v20", PREVIOUS_SW_CACHE_V20)
        self.assertIn("aurea-shell-v19", PREVIOUS_SW_CACHE)

    def test_service_worker_upgrades_existing_v19_shell_cache(self):
        source = PREVIOUS_SW_CACHE + ";try{fetch()}" + SAFE_SW_FALLBACK
        result = patch_sw_content(source)
        self.assertIn(SAFE_SW_CACHE, result)
        self.assertNotIn(PREVIOUS_SW_CACHE, result)

    def test_service_worker_upgrades_existing_v20_shell_cache(self):
        source = PREVIOUS_SW_CACHE_V20 + ";try{fetch()}" + SAFE_SW_FALLBACK
        result = patch_sw_content(source)
        self.assertIn(SAFE_SW_CACHE, result)
        self.assertNotIn(PREVIOUS_SW_CACHE_V20, result)

    def test_service_worker_upgrades_existing_v21_shell_cache(self):
        source = PREVIOUS_SW_CACHE_V21 + ";try{fetch()}" + SAFE_SW_FALLBACK
        result = patch_sw_content(source)
        self.assertIn(SAFE_SW_CACHE, result)
        self.assertNotIn(PREVIOUS_SW_CACHE_V21, result)

    def test_service_worker_upgrades_existing_v24_shell_cache(self):
        source = PREVIOUS_SW_CACHE_V24 + ";try{fetch()}" + SAFE_SW_FALLBACK
        result = patch_sw_content(source)
        self.assertIn(SAFE_SW_CACHE, result)
        self.assertNotIn(PREVIOUS_SW_CACHE_V24, result)

    def test_service_worker_upgrades_existing_v23_shell_cache(self):
        source = PREVIOUS_SW_CACHE_V23 + ";try{fetch()}" + SAFE_SW_FALLBACK
        result = patch_sw_content(source)
        self.assertIn(SAFE_SW_CACHE, result)
        self.assertNotIn(PREVIOUS_SW_CACHE_V23, result)

    def test_service_worker_upgrades_existing_v22_shell_cache(self):
        source = PREVIOUS_SW_CACHE_V22 + ";try{fetch()}" + SAFE_SW_FALLBACK
        result = patch_sw_content(source)
        self.assertIn(SAFE_SW_CACHE, result)
        self.assertNotIn(PREVIOUS_SW_CACHE_V22, result)

    def test_service_worker_marks_cached_guide_as_stale(self):
        source = OLD_SW_CACHE + ";try{fetch()}" + OLD_SW_FALLBACK
        result = patch_sw_content(source)
        self.assertIn(SAFE_SW_CACHE, result)
        self.assertIn(SAFE_SW_FALLBACK, result)
        self.assertIn("X-Aurea-Stale", result)

    def test_service_worker_patch_is_idempotent(self):
        source = SAFE_SW_CACHE + ";try{fetch()}" + SAFE_SW_FALLBACK
        self.assertEqual(patch_sw_content(source), source)

    def test_refuses_unexpected_index_source(self):
        with self.assertRaises(ValueError):
            patch_index_content("different source")

    def test_refuses_unexpected_elite_source(self):
        with self.assertRaises(ValueError):
            patch_elite_content("different source")

    def test_refuses_unexpected_service_worker_source(self):
        with self.assertRaises(ValueError):
            patch_sw_content("different source")


    def test_source_health_panel_exposes_partial_coverage_and_degraded_sources(self):
        from scripts.patch_pwa import SAFE_LOAD
        self.assertIn("source.degraded===true", SAFE_LOAD)
        self.assertIn("cobertura de consultas", SAFE_LOAD)
        self.assertIn("source.request_coverage_percent", SAFE_LOAD)


if __name__ == "__main__":
    unittest.main()
