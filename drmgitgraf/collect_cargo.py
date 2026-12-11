"""Read-only isolated checkout collector. Host must independently attest job logs."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import zlib
from .resolution_evidence import _ROOTS, metadata_digest

def collect(root, workspace, head, tree):
    root = Path(root).resolve()
    if workspace not in _ROOTS:
        raise ValueError("unknown workspace")
    def run(argv, cwd=root):
        return subprocess.check_output(argv, cwd=cwd, text=True).strip()
    if run(["git","rev-parse","HEAD"]) != head or run(["git","rev-parse","HEAD^{tree}"]) != tree:
        raise ValueError("checkout identity mismatch")
    cwd = (root / workspace).resolve()
    if not cwd.is_relative_to(root):
        raise ValueError("workspace escapes checkout")
    command = ["cargo","metadata","--locked","--format-version","1"]
    raw = json.loads(run(command,cwd))
    return {"source_sha":head,"tree_sha":tree,"workspace":workspace,
            "run_id":int(os.environ["GITHUB_RUN_ID"]),
            "cargo_version":run(["cargo","--version"]),
            "rustc_version":run(["rustc","--version"]),
            "runner_os":os.environ["RUNNER_OS"],"command":command,
            "metadata_sha256":metadata_digest(raw),"metadata":raw}

def main():
    payload = collect(*sys.argv[1:])
    encoded = base64.b64encode(zlib.compress(json.dumps(payload).encode())).decode()
    chunks = [encoded[i:i+3000] for i in range(0,len(encoded),3000)]
    for i,chunk in enumerate(chunks):
        print(f"CARGO_EVIDENCE_V1 {i+1}/{len(chunks)} {chunk}")

if __name__ == "__main__":
    main()
