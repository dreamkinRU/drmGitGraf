"""Synthetic negative tests for a host-observed seven-platform evidence API."""
import unittest
from copy import deepcopy
from types import SimpleNamespace
from drmgitgraf.platform_ci_evidence import (
    verify_platform, PINNED_STUDIO_SHA, PINNED_STUDIO_TREE,
    STUDIO_GATES, BROWSER_WORKFLOW_ID, BROWSER_WORKFLOW_PATH,
    BROWSER_ARTIFACT_NAME,
)
from drmgitgraf.preflight import WORKFLOWS
from drmgitgraf.technical_readiness import assess_observed

COLLECTOR = "a"*40
TREE = "b"*40


def fixture():
    studio=dict(sha=PINNED_STUDIO_SHA,tree=dict(sha=PINNED_STUDIO_TREE))
    observed={}
    for i,(name,(wid,path,jobs)) in enumerate(STUDIO_GATES.items(),1):
        run=dict(id=i,head_sha=PINNED_STUDIO_SHA,workflow_id=wid,path=path,
                 run_attempt=1,status="completed",conclusion="success")
        parts=[dict(id=i*10+j,run_id=i,head_sha=PINNED_STUDIO_SHA,
                    name=job,status="completed",conclusion="success")
               for j,job in enumerate(jobs,1)]
        observed[name]=dict(run=run,jobs=parts)
    browser_run=dict(id=70,head_sha=COLLECTOR,workflow_id=BROWSER_WORKFLOW_ID,
                     path=BROWSER_WORKFLOW_PATH,run_attempt=1,
                     status="completed",conclusion="success")
    browser=dict(
        run=browser_run,
        job=dict(id=71,run_id=70,head_sha=COLLECTOR,name="browser",
                 status="completed",conclusion="success"),
        collector_commit=dict(sha=COLLECTOR,tree=dict(sha=TREE)),
        artifact=dict(id=72,name=BROWSER_ARTIFACT_NAME,expired=False,
                      workflow_run=dict(id=70,head_sha=COLLECTOR)),
        log="\n".join((
            "2026-12-12T00:00:00Z COLLECTOR_SOURCE_VERIFIED "+COLLECTOR+" "+TREE,
            "2026-12-12T00:00:00Z BROWSER_SOURCE_VERIFIED "+PINNED_STUDIO_SHA+" "+PINNED_STUDIO_TREE,
            "2026-12-12T00:00:01Z BROWSER_FIXTURE_PASS desktop-browser.py",
            "2026-12-12T00:00:02Z BROWSER_FIXTURE_PASS render-monitor-browser.py",
            "2026-12-12T00:00:03Z BROWSER_CHROMIUM_PASS 2 fixtures; mocked desktop Tauri IPC; native runtime unverified",
        )),
    )
    return studio,dict(studio_runs=observed,browser=browser)


class PlatformEvidenceTests(unittest.TestCase):
    def test_exact_seven_gates_accepted_without_native_ipc_claim(self):
        studio,evidence=fixture()
        result=verify_platform(studio,evidence)
        self.assertTrue(result.passed,result.blockers)
        self.assertEqual(result.accepted,WORKFLOWS)
        self.assertEqual(result.browser_collector_head,COLLECTOR)

    def test_model_only_or_missing_browser_fails_closed(self):
        studio,evidence=fixture()
        self.assertFalse(verify_platform(studio).passed)
        evidence.pop("browser")
        result=verify_platform(studio,evidence)
        self.assertFalse(result.passed)
        self.assertNotIn("Browser",result.accepted)

    def test_studio_run_job_or_source_tampering_is_rejected(self):
        studio,evidence=fixture()
        for change in (
            lambda x: x["studio_runs"]["Core"]["run"].update(head_sha=COLLECTOR),
            lambda x: x["studio_runs"]["Core"]["run"].update(workflow_id=0),
            lambda x: x["studio_runs"]["Telemetry"]["jobs"].pop(),
            lambda x: x["studio_runs"]["Smoke"]["jobs"][0].update(run_id=999),
        ):
            altered=deepcopy(evidence)
            change(altered)
            self.assertFalse(verify_platform(studio,altered).passed)
        wrong=deepcopy(studio)
        wrong["tree"]["sha"]=TREE
        self.assertFalse(verify_platform(wrong,evidence).passed)

    def test_browser_head_marker_artifact_and_mock_label_are_required(self):
        studio,evidence=fixture()
        for change in (
            lambda x: x["browser"]["run"].update(head_sha=PINNED_STUDIO_SHA),
            lambda x: x["browser"]["artifact"].update(expired=True),
            lambda x: x["browser"]["artifact"]["workflow_run"].update(id=999),
            lambda x: x["browser"].update(log="BROWSER_FIXTURE_PASS desktop-browser.py"),
            lambda x: x["browser"].update(log=x["browser"]["log"].replace(
                "mocked desktop Tauri IPC; native runtime unverified","native runtime verified")),
        ):
            altered=deepcopy(evidence)
            change(altered)
            self.assertFalse(verify_platform(studio,altered).passed)

    def test_historical_browser_not_promoted_to_current_collector(self):
        studio,evidence=fixture()
        current=dict(sha="e"*40,tree=dict(sha="f"*40))
        target=SimpleNamespace(blockers=(),ready_for_host_review=True)
        status=assess_observed(target,(),current,studio,platform_evidence=evidence)
        self.assertEqual(status.studio_ci_state,"passed")
        self.assertIn("Browser evidence not bound to current collector HEAD",status.blockers)
        self.assertFalse(status.technically_ready)
        self.assertFalse(status.release_authorized)

    def test_browser_collector_marker_tampering_is_rejected(self):
        studio,evidence=fixture()
        evidence["browser"]["log"]=evidence["browser"]["log"].replace(
            "COLLECTOR_SOURCE_VERIFIED "+COLLECTOR+" "+TREE,
            "COLLECTOR_SOURCE_VERIFIED "+COLLECTOR+" "+("f"*40))
        self.assertFalse(verify_platform(studio,evidence).passed)

    def test_integrated_status_keeps_cancellation_and_release_blockers(self):
        studio,evidence=fixture()
        collector=dict(sha=COLLECTOR,tree=dict(sha=TREE))
        target=SimpleNamespace(blockers=(),ready_for_host_review=True)
        status=assess_observed(target,(),collector,studio,platform_evidence=evidence)
        self.assertEqual(status.studio_ci_state,"passed")
        self.assertFalse(status.technically_ready)
        self.assertFalse(status.release_authorized)
        self.assertIn("IPC cancellation command absent in pinned Studio",status.blockers)
        self.assertIn("IPC runtime evidence incomplete",status.blockers)
