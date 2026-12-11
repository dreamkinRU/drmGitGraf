import unittest
from drmgitgraf.dependency_graph import Change, clean_path, paths_overlap, plan_rollup
from drmgitgraf.affected import Package, affected_packages
from drmgitgraf.preflight import plan_preflight, required_workflows
from drmgitgraf.flow import Evidence, Signal, next_step, forecast_requests


class SafetyRegressions(unittest.TestCase):
    def test_ancestor_and_descendant_cannot_share_wave(self):
        plan = plan_rollup((Change('a', ('src',)), Change('b', ('src/main.rs',))))
        self.assertEqual(len(plan.waves), 2)
        self.assertTrue(plan.requires_review)
        self.assertEqual(plan.shared_paths, (('a', 'b', 'src'),))

    def test_windows_case_alias_conflicts(self):
        plan = plan_rollup((Change('a', ('SRC/Main.rs',)), Change('b', ('src/main.rs',))))
        self.assertTrue(plan.requires_review)

    def test_cross_platform_path_validation(self):
        for path in ('a\0b', 'a\nb', 'a\tb', 'a\x7fb', 'a/CON', 'NUL.txt', 'src/bad.', 'src/bad ',
                     'a:b', 'a*b', 'a\\b', '/tmp/z', '../z', 'a//b', 'a/./b', '\ud800'):
            with self.subTest(path=repr(path)), self.assertRaises(ValueError):
                clean_path(path)

    def test_conflicting_paths_inside_change_are_invalid(self):
        with self.assertRaises(ValueError):
            Change('a', ('src', 'src/lib.rs'))
        with self.assertRaises(ValueError):
            Change('a', ('src/A.rs', 'src/a.rs'))

    def test_disjoint_prefixes_not_conflict(self):
        self.assertFalse(paths_overlap('src/foo', 'src/foobar'))

    def test_nested_packages_expand_scope(self):
        graph = (Package('parent', 'crates/core'), Package('child', 'crates/core/nested'))
        out = affected_packages(graph, ('crates/core/nested/src/lib.rs',))
        self.assertTrue(out.conservative)
        self.assertEqual(out.packages, ('child', 'parent'))

    def test_parent_directory_change_impacts_child_or_expands(self):
        graph = (Package('base', 'crates/base'), Package('app', 'crates/app', ('base',)))
        out = affected_packages(graph, ('crates/base',))
        self.assertEqual(out.packages, ('app', 'base'))

    def test_native_workspace(self):
        p = plan_preflight(('tools/llama-native/src/lib.rs',), frozenset({'cargo'}))
        self.assertEqual({cmd.cwd for cmd in p.commands}, {'tools/llama-native'})
        self.assertIn('Native', p.required_ci)

    def test_sandbox_workspace(self):
        p = plan_preflight(('tools/sandbox-compat/src/main.rs',), frozenset({'cargo'}))
        self.assertEqual({cmd.cwd for cmd in p.commands}, {'tools/sandbox-compat'})

    def test_tauri_workspace(self):
        p = plan_preflight(('apps/desktop/src-tauri/src/main.rs',), frozenset({'cargo', 'npm'}))
        self.assertIn('apps/desktop/src-tauri', {cmd.cwd for cmd in p.commands})
        self.assertIn('apps/desktop', {cmd.cwd for cmd in p.commands})

    def test_multiple_workspaces(self):
        p = plan_preflight(('crates/drm-llm/src/lib.rs', 'tools/llama-native/src/lib.rs'), frozenset({'cargo'}))
        self.assertEqual({cmd.cwd for cmd in p.commands}, {'.', 'tools/llama-native'})

    def test_missing_cargo_fails_closed(self):
        p = plan_preflight(('tools/llama-native/src/lib.rs',), frozenset())
        self.assertFalse(p.commands)
        self.assertIn('cargo missing: Rust checks not executed', p.blocked)

    def test_unknown_rust_workspace_does_not_silently_run_root(self):
        p = plan_preflight(('unrecognized/native/lib.rs',), frozenset({'cargo'}))
        self.assertTrue(p.blocked)
        self.assertEqual(p.required_ci, required_workflows(('unrecognized/native/lib.rs',)))
        self.assertEqual(len(p.required_ci), 7)

    def test_cancelled_and_pending_is_interrupted(self):
        evidence = Evidence('abc', 'abc', ('pending', 'cancelled'))
        self.assertEqual(evidence.classify(), Signal.INTERRUPTED)
        self.assertEqual(next_step(evidence).action.value, 'diagnose_unresolved_state')

    def test_failure_dominates_cancelled(self):
        self.assertEqual(Evidence('a', 'a', ('cancelled', 'failure')).classify(), Signal.FAILED)

    def test_head_mismatch_dominates_other_states(self):
        self.assertEqual(Evidence('a', 'b', ('failure', 'cancelled')).classify(), Signal.HEAD_CHANGED)

    def test_timeout_interrupted(self):
        self.assertEqual(Evidence('a', 'a', ('timed_out',)).classify(), Signal.INTERRUPTED)

    def test_skipped_does_not_mean_success(self):
        self.assertEqual(Evidence('a', 'a', ('success', 'skipped')).classify(), Signal.UNKNOWN)

    def test_forecast_does_not_execute(self):
        lines = forecast_requests(4)
        self.assertEqual(len(lines), 4)
        self.assertEqual(lines[-1], 'preview conditional target state at depth 4')

    def test_unverified_dependency_graph_expands_scope(self):
        graph = (Package('a', 'crates/a', ('missing',)), Package('b', 'crates/b'))
        self.assertEqual(len(affected_packages(graph, ('crates/a/src/lib.rs',)).packages), 2)


if __name__ == '__main__':
    unittest.main()
