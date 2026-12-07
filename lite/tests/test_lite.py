import concurrent.futures, datetime as dt, json, shutil, sqlite3, subprocess, sys, tempfile, threading, unittest, urllib.error, urllib.request, zipfile
from contextlib import closing
from pathlib import Path
import nexus_lite as n
import delivery as d

C="a"*40
class Lite(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name);self.dir=self.p/"data";self.art=self.p/"result.txt";self.art.write_text("fixture only");self.h=n.sha(self.art.read_bytes())
 def upstream(self,when=None):
    return n.raw({"schemaVersion":"4.2.0","asOf":n.stamp(when),"nexus":{"sourceCommit":C},"orders":[["WO-01","P0","x","Sensitive title not projected","ID06",None,"YELLOW"]]})
 def seed(self,when=None):
    b=self.upstream(when);f=n.normalize(b,n.sha(b));n.write_feed(self.dir,f);return b
 def fixture_delivery(self):
    b=self.seed();z=self.p/"work.zip";rb=self.p/"receipt.json";t=n.stamp(n.now()-dt.timedelta(minutes=1))
    with zipfile.ZipFile(z,"w") as w:
        w.writestr("apps/control-panel/dist/control-data.json",b)
        w.writestr("reports/monitor/nexus.snapshot.json",n.raw({"repository":"fixture/repo","source_commit":C,"observed_at":t,"monitor":{"run_id":"100","run_attempt":"1"}}))
    zh=n.sha(z.read_bytes());rb.write_bytes(n.raw({"sha256":zh,"bytes":z.stat().st_size,"delivery_status":"BYTE_READBACK_VERIFIED","source":{"repo":"ignored","repository":"fixture/repo","head_sha":C,"run_conclusion":"success","artifact_digest":"sha256:"+zh,"run_id":100,"run_attempt":1,"artifact_id":200},"source_key":"fixture/repo:100:1:200"}))
    return z,rb,zh,n.sha(rb.read_bytes())
 def test_missing_feed_not_created(self):
    s=n.view(self.dir);self.assertEqual(s["feed"]["reason"],"NO_FEED");self.assertFalse(self.dir.exists());self.assertEqual(s["external_consumer_ack"],"NOT_OBSERVED")
 def test_raw_hash_required_and_scope_minimized(self):
    b=self.upstream()
    with self.assertRaisesRegex(n.Refusal,"SOURCE_HASH_MISMATCH"):n.normalize(b,n.ZERO)
    f=n.normalize(b,n.sha(b));self.assertNotIn("Sensitive",n.raw(f).decode());self.assertEqual(f["commit"],C)
 def test_invalid_freshness_clock_inputs(self):
    b=self.upstream(n.now()+dt.timedelta(days=1))
    with self.assertRaisesRegex(n.Refusal,"FUTURE_SOURCE"):n.normalize(b,n.sha(b))
    with self.assertRaisesRegex(n.Refusal,"BAD_SOURCE_TIME"):n.utc("2026-12-05")
 def test_stale_blocks_write(self):
    self.seed(n.now()-dt.timedelta(hours=3));self.assertEqual(n.view(self.dir)["feed"]["state"],"STALE")
    with self.assertRaisesRegex(n.Refusal,"FEED_NOT_FRESH"):n.record(self.dir,"WO-01","ID06","REPORTED",self.art,self.h,"a")
    self.assertFalse((self.dir/"journal.sqlite3").exists())
 def test_corrupt_envelope_blocks(self):
    self.seed();p=self.dir/"feed-envelope.json";x=n.decode(p.read_bytes());x["feed"]["orders"][0]["role"]="ID01";p.write_bytes(n.raw(x));self.assertEqual(n.view(self.dir)["feed"]["reason"],"FEED_HASH_MISMATCH")
 def test_sha_and_role_checks(self):
    self.seed()
    with self.assertRaisesRegex(n.Refusal,"ROLE_LABEL_MISMATCH"):n.record(self.dir,"WO-01","ID01","REPORTED",self.art,self.h,"a")
    with self.assertRaisesRegex(n.Refusal,"ARTIFACT_READBACK_MISMATCH"):n.record(self.dir,"WO-01","ID06","REPORTED",self.art,n.ZERO,"a")
    with self.assertRaisesRegex(n.Refusal,"REVIEW_AND_RELEASE_NOT_WRITABLE"):n.record(self.dir,"WO-01","ID06","RELEASED",self.art,self.h,"a")
 def test_writeback_retry_and_conflict(self):
    self.seed();a=n.record(self.dir,"WO-01","ID06","REPORTED",self.art,self.h,"a")
    self.assertEqual(a,n.record(self.dir,"WO-01","ID06","REPORTED",self.art,self.h,"a"))
    with self.assertRaisesRegex(n.Refusal,"IDEMPOTENCY_CONFLICT"):n.record(self.dir,"WO-01","ID06","BLOCKED",self.art,self.h,"a")
    self.assertEqual(len(n.journal(self.dir)),1)
 def test_separate_local_ack(self):
    self.seed();a=n.record(self.dir,"WO-01","ID06","REPORTED",self.art,self.h,"a")
    with self.assertRaisesRegex(n.Refusal,"CONSUMER_MUST_DIFFER"):n.ack(self.dir,a["event_sha256"],"ID06","b")
    with self.assertRaisesRegex(n.Refusal,"RECEIPT_NOT_FOUND"):n.ack(self.dir,n.ZERO,"ID04","b")
    n.ack(self.dir,a["event_sha256"],"ID04","b");v=n.view(self.dir)
    self.assertEqual(v["journal"]["local_acks"],1);self.assertEqual(v["external_consumer_ack"],"NOT_OBSERVED");self.assertEqual(v["release"],"NO_RELEASE")
 def test_parallel_transactions_unique(self):
    self.seed()
    def f(i):return n.record(self.dir,"WO-01","ID06","REPORTED",self.art,self.h,f"k{i}")
    with concurrent.futures.ThreadPoolExecutor(5) as x:r=list(x.map(f,range(12)))
    self.assertEqual({y["seq"] for y in r},set(range(1,13)))
 def test_journal_item_tamper_quarantined(self):
    self.seed();n.record(self.dir,"WO-01","ID06","REPORTED",self.art,self.h,"a")
    with closing(sqlite3.connect(self.dir/"journal.sqlite3")) as c, c:c.execute("UPDATE events SET digest=?",(n.ZERO,))
    self.assertEqual(n.view(self.dir)["journal"]["health"],"BLOCKED")
 def test_delivery_green_no_ack(self):
    evidence=self.fixture_delivery();r=d.delivery(self.dir,*evidence)
    self.assertEqual(d.delivery(self.dir,*evidence),r)
    v=n.view(self.dir);self.assertEqual(v["transport"],"BYTE_READBACK_VERIFIED");self.assertEqual(v["external_consumer_ack"],"NOT_OBSERVED")
 def test_invalid_delivery_digest_rejected(self):
    z,r,_,rh=self.fixture_delivery()
    with self.assertRaisesRegex(n.Refusal,"DELIVERY_RAW_HASH_MISMATCH"):d.delivery(self.dir,z,r,n.ZERO,rh)
    self.assertEqual(n.journal(self.dir),[])
 def test_duplicate_json_and_rollback_preserve_state(self):
    self.seed();candidate=self.p/"old.json";b=self.upstream(n.now()-dt.timedelta(days=1));candidate.write_bytes(b)
    result=subprocess.run([sys.executable,str(n.ROOT/"nexus_lite.py"),"--data",str(self.dir),"ingest",str(candidate),"--sha256",n.sha(b)],capture_output=True,text=True,timeout=5)
    self.assertEqual(result.returncode,2);self.assertIn("SOURCE_ROLLBACK_REFUSED",result.stderr);self.assertEqual(n.view(self.dir)["feed"]["state"],"FRESH")
    with self.assertRaisesRegex(n.Refusal,"DUPLICATE_KEY"):n.decode(b'{"x":1,"x":2}')
 @unittest.skipUnless(shutil.which("openssl"),"OpenSSL required for signature integration")
 def test_receiver_ed25519_valid_error_replay_and_unknown(self):
    delivery=d.delivery(self.dir,*self.fixture_delivery());payload=delivery["payload"]; private=self.p/"private.pem";public=self.p/"public.pem";sig=self.p/"ack.sig";ack=self.p/"ack.json"
    def opens(*a):return subprocess.run(["openssl",*map(str,a)],check=True,capture_output=True,timeout=5)
    opens("genpkey","-algorithm","ED25519","-out",private);opens("pkey","-in",private,"-pubout","-out",public)
    msg={**{k:payload[k] for k in d.BINDINGS},"schema":"nexus-lite/receiver-ack/1","consumer":"receiver-ci","ack_at":n.stamp()}
    ack.write_bytes(n.raw(msg));opens("pkeyutl","-sign","-inkey",private,"-rawin","-in",ack,"-out",sig);k=n.sha(public.read_bytes())
    with self.assertRaisesRegex(n.Refusal,"CONSUMER_KEY_NOT_PINNED"):d.accepts(self.dir,ack,sig,public,n.ZERO,"receiver-ci")
    with self.assertRaisesRegex(n.Refusal,"ACK_WITHOUT_VERIFIED_DELIVERY"):d.accepts(self.p/"not-bound",ack,sig,public,k,"receiver-ci")
    true=sig.read_bytes();sig.write_bytes(bytes([true[0]^1])+true[1:])
    with self.assertRaisesRegex(n.Refusal,"ACK_SIGNATURE_INVALID"):d.accepts(self.dir,ack,sig,public,k,"receiver-ci")
    self.assertEqual(n.view(self.dir)["external_consumer_ack"],"NOT_OBSERVED")
    sig.write_bytes(true);a=d.accepts(self.dir,ack,sig,public,k,"receiver-ci");self.assertEqual(a,d.accepts(self.dir,ack,sig,public,k,"receiver-ci"))
    v=n.view(self.dir);self.assertEqual(v["external_consumer_ack"],"SIGNED_ACK_RECORDED");self.assertEqual(v["release"],"NO_RELEASE");self.assertEqual(v["github_write"],"DISABLED")
 def test_http_and_restart(self):
    self.seed();ev=n.record(self.dir,"WO-01","ID06","REPORTED",self.art,self.h,"a")
    tests=[("/healthz",None,200),("/api/status",None,200),("/",None,200),("/../journal.sqlite3",None,404),("/",{"Host":"bad.example"},403),("/api/status",{"Origin":"https://bad.example"},403)]
    for phase in range(2):
      s=n.make_server(self.dir,0);thread=threading.Thread(target=s.serve_forever,daemon=True);thread.start()
      try:
        base=f"http://127.0.0.1:{s.server_port}"
        for path,headers,code in tests:
          try:
            with urllib.request.urlopen(urllib.request.Request(base+path,headers=headers or {}),timeout=3) as r:
                self.assertEqual(r.status,code)
                if path=="/api/status":self.assertEqual(json.load(r)["journal"]["head"],ev["event_sha256"])
          except urllib.error.HTTPError as e:self.assertEqual(e.code,code)
        with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(urllib.request.Request(base+"/api/status",data=b"{}",method="POST"),timeout=3)
        self.assertEqual(e.exception.code,405)
      finally:s.shutdown();s.server_close();thread.join(2)
