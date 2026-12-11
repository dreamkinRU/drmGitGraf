import unittest
from drmgitgraf.preflight import plan_preflight, required_workflows


class PreflightTests(unittest.TestCase):
    def test_crate_impact(self):
        x = required_workflows(('crates/drm-composition/src/lib.rs',))
        self.assertIn('Core', x)
        self.assertIn('Desktop', x)
        self.assertIn('Native', x)
        self.assertIn('Telemetry', x)
        self.assertIn('Smoke', x)
        self.assertNotIn('Vulkan', x)

    def test_vulkan_lock_impacts_vulkan(self):
        self.assertIn('Vulkan', required_workflows(('tools/llama-native/Cargo.lock',)))

    def test_unknown_does_not_skip(self):
        self.assertEqual(len(required_workflows(('new-experiment/foo',))), 7)

    def test_fmt_first_and_full_ci_still_required(self):
        x = plan_preflight(('crates/drm-llm/src/pipe.rs',), frozenset({'cargo'}))
        self.assertEqual(x.commands[0].label, 'format-first')
        self.assertIn('Core', x.required_ci)
        self.assertIn('Native', x.required_ci)
        self.assertIn('workspace-typecheck', tuple(c.label for c in x.commands))

    def test_missing_toolchain_reports_blocker(self):
        x = plan_preflight(('crates/drm-llm/src/lib.rs',), frozenset())
        self.assertTrue(x.blocked)
        self.assertFalse(x.commands)

    def test_no_arbitrary_shell_commands(self):
        x = plan_preflight(('apps/desktop/src/App.tsx',), frozenset({'npm'}))
        self.assertEqual(x.commands[0].argv, ('npm', 'run', 'build'))
        self.assertEqual(x.commands[0].cwd, 'apps/desktop')

    def test_docs_no_ci(self):
        self.assertEqual(required_workflows(('docs/GRAPH.md',)), ())


if __name__ == '__main__':
    unittest.main()
