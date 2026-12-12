"""Pinned Studio cancellation surfaces: incomplete is not a worker-stop PASS."""
import unittest
from drmgitgraf.cancellation_inventory import analyze

DTO="pub enum Command { Generate(GenerateParams), ReadHistory(ReadHistoryParams), }"
POLICY="pub enum Action { Generate, ReadHistory, }"
COMPOSITION="pub fn submit(&mut self, req: OperationRequest) -> Result<(), E> { todo!() }"
TAURI='''#[tauri::command]
async fn read_status() {}
#[tauri::command]
async fn read_history() {}
.invoke_handler(tauri::generate_handler![read_status,read_history])'''
CAPABILITY='{"permissions":["allow-read-status","allow-read-history"]}'
WORKER="pub fn request_stop(&mut self, id: WorkerId) { return WorkerEvent::SendCancel(id); }"

def fixture():
    return {
        "crates/drm-contracts/src/dto.rs": DTO,
        "crates/drm-policy/src/lib.rs": POLICY,
        "crates/drm-composition/src/lib.rs": COMPOSITION,
        "apps/desktop/src-tauri/src/main.rs": TAURI,
        "apps/desktop/src-tauri/capabilities/diagnostics.json": CAPABILITY,
        "crates/drm-runtime/src/worker.rs": WORKER,
    }

class CancellationInventoryTests(unittest.TestCase):
    def test_worker_stop_is_not_user_cancellation(self):
        found=analyze(fixture(),source_verified=True)
        self.assertTrue(found.worker_stop_present)
        self.assertFalse(found.end_to_end)
        self.assertEqual(len(found.blockers),5)

    def test_missing_source_and_unverified_checkout_are_blocked(self):
        source=fixture()
        self.assertFalse(analyze(source).end_to_end)
        source.pop("apps/desktop/src-tauri/src/main.rs")
        with self.assertRaises(ValueError):
            analyze(source,source_verified=True)

    def test_a_pretend_cancel_marker_in_comments_does_not_authorize(self):
        source=fixture()
        source["apps/desktop/src-tauri/src/main.rs"] += "\n// cancellation supported via WorkerEvent::SendCancel\n"
        source["crates/drm-contracts/src/dto.rs"] += "\n// CancelGeneration(Params)\n"
        self.assertFalse(analyze(source,source_verified=True).end_to_end)
