import base64
import json
import unittest
import zlib
from drmgitgraf.evidence_decode import decode_job
from drmgitgraf.resolution_evidence import metadata_digest

class DecodeTests(unittest.TestCase):
    def test_complete_and_incomplete_capture(self):
        head,tree,collector = 'a'*40,'b'*40,'c'*40
        raw = {'source_sha':head,'tree_sha':tree,'run_id':1,'workspace':'','metadata':{}}
        raw['metadata_sha256'] = metadata_digest(raw['metadata'])
        encoded = base64.b64encode(zlib.compress(json.dumps(raw).encode())).decode()
        log = 'CARGO_EVIDENCE_V1 1/1 '+encoded
        job = dict(id=2,run_id=1,status='completed',conclusion='success')
        run = dict(id=1,head_sha=collector)
        commit = dict(sha=head,tree=dict(sha=tree))
        p,a = decode_job(log,job,run,commit,collector,'')
        self.assertEqual(p['job_id'],2)
        self.assertEqual(a['metadata_sha256'],raw['metadata_sha256'])
        for bad in ('',log+'\n'+log,log.replace('1/1','1/2')):
            with self.assertRaises(ValueError):
                decode_job(bad,job,run,commit,collector,'')
        with self.assertRaises(ValueError):
            decode_job(log,job,run,commit,'d'*40,'')
