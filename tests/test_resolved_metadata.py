import unittest
from drmgitgraf.resolved_metadata import parse_resolution

class ResolutionTests(unittest.TestCase):
    def test_resolution_and_missing_node(self):
        doc = {'version':1,'packages':[{'id':'a'},{'id':'b'}],
               'resolve':{'nodes':[{'id':'a','features':['fast'],'deps':[{'pkg':'b','name':'b','dep_kinds':[{'kind':None,'target':'cfg(windows)'}]}]},
                                  {'id':'b','features':[],'deps':[]}]}}
        result = parse_resolution(doc)
        self.assertIn(('a',('fast',)), result.features)
        self.assertIn(('a','b','b',None,'cfg(windows)'), result.edges)
        doc['resolve']['nodes'].pop()
        with self.assertRaises(ValueError):
            parse_resolution(doc)
