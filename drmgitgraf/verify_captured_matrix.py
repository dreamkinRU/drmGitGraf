"""Read authenticated GitHub API observations, never write repository state."""
import json
from pathlib import Path
import os
import subprocess
from .evidence_decode import decode_matrix
from .resolution_evidence import _ROOTS

def main():
    def api(path, raw=False):
        result = subprocess.check_output(["gh","api",path],text=True)
        return result if raw else json.loads(result)
    repo = os.environ["GITHUB_REPOSITORY"]
    run_id = int(os.environ["GITHUB_RUN_ID"])
    head = os.environ["GITHUB_SHA"]
    source = api("repos/dreamkinRU/drmLLMstudio/git/commits/9f31b7dfeb7f3226071e128a2d66d6c07613eaef")
    run = api(f"repos/{repo}/actions/runs/{run_id}")
    jobs = api(f"repos/{repo}/actions/runs/{run_id}/attempts/{run['run_attempt']}/jobs?per_page=100")
    captures = []
    for index, workspace in enumerate(_ROOTS):
        name = f"metadata ({workspace})" if workspace else "metadata"
        matches = [j for j in jobs["jobs"] if j["name"] == name]
        if len(matches) != 1:
            raise ValueError("missing or duplicate matrix job")
        job = matches[0]
        log = Path(f"captures/cargo-{index}/cargo-evidence.txt").read_text()
        captures.append((log,job,run,workspace))
    for result in decode_matrix(captures,source,head):
        print("VERIFIED_CARGO",json.dumps(dict(workspace=result.workspace,source_sha=result.source_sha,
              tree_sha=result.tree_sha,run_id=result.run_id,job_id=result.job_id,
              metadata_sha256=result.metadata_sha256),sort_keys=True))

if __name__ == "__main__":
    main()
