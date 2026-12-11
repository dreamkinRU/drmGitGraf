import unittest
from drmgitgraf.resolution_evidence import metadata_digest, verify_full_metadata

HEAD = "a" * 40
TREE = "b" * 40


def sample():
    metadata = {"version": 1, "packages": [{"id": "p"}],
                "resolve": {"nodes": [{"id": "p", "features": [], "deps": []}]}}
    evidence = {"kind": "ACTUAL_CARGO_METADATA_RESOLVED_FROM_GITHUB_CI",
                "source_sha": HEAD, "tree_sha": TREE, "workspace": "",
                "run_id": 25, "job_id": 26, "runner_os": "Linux",
                "cargo_version": "cargo 1.90.0", "rustc_version": "rustc 1.90.0",
                "command": ["cargo", "metadata", "--locked", "--format-version", "1"],
                "metadata": metadata, "metadata_sha256": metadata_digest(metadata)}
    job = {"run_id": 25, "job_id": 26, "head_sha": HEAD,
           "conclusion": "success", "metadata_sha256": evidence["metadata_sha256"]}
    return evidence, job


class ResolverEvidenceTests(unittest.TestCase):
    def test_exact_host_attestation(self):
        evidence, job = sample()
        result = verify_full_metadata(evidence, HEAD, TREE, job)
        self.assertEqual(result.resolution.features, (("p", ()),))
        self.assertEqual(result.source_sha, HEAD)

    def test_never_trust_bare_resolver_or_claimed_flag(self):
        evidence, job = sample()
        with self.assertRaises(ValueError):
            verify_full_metadata(evidence["metadata"], HEAD, TREE, job)
        evidence["host_verified"] = True
        with self.assertRaises(ValueError):
            verify_full_metadata(evidence, HEAD, TREE, None)

    def test_stale_tree_or_head_rejected(self):
        evidence, job = sample()
        for head, tree in (("c" * 40, TREE), (HEAD, "c" * 40)):
            with self.subTest(head=head, tree=tree), self.assertRaises(ValueError):
                verify_full_metadata(evidence, head, tree, job)

    def test_changed_payload_or_job_digest_rejected(self):
        evidence, job = sample()
        evidence["metadata"]["packages"][0]["id"] = "altered"
        with self.assertRaises(ValueError):
            verify_full_metadata(evidence, HEAD, TREE, job)
        evidence, job = sample()
        job["metadata_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            verify_full_metadata(evidence, HEAD, TREE, job)

    def test_partial_or_failed_run_rejected(self):
        evidence, job = sample()
        evidence["command"].append("--no-deps")
        with self.assertRaises(ValueError):
            verify_full_metadata(evidence, HEAD, TREE, job)
        evidence, job = sample()
        job["conclusion"] = "failure"
        with self.assertRaises(ValueError):
            verify_full_metadata(evidence, HEAD, TREE, job)

    def test_non_numeric_ids_and_missing_toolchain_rejected(self):
        for key, value in (("run_id", True), ("job_id", "26"),
                           ("cargo_version", ""), ("runner_os", "")):
            evidence, job = sample()
            evidence[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify_full_metadata(evidence, HEAD, TREE, job)
