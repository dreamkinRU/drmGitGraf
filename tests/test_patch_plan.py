import unittest
from drmgitgraf.dependency_graph import Change
from drmgitgraf.manifest_graph import blob_sha
from drmgitgraf.patch_plan import Edit, plan_patch

HEAD = 'a' * 40
PRIOR = blob_sha('prior content\n')


class PatchTests(unittest.TestCase):
    def candidate(self, changes=None, edits=None, files=None, *, head=HEAD):
        changes = changes if changes is not None else (Change('a', ('src/a.py',)),)
        edits = edits if edits is not None else (Edit('a', 'src/a.py', PRIOR, 'new content\n'),)
        files = files if files is not None else {'src/a.py': PRIOR}
        return plan_patch(changes, edits, files, HEAD, head, tuple(files))

    def test_safe_candidate_still_cannot_publish(self):
        output = self.candidate()
        self.assertTrue(output.ready_for_host_review)
        self.assertFalse(output.publishable)
        self.assertEqual(output.entries[0].proposed_blob_sha, blob_sha('new content\n'))

    def test_stale_head_blocks(self):
        p = self.candidate(head='b' * 40)
        self.assertFalse(p.ready_for_host_review)
        self.assertTrue(any('HEAD mismatch' in s for s in p.blockers))

    def test_stale_blob_blocks(self):
        p = self.candidate(edits=(Edit('a', 'src/a.py', 'b' * 40, 'new'),))
        self.assertFalse(p.ready_for_host_review)
        self.assertTrue(any('blob mismatch' in s for s in p.blockers))

    def test_unexpected_path_blocks(self):
        p = self.candidate(edits=(Edit('a', 'src/malicious.py', None, 'new'),))
        self.assertFalse(p.ready_for_host_review)

    def test_overlapping_changes_block(self):
        p = self.candidate(changes=(Change('a', ('src',)), Change('b', ('src/b.py',))),
                           edits=(Edit('a', 'src/a.py', PRIOR, 'x'), Edit('b', 'src/b.py', None, 'y')))
        self.assertFalse(p.ready_for_host_review)

    def test_disjoint_new_files_can_form_one_candidate(self):
        changes = (Change('a', ('src/a.py',)), Change('b', ('src/b.py',)))
        edits = (Edit('b', 'src/b.py', None, 'B'), Edit('a', 'src/a.py', None, 'A'))
        p = self.candidate(changes=changes, edits=edits, files={})
        self.assertTrue(p.ready_for_host_review, p.blockers)
        self.assertEqual([x.path for x in p.entries], ['src/a.py', 'src/b.py'])

    def test_file_directory_collision_blocks(self):
        p = self.candidate(changes=(Change('a', ('src',)),),
                           edits=(Edit('a', 'src', None, 'file replaces directory'),),
                           files={'src/a.py': PRIOR})
        self.assertFalse(p.ready_for_host_review)
        self.assertTrue(any('collision' in s for s in p.blockers))

    def test_unverified_tree_scope_blocks(self):
        p = plan_patch((Change('a', ('src/a.py',)),), (Edit('a', 'src/a.py', PRIOR, 'A'),),
                       {'src/a.py': PRIOR}, HEAD, HEAD, ('src/a.py','src/b.py'))
        self.assertFalse(p.ready_for_host_review)

    def test_unknown_dependency_blocks(self):
        p = self.candidate(changes=(Change('a', ('src/a.py',), unknowns=('not verified',)),))
        self.assertFalse(p.ready_for_host_review)

if __name__ == '__main__':
    unittest.main()
