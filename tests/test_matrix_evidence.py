import unittest
from unittest.mock import patch
from types import SimpleNamespace
from drmgitgraf.resolution_evidence import verify_matrix, _ROOTS

class MatrixTests(unittest.TestCase):
    def test_matrix_requires_independent_tree_and_all_roots(self):
        head = 'a'*40
        commit = {'sha': head, 'tree': {'sha': 'b'*40}}
        entries = [{'job_id': i+1, 'workspace': root} for i,root in enumerate(_ROOTS)]
        jobs = {i+1: {'job_id': i+1} for i in range(len(entries))}
        def verify(item, sha, tree, job):
            self.assertEqual((sha,tree,job), (head,'b'*40,jobs[item['job_id']]))
            return SimpleNamespace(workspace=item['workspace'])
        with patch('drmgitgraf.resolution_evidence.verify_full_metadata', side_effect=verify):
            self.assertEqual(len(verify_matrix(entries,head,commit,jobs)),4)
            for bad in (entries[:-1], entries+[entries[0]]):
                with self.assertRaises(ValueError):
                    verify_matrix(bad,head,commit,jobs)
            with self.assertRaises(ValueError):
                verify_matrix(entries,head,{'sha':'c'*40,'tree':commit['tree']},jobs)
