"""NEXUS Lite: local snapshot + receipt reader. HTTP is read-only and loopback-only."""
import argparse, datetime as dt, hashlib, json, os, re, sqlite3, sys, tempfile, time
from contextlib import contextmanager, closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

VERSION="0.1.0rc1"
SCHEMA="nexus-lite/feed/1"
LIMIT=2_000_000
HEX=re.compile(r"[a-f0-9]{64}\Z")
IDENT=re.compile(r"[A-Za-z0-9._:-]{1,100}\Z")
ZERO="0"*64
ROOT=Path(__file__).resolve().parent

class Refusal(ValueError): pass
def now(): return dt.datetime.now(dt.timezone.utc)
def stamp(t=None): return (t or now()).astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
def utc(v):
    if not isinstance(v,str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)",v): raise Refusal("BAD_SOURCE_TIME")
    try: return dt.datetime.fromisoformat(v.replace("Z","+00:00")).astimezone(dt.timezone.utc)
    except ValueError as e: raise Refusal("BAD_SOURCE_TIME") from e
def raw(v): return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(b): return hashlib.sha256(b).hexdigest()
def decode(b):
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d: raise Refusal("DUPLICATE_KEY")
            d[k]=v
        return d
    try: return json.loads(b.decode("utf-8"),object_pairs_hook=pairs,parse_constant=lambda k: (_ for _ in ()).throw(Refusal("NON_FINITE_JSON")))
    except (UnicodeError,json.JSONDecodeError,RecursionError) as e: raise Refusal("BAD_JSON") from e
def read_bounded(p,limit=LIMIT):
    with p.open("rb") as f: b=f.read(limit+1)
    if len(b)>limit: raise Refusal("FILE_SIZE_LIMIT")
    return b
def policy():
    x=decode(read_bounded(ROOT/"control"/"policy.json",10000))
    if not isinstance(x,dict) or x!={"schema":"nexus-lite/policy/1","release":"NO_RELEASE","http_scope":"LOOPBACK_READ_ONLY","source_freshness_seconds":7200,"github_write":"DISABLED","operational_ack":"PINNED_RECIPIENT_ED25519","default_ack":"NOT_OBSERVED","local_ack_is_external":False}:
        raise Refusal("UNEXPECTED_LOCAL_POLICY")
    return x
def digest(v):
    if not isinstance(v,str) or not HEX.fullmatch(v): raise Refusal("BAD_EXPECTED_SHA256")
    return v
def ident(v):
    if not isinstance(v,str) or not IDENT.fullmatch(v): raise Refusal("BAD_IDENTIFIER")
    return v
def text(v,n=200):
    if not isinstance(v,str) or not v.strip() or len(v)>n or any(ord(c)<32 for c in v): raise Refusal("BAD_TEXT")
    return v
def atomic(path,b):
    f=tempfile.NamedTemporaryFile(dir=path.parent,delete=False)
    try:
        with f: f.write(b); f.flush(); os.fsync(f.fileno())
        os.replace(f.name,path)
    finally:
        if os.path.exists(f.name): os.unlink(f.name)
def feed_health(feed,t=None,ttl=None):
    if ttl is None: ttl=policy()["source_freshness_seconds"]
    t=t or now()
    ts=utc(feed["as_of"])
    age=(t-ts).total_seconds()
    return {"state":"FUTURE" if age<0 else ("STALE" if age>ttl else "FRESH"),"age_s":int(age),"source_as_of":stamp(ts),"checked_at":stamp(t),"threshold_s":ttl}
def validate(f):
    if not isinstance(f,dict) or set(f)!={"schema","mode","as_of","ingested_at","source_sha256","commit","orders","source_contract"} or f["schema"]!=SCHEMA: raise Refusal("BAD_FEED_SCHEMA")
    if f["mode"] not in ("SYNTHETIC","IMPORTED_PRIVATE"): raise Refusal("BAD_FEED_MODE")
    utc(f["as_of"]); utc(f["ingested_at"]);digest(f["source_sha256"])
    if f["commit"] is not None and (not isinstance(f["commit"],str) or not re.fullmatch(r"[a-f0-9]{40}",f["commit"])): raise Refusal("BAD_SOURCE_COMMIT")
    if f["source_contract"] not in ("fixture/1","control-data/4.2.0"): raise Refusal("BAD_SOURCE_CONTRACT")
    if not isinstance(f["orders"],list) or len(f["orders"])>1000: raise Refusal("BAD_ORDERS")
    ids=set()
    for r in f["orders"]:
        if not isinstance(r,dict) or set(r)!={"id","role","upstream_status"}: raise Refusal("BAD_ORDER")
        k=ident(r["id"])
        if k in ids: raise Refusal("DUPLICATE_ORDER")
        ids.add(k)
        if r["role"] is not None: ident(r["role"])
        text(r["upstream_status"],70)
    return f
def normalize(b,expected,t=None):
    if sha(b)!=digest(expected): raise Refusal("SOURCE_HASH_MISMATCH")
    x=decode(b); t=t or now()
    if not isinstance(x,dict) or x.get("schemaVersion")!="4.2.0" or not isinstance(x.get("orders"),list): raise Refusal("UNSUPPORTED_UPSTREAM_CONTRACT")
    if len(x["orders"])>1000: raise Refusal("BAD_ORDERS")
    at=utc(x.get("asOf"))
    if at>t: raise Refusal("FUTURE_SOURCE")
    orders=[]
    for row in x["orders"]:
        if not isinstance(row,list) or len(row)<7: raise Refusal("BAD_UPSTREAM_ORDER")
        role=row[4] if isinstance(row[4],str) and re.fullmatch("ID[0-9]{2}",row[4]) else None
        orders.append({"id":ident(row[0]),"role":role,"upstream_status":text(row[6],70)})
    nx=x.get("nexus")
    c=nx.get("sourceCommit") if isinstance(nx,dict) else None
    return validate({"schema":SCHEMA,"mode":"IMPORTED_PRIVATE","as_of":stamp(at),"ingested_at":stamp(t),"source_sha256":expected,"commit":c,"orders":orders,"source_contract":"control-data/4.2.0"})
def write_feed(d,f):
    validate(f);d.mkdir(parents=True,exist_ok=True)
    b=raw(f)
    # Payload and digest replace together. Separate trusted upstream digest was an operator input.
    atomic(d/"feed-envelope.json",raw({"feed":f,"feed_sha256":sha(b)}))
def load_feed(d):
    try: e=decode(read_bounded(d/"feed-envelope.json"))
    except FileNotFoundError as ex: raise Refusal("NO_FEED") from ex
    if not isinstance(e,dict) or set(e)!={"feed","feed_sha256"} or sha(raw(e["feed"]))!=digest(e["feed_sha256"]): raise Refusal("FEED_HASH_MISMATCH")
    return validate(e["feed"]),e["feed_sha256"]
def demo(d):
    if (d/"feed-envelope.json").exists(): raise Refusal("DEMO_WOULD_REPLACE_FEED")
    t=stamp();o=[{"id":"DEMO-001","role":"ID06","upstream_status":"OPEN"}]
    f={"schema":SCHEMA,"mode":"SYNTHETIC","as_of":t,"ingested_at":t,"source_sha256":sha(raw(o)),"commit":None,"orders":o,"source_contract":"fixture/1"}
    write_feed(d,f);return {"mode":"SYNTHETIC","work_order":"DEMO-001","as_of":t}
def connect(d,create=False):
    p=d/"journal.sqlite3"
    if not create: return sqlite3.connect(p.resolve().as_uri()+"?mode=ro",uri=True,timeout=4)
    d.mkdir(parents=True,exist_ok=True)
    for delay in (0,.025,.05,.1,.2):
        if delay:time.sleep(delay)
        c=sqlite3.connect(p,timeout=4)
        try:
            c.execute("PRAGMA journal_mode=WAL")
            c.execute("BEGIN IMMEDIATE")
            version=c.execute("PRAGMA user_version").fetchone()[0]
            table=c.execute("SELECT 1 FROM sqlite_master WHERE name='events' AND type='table'").fetchone()
            if version==0 and table is None:
                c.execute("CREATE TABLE events(seq INTEGER PRIMARY KEY, key TEXT UNIQUE NOT NULL, raw BLOB NOT NULL, digest TEXT NOT NULL)")
                c.execute("PRAGMA user_version=1")
            elif table is None or version not in (0,1):raise Refusal("JOURNAL_SCHEMA_MISMATCH")
            c.commit();return c
        except sqlite3.OperationalError as e:
            c.close()
            if "locked" not in str(e).lower() and "busy" not in str(e).lower():raise
        except BaseException:
            c.close();raise
    raise Refusal("JOURNAL_BUSY")

@contextmanager
def tx(d):
    with closing(connect(d,True)) as c:
        c.execute("BEGIN IMMEDIATE")
        with c: yield c
def rows(c):
    result=[]; prev=ZERO; keys=set()
    for seq,key,b,digest_value in c.execute("SELECT seq,key,raw,digest FROM events ORDER BY seq"):
        r=decode(b)
        if not isinstance(r,dict) or seq!=len(result)+1 or r.get("seq")!=seq or r.get("prev")!=prev or r.get("key")!=key or key in keys or sha(b)!=digest_value: raise Refusal("JOURNAL_INTEGRITY_ERROR")
        keys.add(key);prev=digest_value;result.append({**r,"event_sha256":digest_value})
    return result
def journal(d):
    if not (d/"journal.sqlite3").exists(): return []
    for delay in (0,.025,.05,.1,.2):
        if delay:time.sleep(delay)
        try:
            with closing(connect(d)) as c: return rows(c)
        except sqlite3.OperationalError as e:
            if "no such table: events" not in str(e) and "locked" not in str(e).lower():raise
    raise Refusal("JOURNAL_SCHEMA_OR_BUSY")

def append(d,op,payload,key):
    key=ident(key)
    with tx(d) as c:
        old=rows(c)
        for r in old:
            if r["key"]==key:
                if r["type"]!=op or r["payload"]!=payload: raise Refusal("IDEMPOTENCY_CONFLICT")
                return r
        if op=="LOCAL_ACK":
            base=next((x for x in old if x["event_sha256"]==payload["receipt_sha256"] and x["type"]=="WRITEBACK"),None)
            if not base: raise Refusal("RECEIPT_NOT_FOUND")
            prior=next((x for x in old if x["type"]=="LOCAL_ACK" and x["payload"]["receipt_sha256"]==payload["receipt_sha256"]),None)
            if prior:
                if prior["payload"]!=payload: raise Refusal("ALREADY_ACKNOWLEDGED")
                return prior
        r={"seq":len(old)+1,"type":op,"payload":payload,"key":key,"recorded_at":stamp(),"prev":old[-1]["event_sha256"] if old else ZERO}
        b=raw(r);h=sha(b)
        c.execute("INSERT INTO events VALUES(?,?,?,?)",(r["seq"],key,b,h))
        return {**r,"event_sha256":h}
def record(d,wo,actor,status,artifact,expected,key):
    if status not in {"REPORTED","BLOCKED","TESTED_LOCAL"}: raise Refusal("REVIEW_AND_RELEASE_NOT_WRITABLE")
    ident(actor); ident(wo); ident(key); digest(expected)
    # Return original receipt for exact retry, even after its original feed ages out.
    for event in journal(d):
        if event["key"]==key:
            a=event["payload"]
            if event["type"]!="WRITEBACK" or any(a.get(k)!=v for k,v in {"work_order":wo,"actor_label":actor,"status":status,"artifact_sha256":expected}.items()): raise Refusal("IDEMPOTENCY_CONFLICT")
            if sha(read_bounded(artifact))!=expected: raise Refusal("ARTIFACT_READBACK_MISMATCH")
            return event
    f,h=load_feed(d)
    if feed_health(f)["state"]!="FRESH": raise Refusal("FEED_NOT_FRESH")
    order=next((x for x in f["orders"] if x["id"]==wo),None)
    if not order: raise Refusal("UNKNOWN_WORK_ORDER")
    if order["role"]!=actor: raise Refusal("ROLE_LABEL_MISMATCH")
    if sha(read_bounded(artifact))!=expected: raise Refusal("ARTIFACT_READBACK_MISMATCH")
    return append(d,"WRITEBACK",{"work_order":wo,"actor_label":actor,"role_identity":"SELF_DECLARED_LOCAL","status":status,"artifact_sha256":expected,"feed_sha256":h,"scope":f["mode"]},key)
def ack(d,receipt,consumer,key):
    digest(receipt);ident(consumer);ident(key)
    source=next((e for e in journal(d) if e["event_sha256"]==receipt and e["type"]=="WRITEBACK"),None)
    if not source: raise Refusal("RECEIPT_NOT_FOUND")
    if source["payload"]["actor_label"]==consumer: raise Refusal("CONSUMER_MUST_DIFFER")
    return append(d,"LOCAL_ACK",{"receipt_sha256":receipt,"consumer_label":consumer,"scope":"LOCAL_TEST_ONLY","external_ack":"NOT_OBSERVED"},key)
def view(d):
    try:
        f,h=load_feed(d)
        state={**feed_health(f),"integrity":"LOCAL_HASH_MATCH","mode":f["mode"],"sha256":h,"source_sha256":f["source_sha256"],"commit":f["commit"],"orders":f["orders"]}
    except (Refusal,OSError,ValueError) as e:
        state={"state":"BLOCKED","reason":e.args[0] if isinstance(e,Refusal) else "FEED_IO_ERROR","integrity":"NOT_VERIFIED","orders":[]}
    transport="NOT_OBSERVED"; external="NOT_OBSERVED"
    try:
        es=journal(d); js={"health":"CHAIN_OK","writebacks":sum(x["type"]=="WRITEBACK" for x in es),"local_acks":sum(x["type"]=="LOCAL_ACK" for x in es),"head":es[-1]["event_sha256"] if es else ZERO}
        matches=[e for e in es if e["type"]=="DELIVERY_OBSERVED" and e["payload"]["feed_source_sha256"]==state.get("source_sha256")]
        if matches:
            last=matches[-1]
            transport=last["payload"]["transport"]
            if any(e["type"]=="EXTERNAL_ACK" and e["payload"]["delivery_event_sha256"]==last["event_sha256"] for e in es): external="SIGNED_ACK_RECORDED"
            state["current_delivery"]={k:last["payload"][k] for k in ("run_id","run_attempt","artifact_id","monitor_observed_at")}
    except (Refusal,sqlite3.Error,OSError,KeyError): js={"health":"BLOCKED","reason":"JOURNAL_UNVERIFIED"};transport=external="NOT_VERIFIED"
    return {"runtime":"LOCAL_STATUS_EVALUATED","feed":state,"journal":js,"provider_live":"NOT_TESTED","transport":transport,"external_consumer_ack":external,"release":"NO_RELEASE","github_write":"DISABLED"}

def make_server(d,port=8799):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a): pass
        def emit(self,status,b,m):
            self.send_response(status);self.send_header("Content-Type",m);self.send_header("Content-Length",str(len(b)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.send_header("Referrer-Policy","no-referrer");self.send_header("X-Frame-Options","DENY")
            self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers();self.wfile.write(b)
        def allowed(self):
            p=self.server.server_port
            hosts={f"127.0.0.1:{p}",f"localhost:{p}"} | ({"127.0.0.1","localhost"} if p==80 else set())
            host=self.headers.get("Host");origin=self.headers.get("Origin")
            return host in hosts and (origin is None or origin==f"http://{host}") and self.headers.get("Sec-Fetch-Site") not in {"cross-site","same-site"}
        def do_GET(self):
            if not self.allowed(): return self.emit(403,b"Forbidden","text/plain")
            if self.path=="/healthz": return self.emit(200,raw({"runtime":"LOOPBACK_REACHED","version":VERSION,"scope":"PROCESS_ONLY"}),"application/json")
            if self.path=="/api/status": return self.emit(200,raw({**view(d),"runtime":"LOOPBACK_REACHED"}),"application/json")
            files={"/":("index.html","text/html; charset=utf-8"),"/app.js":("app.js","text/javascript"),"/style.css":("style.css","text/css")}
            if self.path in files:
                n,m=files[self.path];return self.emit(200,(ROOT/n).read_bytes(),m)
            return self.emit(404,b"Not found","text/plain")
        def deny(self): return self.emit(405,b"Read only","text/plain")
        do_POST=do_PUT=do_PATCH=do_DELETE=do_OPTIONS=deny
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)
def main():
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,default=Path("data"));sub=p.add_subparsers(dest="cmd",required=True)
    for s in ("demo","status","verify-journal"):sub.add_parser(s)
    t=sub.add_parser("serve"); t.add_argument("--port",default=8799,type=int)
    t=sub.add_parser("ingest");t.add_argument("source",type=Path);t.add_argument("--sha256",required=True)
    t=sub.add_parser("record")
    for x in ("work_order","actor","status"):t.add_argument(x)
    t.add_argument("artifact",type=Path);t.add_argument("--sha256",required=True);t.add_argument("--key",required=True)
    t=sub.add_parser("ack")
    t.add_argument("receipt");t.add_argument("consumer");t.add_argument("--key",required=True)
    t=sub.add_parser("verify-delivery");t.add_argument("bundle",type=Path);t.add_argument("receipt",type=Path);t.add_argument("--zip-sha256",required=True);t.add_argument("--receipt-sha256",required=True)
    t=sub.add_parser("accept-external-ack");t.add_argument("ack_file",type=Path);t.add_argument("sig_file",type=Path);t.add_argument("pubkey",type=Path);t.add_argument("--key-sha256",required=True);t.add_argument("--consumer",required=True)
    a=p.parse_args();d=a.data.resolve()
    try:
        policy()
        if a.cmd=="serve":
            with make_server(d,a.port) as s:
                print(f"NEXUS Lite {VERSION}: http://127.0.0.1:{s.server_port}",flush=True)
                try:s.serve_forever()
                except KeyboardInterrupt:pass
            return 0
        if a.cmd=="demo":r=demo(d)
        elif a.cmd=="ingest":
            f=normalize(read_bounded(a.source),a.sha256)
            with tx(d):
                try:
                    prev,_=load_feed(d)
                    if prev["mode"]=="IMPORTED_PRIVATE" and utc(f["as_of"])<utc(prev["as_of"]): raise Refusal("SOURCE_ROLLBACK_REFUSED")
                    if prev["mode"]=="IMPORTED_PRIVATE" and f["as_of"]==prev["as_of"] and f["source_sha256"]!=prev["source_sha256"]:raise Refusal("SAME_TIMESTAMP_CONFLICT")
                except Refusal as e:
                    if str(e)!="NO_FEED":raise
                write_feed(d,f)
            r={"mode":f["mode"],"as_of":f["as_of"],"health":feed_health(f),"orders":len(f["orders"])}
        elif a.cmd=="status":r=view(d)
        elif a.cmd=="verify-journal":
            es=journal(d);r={"records":len(es),"head":es[-1]["event_sha256"] if es else ZERO,"review":"NOT_RECORDED","release":"NO_RELEASE"}
        elif a.cmd=="record":r=record(d,a.work_order,a.actor,a.status,a.artifact,a.sha256,a.key)
        elif a.cmd=="ack":r=ack(d,a.receipt,a.consumer,a.key)
        elif a.cmd=="verify-delivery":
            from delivery import delivery
            r=delivery(d,a.bundle,a.receipt,a.zip_sha256,a.receipt_sha256)
        else:
            from delivery import accepts
            r=accepts(d,a.ack_file,a.sig_file,a.pubkey,a.key_sha256,a.consumer)
        print(raw(r).decode(),end="");return 0
    except (Refusal,sqlite3.Error,OSError,ValueError) as e:
        print(json.dumps({"error":str(e)},ensure_ascii=False),file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
