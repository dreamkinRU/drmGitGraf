import { invoke } from "@tauri-apps/api/core";
import { getCurrentWindow } from "@tauri-apps/api/window";
function check(ok: boolean, label: string) { if (!ok) throw Error(label); }
async function reject(args: Record<string, unknown>, expected?: string) {
  let failed = false;
  try { await invoke("read_history", args); }
  catch (e) { failed = true; if (expected) check(String(e).includes(expected), "wrong error"); }
  check(failed, "unexpected success");
}
let stage = "status";
async function run() {
  const s = await invoke<Record<string, unknown>>("read_status");
  check(s.state === "ready" && s.modelRequired === false && s.inferenceAvailable === false, "status");
  stage = "hardware";
  const h = await invoke<Record<string, unknown>>("read_hardware");
  check(typeof h.architecture === "string" && ["cpu","logicalCpus","ramTotalBytes","ramAvailableBytes","gpus","os"].every(k => k in h), "hardware");
  stage = "negative_history";
  await reject({sessionId:"",limit:10,after:null}, "invalid history request");
  await reject({sessionId:"probe-missing",limit:0,after:null}, "invalid history request");
  await reject({sessionId:"probe-missing",limit:10,after:null});
  await reject({sessionId:"probe-missing",limit:"bad",after:null});
  // A pre-seeded database is hosted by the ORIGINAL pinned Rust read_history command.
  stage = "positive_history";
  const entries = await invoke<Array<{generationId:string;state:string;persistedSeq:string}>>(
    "read_history", {sessionId:"probe-history-ready",limit:10,after:null});
  check(Array.isArray(entries) && entries.length===1, "history success count");
  check(entries[0].generationId==="probe-generation-1"
    && entries[0].state==="completed" && entries[0].persistedSeq==="1", "history success record");
  stage = "history_after";
  const page = await invoke<Array<{generationId:string}>>("read_history",
    {sessionId:"probe-history-ready",limit:10,after:"probe-generation-1"});
  check(Array.isArray(page) && page.length===0, "history pagination after last");
  await getCurrentWindow().setTitle("DRM_IPC_HISTORY_PASS");
}
void run().catch(async e => { document.body.textContent=String(e); await getCurrentWindow().setTitle("DRM_IPC_PROBE_FAIL_" + stage); });
