"""Regression checks for the GitHub Actions EPG schedule gates."""
import unittest
from pathlib import Path


WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "deploy.yml"
TEXT = WORKFLOW.read_text(encoding="utf-8")


def step(name: str) -> str:
    marker = f"      - name: {name}\n"
    if TEXT.count(marker) != 1:
        raise AssertionError(f"Expected exactly one workflow step named {name!r}")
    tail = TEXT.split(marker, 1)[1]
    return tail.split("\n      - name:", 1)[0]


class WorkflowSchedulingTests(unittest.TestCase):
    def test_readme_changes_trigger_validation_and_pages_deploy(self):
        push_block = TEXT.split("  push:", 1)[1].split("  schedule:", 1)[0]
        self.assertIn("      - 'README.md'", push_block)

    def test_open_epg_window_uses_madrid_local_hour(self):
        prepare = step("Prepare Open-EPG cache day (Madrid)")
        self.assertIn('hour="$(TZ=Europe/Madrid date +%H)"', prepare)
        self.assertIn('echo "eligible=true" >> "$GITHUB_OUTPUT"', prepare)
        self.assertIn('echo "eligible=false" >> "$GITHUB_OUTPUT"', prepare)
        self.assertIn('[ "$hour" -ge 20 ]', prepare)

    def test_download_is_gated_until_the_daily_window(self):
        download = step("Download Open-EPG Spain once daily after 20:00 Madrid")
        self.assertIn("steps.open_epg_day.outputs.eligible == 'true'", download)
        # Keep a second guard inside the script, in case the action is changed later.
        self.assertIn('hour="$(TZ=Europe/Madrid date +%H)"', download)
        self.assertIn('[ "$hour" -lt 20 ]', download)

    def test_expected_wait_before_20_does_not_record_a_source_failure(self):
        record = step("Record Open-EPG failure when the daily feed was not imported")
        self.assertIn("steps.open_epg_day.outputs.eligible == 'true'", record)
        self.assertIn("steps.download_open_epg.outputs.downloaded != 'true'", record)
        self.assertNotIn("eligible == 'false'", record)

    def test_pre_20_skip_is_logged_without_changing_source_health(self):
        status = step("Report Open-EPG daily window status")
        self.assertIn("steps.open_epg_day.outputs.eligible != 'true'", status)
        self.assertIn("anterior a las 20:00", status)
        self.assertNotIn("record_source_check", status)

    def test_open_epg_download_failure_message_does_not_claim_time_skip(self):
        record = step("Record Open-EPG failure when the daily feed was not imported")
        self.assertIn("la descarga o la importación del feed diario falló", record)
        self.assertNotIn("no se ejecutó por la franja horaria", record)


    def test_cached_feed_import_failures_are_recorded_for_both_sources(self):
        for source in ("free_epg", "open_epg"):
            supplement = step(
                "Supplement guide from FreeEPG Spain (daily cached)"
                if source == "free_epg"
                else "Supplement guide from Open-EPG Spain (daily cached)"
            )
            record = step(
                "Record FreeEPG failure when the daily feed was not imported"
                if source == "free_epg"
                else "Record Open-EPG failure when the daily feed was not imported"
            )
            self.assertIn(f"id: supplement_{source}", supplement)
            self.assertIn(f"steps.supplement_{source}.outcome != 'success'", record)
            self.assertIn("la descarga o la importación del feed diario falló", record)

    def test_free_epg_daily_cache_restores_by_madrid_day_and_imports_cache_hits(self):
        key = step("Prepare FreeEPG Spain cache key (Madrid)")
        restore = step("Restore FreeEPG Spain daily guide")
        supplement = step("Supplement guide from FreeEPG Spain (daily cached)")
        self.assertIn("TZ=Europe/Madrid date +%F", key)
        self.assertIn("actions/cache/restore@v4", restore)
        self.assertIn("key: ${{ steps.free_epg_day.outputs.key }}", restore)
        self.assertIn("steps.free_epg_cache.outputs.cache-hit == 'true'", supplement)

    def test_health_history_uses_fallback_keys_across_workflow_runs(self):
        restore = step("Restore EPG source health history")
        save = step("Cache EPG source health history")
        self.assertIn("actions/cache/restore@v4", restore)
        self.assertIn("restore-keys:", restore)
        self.assertIn("aurea-epg-health-", restore)
        self.assertIn("actions/cache/save@v4", save)

    def test_cache_restore_and_cached_feed_import_remain_available(self):
        restore = step("Restore Open-EPG Spain daily guide")
        supplement = step("Supplement guide from Open-EPG Spain (daily cached)")
        self.assertIn("actions/cache/restore@v4", restore)
        self.assertIn("steps.open_epg_cache.outputs.cache-hit == 'true'", supplement)
        self.assertIn("steps.download_open_epg.outputs.downloaded == 'true'", supplement)

    def test_pushes_after_20_madrid_can_import_the_daily_open_epg_feed(self):
        prepare = step("Prepare Open-EPG cache day (Madrid)")
        restore = step("Restore Open-EPG Spain daily guide")
        download = step("Download Open-EPG Spain once daily after 20:00 Madrid")
        supplement = step("Supplement guide from Open-EPG Spain (daily cached)")
        self.assertIn("github.event_name == 'push'", prepare)
        self.assertIn("github.event_name == 'push'", restore)
        self.assertIn("github.event_name == 'push'", download)
        self.assertIn("github.event_name == 'push'", supplement)
        self.assertIn("[ \"$hour\" -ge 20 ]", prepare)


    def test_open_epg_download_validation_is_bounded_before_parsing(self):
        download = step("Download Open-EPG Spain once daily after 20:00 Madrid")
        self.assertIn("--max-filesize 31457280", download)
        self.assertIn("MAX_COMPRESSED_BYTES = 30 * 1024 * 1024", download)
        self.assertIn("MAX_XML_BYTES = 100 * 1024 * 1024", download)
        self.assertIn("stream.read(MAX_XML_BYTES + 1)", download)
        self.assertIn("root = ET.fromstring(payload)", download)
        self.assertNotIn("ET.parse(stream)", download)

    def test_free_epg_download_validation_is_bounded_before_parsing(self):
        download = step("Download FreeEPG Spain once daily")
        self.assertIn("--max-filesize 31457280", download)
        self.assertIn("MAX_COMPRESSED_BYTES = 30 * 1024 * 1024", download)
        self.assertIn("MAX_XML_BYTES = 100 * 1024 * 1024", download)
        self.assertIn("stream.read(MAX_XML_BYTES + 1)", download)
        self.assertIn("root = ET.fromstring(payload)", download)


    def test_open_epg_cache_is_saved_only_after_successful_import(self):
        cache = step("Cache the validated Open-EPG Spain guide for this Madrid day")
        supplement = step("Supplement guide from Open-EPG Spain (daily cached)")
        self.assertIn("steps.supplement_open_epg.outcome == 'success'", cache)
        self.assertLess(TEXT.index(supplement), TEXT.index(cache))


    def test_free_epg_cache_is_saved_only_after_successful_import(self):
        cache = step("Cache validated FreeEPG Spain guide for this Madrid day")
        supplement = step("Supplement guide from FreeEPG Spain (daily cached)")
        self.assertIn("steps.supplement_free_epg.outcome == 'success'", cache)
        self.assertLess(TEXT.index(supplement), TEXT.index(cache))

    def test_supplementary_sources_are_isolated_from_publication_failures(self):
        for name in (
            "Supplement guide from Orange TV sports EPG",
            "Supplement guide from Movistar Plus sports XMLTV",
            "Supplement guide from official Movistar OTT EPG API",
            "Supplement guide from secondary XMLTV provider",
            "Supplement guide from FreeEPG Spain (daily cached)",
            "Supplement guide from Open-EPG Spain (daily cached)",
        ):
            self.assertIn("continue-on-error: true", step(name))


if __name__ == "__main__":
    unittest.main()
