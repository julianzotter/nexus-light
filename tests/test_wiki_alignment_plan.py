import json,tempfile,unittest,sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from wiki_alignment_plan import plan, sha, proposed
L={'layers':[{'name':'L2-md','extensions':['.md']}],'fallback':{'name':'L0-other'}}
class Tests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.p=Path(self.t.name);(self.p/'raw.md').write_bytes(b'a');self.r={'provider_file_id':'provider_A','parent_id':'parent_A','name':'original.md','mime_type':'text/markdown','provider_modified_at':'2026-11-30T00:00:00Z','raw_file':'raw.md','expected_sha256':sha(b'a'),'eligible':True,'provenance_ref':'fixture','owner':'ID03','role_id':'ID03','agent_code':'GPT','ticket_id':None}
 def tearDown(self): self.t.cleanup()
 def runp(self,rows=None,registry=b''):return plan(rows if rows is not None else [self.r],registry,L,self.p)
 def wiki(self):return dict(self.r,scope='WIKI_NEW_DERIVATIVE',naming_authority_ref='fixture',source_date='2026-11-30',wiki_version=2,content_slug='test')
 def test_pending_not_registered(self):
  o=self.runp();r=o['rows'][0];self.assertEqual(r['candidate_event']['registration_status'],'REGISTRATION_PENDING');self.assertIsNone(r['candidate_event']['registered_at']);self.assertEqual(o['release_status'],'NO_RELEASE');self.assertEqual(r['candidate_event']['artifact_id'],'gdrive:provider_A')
 def test_preserve_original(self): self.assertIsNone(self.runp()['rows'][0]['proposed_derivative_name'])
 def test_existing_id(self):self.assertIsNone(self.runp(registry=b'{"provider_file_id":"provider_A"}\n')['rows'][0]['candidate_event'])
 def test_exact_registration(self):
  b=json.dumps({'provider_file_id':'provider_A','version':self.r['provider_modified_at'],'content_sha256':sha(b'a'),'registration_status':'REGISTERED'}).encode();self.assertEqual(self.runp(registry=b)['rows'][0]['registry_status'],'EXISTING_EXACT')
 def test_native(self):self.assertIsNone(self.runp([dict(self.r,mime_type='application/vnd.google-apps.document')])['rows'][0]['candidate_event'])
 def test_hash_conflict(self):
  with self.assertRaisesRegex(ValueError,'RAW_HASH_MISMATCH'):self.runp([dict(self.r,expected_sha256='wrong')])
 def test_duplicate_id(self):
  with self.assertRaisesRegex(ValueError,'DUPLICATE_PROVIDER_ID'):self.runp([self.r,self.r])
 def test_path_escape(self):
  with self.assertRaisesRegex(ValueError,'UNSAFE_RAW_PATH'):self.runp([dict(self.r,raw_file='../raw.md')])
 def test_wiki_derivative(self):self.assertEqual(proposed(self.wiki())[0],'26_11_30_GPT_test_v2_NR.md')
 def test_missing_version(self):self.assertIsNone(proposed(dict(self.wiki(),wiki_version=None))[0])
 def test_invalid_date(self):self.assertIsNone(proposed(dict(self.wiki(),source_date='2026-02-30'))[0])
 def test_human_only(self):self.assertIsNone(proposed(dict(self.wiki(),wiki_status='VRF'))[0])
 def test_collision(self):
  rows=[self.wiki(),dict(self.wiki(),provider_file_id='provider_B',name='other.md')];self.assertTrue(all(x['naming_status']=='COLLISION_BLOCKED' for x in self.runp(rows)['rows']))
 def test_existing_name_collision(self):
  rows=[self.wiki(),dict(self.r,provider_file_id='provider_B',name='26_11_30_gpt_test_v2_nr.MD')];self.assertEqual(self.runp(rows)['rows'][0]['naming_status'],'COLLISION_BLOCKED')
 def test_missing_eligibility(self):self.assertIsNone(self.runp([dict(self.r,eligible=False)])['rows'][0]['candidate_event'])
 def test_deterministic(self):self.assertEqual(self.runp(),self.runp())
 def test_unknown_layer(self):self.assertEqual(self.runp([dict(self.r,name='file.html')])['rows'][0]['layer'],'L0-other')
 def test_corrupt_registry(self):
  with self.assertRaises(ValueError):self.runp(registry=b'not json')
if __name__=='__main__':unittest.main()
