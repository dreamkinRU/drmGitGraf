import unittest
from drmgitgraf.cross_language import inspect_ipc
from drmgitgraf.manifest_graph import blob_sha

HEAD = "a" * 40


def snapshot(ts="invoke('load_model')", rs="#[tauri::command]\nfn load_model() {}\nfn main() { tauri::Builder::default().invoke_handler(tauri::generate_handler![load_model]); }"):
    return {"source_sha": HEAD, "files": {
        "apps/desktop/src/App.ts": {"content": ts, "blob_sha": blob_sha(ts)},
        "apps/desktop/src-tauri/src/lib.rs": {"content": rs, "blob_sha": blob_sha(rs)}}}


class CrossLanguageTests(unittest.TestCase):
    def test_registered_ipc_is_only_advisory(self):
        result = inspect_ipc(snapshot(), HEAD)
        self.assertIn(("apps/desktop/src/App.ts", "load_model"), result.matched)
        self.assertTrue(result.modeled_only)
        self.assertTrue(result.blockers)

    def test_missing_handler_blocks(self):
        result = inspect_ipc(snapshot(rs="#[tauri::command]\nfn load_model() {}"), HEAD)
        self.assertTrue(any("unregistered" in b for b in result.blockers))

    def test_missing_definition_blocks(self):
        result = inspect_ipc(snapshot(rs="fn main() { tauri::generate_handler![load_model]; }"), HEAD)
        self.assertTrue(any("definition not observed" in b for b in result.blockers))

    def test_dynamic_call_blocks(self):
        result = inspect_ipc(snapshot(ts="invoke(commandName)"), HEAD)
        self.assertTrue(any("dynamic or unparsed" in b for b in result.blockers))

    def test_tampered_content_and_stale_head_fail(self):
        item = snapshot()
        item["files"]["apps/desktop/src/App.ts"]["content"] += " "
        with self.assertRaises(ValueError):
            inspect_ipc(item, HEAD)
        with self.assertRaises(ValueError):
            inspect_ipc(snapshot(), "b" * 40)

    def test_missing_language_blocks(self):
        item = snapshot()
        del item["files"]["apps/desktop/src/App.ts"]
        self.assertTrue(any("not both observed" in b for b in inspect_ipc(item, HEAD).blockers))
