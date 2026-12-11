import { invoke } from "@tauri-apps/api/core";
import { getCurrentWindow } from "@tauri-apps/api/window";
function check(ok: boolean, label: string) { if (!ok) throw Error(label); }
async function reject(args: Record<string, unknown>, expected?: string) {
  let failed = false;
  try { await invoke("read_history", args); }
  catch (e) { failed = true; if (expected) check(String(e).includes(expected), "wrong error"); }
  check(failed, "unexpected success");
}
async function run() {
  const s = await invoke<Record<string, unknown>>("read_status");
  check(s.state === "ready" && s.modelRequired === false && s.inferenceAvailable === false, "status");
  const h = await invoke<Record<string, unknown>>("read_hardware");
  check(typeof h.architecture === "string" && ["cpu","logicalCpus","ramTotalBytes","ramAvailableBytes","gpus","os"].every(k => k in h), "hardware");
  await reject({sessionId:"",limit:10,after:null}, "invalid history request");
  await reject({sessionId:"probe-missing",limit:0,after:null}, "invalid history request");
  await reject({sessionId:"probe-missing",limit:10,after:null});
  await reject({sessionId:"probe-missing",limit:"bad",after:null});
  await getCurrentWindow().setTitle("DRM_IPC_PROBE_PASS");
}
void run().catch(async e => { document.body.textContent=String(e); await getCurrentWindow().setTitle("DRM_IPC_PROBE_FAIL"); });
