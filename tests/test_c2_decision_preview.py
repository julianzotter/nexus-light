import copy
import sys
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from c2_decision_preview import preview, GATES, PERSPECTIVES

class TestC2(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026,11,30,10,tzinfo=timezone.utc)
        self.subject = dict(subject_id='fixture-1', revision='a'*40, sha256='b'*64, author_roles=['ID03','ID06'])
        self.r = [self.ev(gate=g,evidence_id='gate-'+g) for g in GATES]
        self.v = [self.ev(perspective=p, reviewer_role=role,evidence_id='review-'+p) for p,role in zip(PERSPECTIVES,['ID02','ID04','ID07'])]
    def ev(self,**kw):
        return dict(subject_id=self.subject['subject_id'],revision=self.subject['revision'],sha256=self.subject['sha256'],status='PASS',verification_status='VERIFIED_BY_CALLER',evidence_uri='fixture:receipt',observed_at=self.now.isoformat(),**kw)
    def runp(self): return preview(self.subject,self.r,self.v,now=self.now,max_age_s=3600)
    def blocked(self): self.assertEqual(self.runp()['state'],'BLOCKED');self.assertEqual(self.runp()['release_status'],'NO_RELEASE')
    def test_complete_is_preview_only(self):
        o=self.runp();self.assertEqual(o['state'],'READY_FOR_ID01_DECISION_PREVIEW');self.assertEqual(o['release_status'],'NO_RELEASE');self.assertEqual(o['authentication'],'NOT_PERFORMED_BY_PREVIEW')
    def test_missing_gate(self): self.r.pop();self.blocked()
    def test_wrong_revision(self): self.r[0]['revision']='c'*40;self.blocked()
    def test_wrong_hash(self): self.v[0]['sha256']='c'*64;self.blocked()
    def test_stale(self): self.r[0]['observed_at']=(self.now-timedelta(hours=2)).isoformat();self.blocked()
    def test_future(self): self.r[0]['observed_at']=(self.now+timedelta(seconds=1)).isoformat();self.blocked()
    def test_no_timezone(self): self.r[0]['observed_at']='2026-11-30T10:00:00';self.blocked()
    def test_unverified(self): self.r[0]['verification_status']='IMPORTED';self.blocked()
    def test_conflicting_receipt(self): self.r.append(dict(self.r[0],evidence_id='other',status='FAIL'));self.blocked()
    def test_duplicate_evidence(self): self.v[0]['evidence_id']=self.r[0]['evidence_id'];self.blocked()
    def test_self_review(self): self.v[0]['reviewer_role']='ID03';self.blocked()
    def test_same_reviewer(self): self.v[1]['reviewer_role']='ID02';self.blocked()
    def test_no_author(self): self.subject['author_roles']=[];self.blocked()
    def test_bad_reviewer(self): self.v[0]['reviewer_role']='ID93';self.blocked()
    def test_missing_review(self): self.v.pop();self.blocked()
    def test_malformed(self): self.r.append(None);self.blocked()
    def test_determinism_no_mutation(self):
        orig=copy.deepcopy((self.subject,self.r,self.v));self.assertEqual(self.runp(),self.runp());self.assertEqual(orig,(self.subject,self.r,self.v))
    def test_unknown_human_approval_ignored(self): self.subject['release_status']='RELEASED';self.assertEqual(self.runp()['release_status'],'NO_RELEASE')
