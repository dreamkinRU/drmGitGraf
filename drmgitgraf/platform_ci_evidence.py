"""Verify independent 6 Studio + 1 Browser target gate evidence, not cancellation."""
from dataclasses import dataclass
import re
from .preflight import WORKFLOWS

PINNED_STUDIO_SHA = "9f31b7dfeb7f3226071e128a2d66d6c07613eaef"
PINNED_STUDIO_TREE = "cb7b2e1839fe4da70583a75af17514a66ef3f738"

STUDIO_GATES = {
    "Core": (446306503, ".github/workflows/core-candidate.yml", ("Core / Windows",)),
    "Desktop": (446371515, ".github/workflows/desktop-candidate.yml", ("desktop",)),
    "Native": (446396933, ".github/workflows/llama-native.yml", ("native",)),
    "Vulkan": (446427159, ".github/workflows/vulkan-candidate.yml", ("link",)),
    "Telemetry": (447353115, ".github/workflows/engineering-telemetry.yml",
                  ("test (ubuntu-latest)", "test (windows-latest)")),
    "Smoke": (447504076, ".github/workflows/engineering-main-smoke.yml",
              ("smoke (ubuntu-latest)", "smoke (windows-latest)")),
}
BROWSER_WORKFLOW_ID = 450515696
BROWSER_WORKFLOW_PATH = ".github/workflows/ipc-browser.yml"
BROWSER_ARTIFACT_NAME = "isolated-studio-chromium-evidence"

@dataclass(frozen=True)
class PlatformCI:
    accepted: tuple = ()
    blockers: tuple = ()
    browser_collector_head: str = ""

    @property
    def passed(self):
        return not self.blockers and tuple(self.accepted) == WORKFLOWS


def _positive_id(value):
    return type(value) is int and value > 0


def _run_is_valid(run, head, workflow_id, path):
    return (
        isinstance(run, dict) and _positive_id(run.get("id"))
        and run.get("head_sha") == head
        and run.get("workflow_id") == workflow_id
        and run.get("path") == path
        and _positive_id(run.get("run_attempt"))
        and run.get("status") == "completed" and run.get("conclusion") == "success"
    )


def _jobs_are_valid(jobs, run, head, names):
    if not isinstance(jobs, (tuple, list)) or len(jobs) != len(names):
        return False
    if not all(isinstance(job, dict) for job in jobs):
        return False
    return (
        {job.get("name") for job in jobs} == set(names)
        and all(
            _positive_id(job.get("id")) and job.get("run_id") == run["id"]
            and job.get("head_sha") == head and job.get("status") == "completed"
            and job.get("conclusion") == "success"
            for job in jobs
        )
        and len({job["id"] for job in jobs}) == len(jobs)
    )


def _browser_ok(record):
    if not isinstance(record, dict):
        return False
    run, job = record.get("run"), record.get("job")
    collector = record.get("collector_commit")
    artifact = record.get("artifact")
    log = record.get("log")
    if not isinstance(collector, dict) or not isinstance(collector.get("tree"), dict):
        return False
    head = collector.get("sha")
    if not isinstance(head, str) or not re.fullmatch(r"[a-f0-9]{40}", head):
        return False
    if not isinstance(collector["tree"].get("sha"), str) or not re.fullmatch(
        r"[a-f0-9]{40}", collector["tree"]["sha"]
    ):
        return False
    if not _run_is_valid(run, head, BROWSER_WORKFLOW_ID, BROWSER_WORKFLOW_PATH):
        return False
    if not _jobs_are_valid([job], run, head, ("browser",)):
        return False
    if not isinstance(artifact, dict) or not _positive_id(artifact.get("id")):
        return False
    if artifact.get("name") != BROWSER_ARTIFACT_NAME or artifact.get("expired") is not False:
        return False
    linked = artifact.get("workflow_run")
    if not isinstance(linked, dict) or linked.get("id") != run["id"] or linked.get("head_sha") != head:
        return False
    if not isinstance(log, str):
        return False
    output = [re.sub(r"^\S+Z ", "", line).strip() for line in log.splitlines()]
    required = (
        "COLLECTOR_SOURCE_VERIFIED " + head + " " + collector["tree"]["sha"],
        "BROWSER_SOURCE_VERIFIED " + PINNED_STUDIO_SHA + " " + PINNED_STUDIO_TREE,
        "BROWSER_FIXTURE_PASS desktop-browser.py",
        "BROWSER_FIXTURE_PASS render-monitor-browser.py",
        "BROWSER_CHROMIUM_PASS 2 fixtures; mocked desktop Tauri IPC; native runtime unverified",
    )
    return all(line in output for line in required)


def verify_platform(studio_commit, evidence=None):
    """Host supplies independently fetched run/job/log/artifact and Git objects.

    The Browser collector SHA is historical, not promoted to current GitGraf
    HEAD. A passing Browser fixture never establishes native Tauri IPC.
    """
    if not isinstance(evidence, dict):
        return PlatformCI((), ("seven target platform CI gates not independently verified",))
    if (not isinstance(studio_commit, dict)
            or studio_commit.get("sha") != PINNED_STUDIO_SHA
            or not isinstance(studio_commit.get("tree"), dict)
            or studio_commit["tree"].get("sha") != PINNED_STUDIO_TREE):
        return PlatformCI((), ("pinned Studio commit/tree mismatch",))
    candidates = evidence.get("studio_runs")
    if not isinstance(candidates, dict):
        candidates = {}
    verified = set()
    blockers = []
    for name, (wid, path, names) in STUDIO_GATES.items():
        record = candidates.get(name)
        run = record.get("run") if isinstance(record, dict) else None
        jobs = record.get("jobs") if isinstance(record, dict) else None
        if _run_is_valid(run, PINNED_STUDIO_SHA, wid, path) and _jobs_are_valid(
            jobs, run, PINNED_STUDIO_SHA, names
        ):
            verified.add(name)
        else:
            blockers.append(name + " GitHub run/job evidence missing or invalid")
    browser = evidence.get("browser")
    if _browser_ok(browser):
        verified.add("Browser")
    else:
        blockers.append("Browser original Chromium run/job/log/artifact evidence missing or invalid")
    if set(WORKFLOWS) != set(STUDIO_GATES) | {"Browser"}:
        blockers.append("required target CI configuration mismatch")
    collector = browser.get("collector_commit", {}) if isinstance(browser, dict) else {}
    return PlatformCI(
        tuple(name for name in WORKFLOWS if name in verified),
        tuple(sorted(blockers)),
        collector.get("sha", "") if "Browser" in verified else "",
    )
