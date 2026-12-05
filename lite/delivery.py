"""Delivery receipt + independently signed recipient ACK. No remote writes."""
import base64, io, re, subprocess, tempfile, zipfile
from pathlib import Path
import nexus_lite as n

BINDINGS=("repo","run_id","run_attempt","artifact_id","artifact_sha256","receipt_sha256")
ACK_KEYS=set(BINDINGS)|{"schema","consumer","ack_at"}
def delivery(data,bundle,receipt,expected_zip,expected_receipt):
    z=n.read_bounded(bundle); rb=n.read_bounded(receipt,64000)
    if n.sha(z)!=n.digest(expected_zip) or n.sha(rb)!=n.digest(expected_receipt): raise n.Refusal("DELIVERY_RAW_HASH_MISMATCH")
    r=n.decode(rb)
    if not isinstance(r,dict) or r.get("sha256")!=expected_zip or r.get("bytes")!=len(z) or r.get("delivery_status")!="BYTE_READBACK_VERIFIED": raise n.Refusal("RECEIPT_BINDING_MISMATCH")
    src=r.get("source")
    if not isinstance(src,dict) or src.get("artifact_digest")!="sha256:"+expected_zip or src.get("run_conclusion")!="success": raise n.Refusal("SOURCE_ARTIFACT_BINDING_MISMATCH")
    repo=src.get("repository")
    if not isinstance(repo,str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,39}/[A-Za-z0-9._-]{1,100}",repo):raise n.Refusal("BAD_REPOSITORY")
    nums=[src.get(k) for k in ("run_id","run_attempt","artifact_id")]
    if any(type(x) is not int or x<=0 for x in nums):raise n.Refusal("BAD_RUN_IDS")
    if r.get("source_key")!=":".join(map(str,[repo,*nums])): raise n.Refusal("SOURCE_KEY_MISMATCH")
    f,fh=n.load_feed(data)
    if f["mode"]!="IMPORTED_PRIVATE":raise n.Refusal("REAL_DELIVERY_NEEDS_IMPORTED_FEED")
    try:
        with zipfile.ZipFile(io.BytesIO(z)) as fz:
            names=fz.namelist()
            if len(names)>200 or len(set(names))!=len(names): raise n.Refusal("UNEXPECTED_ARCHIVE_CONTENTS")
            def member(k,limit):
                if fz.getinfo(k).file_size>limit:raise n.Refusal("ZIP_MEMBER_LIMIT")
                return fz.read(k)
            b=member("apps/control-panel/dist/control-data.json",n.LIMIT)
            s=n.decode(member("reports/monitor/nexus.snapshot.json",64000))
    except (zipfile.BadZipFile,KeyError,NotImplementedError,RuntimeError) as e:raise n.Refusal("INVALID_DELIVERY_ARCHIVE") from e
    monitor=s.get("monitor")
    match=isinstance(monitor,dict) and str(monitor.get("run_id"))==str(nums[0]) and str(monitor.get("run_attempt"))==str(nums[1])
    if n.sha(b)!=f["source_sha256"] or src.get("head_sha")!=f["commit"] or not match or s.get("source_commit")!=f["commit"] or s.get("repository")!=repo:raise n.Refusal("DELIVERY_NOT_BOUND_TO_ACTIVE_FEED")
    observed=n.utc(s.get("observed_at"))
    if observed>n.now():raise n.Refusal("FUTURE_MONITOR")
    payload=dict(zip(BINDINGS,[repo,*nums,expected_zip,expected_receipt]))
    payload.update(feed_source_sha256=f["source_sha256"],monitor_observed_at=n.stamp(observed),transport="BYTE_READBACK_VERIFIED")
    return n.append(data,"DELIVERY_OBSERVED",payload,"delivery:"+expected_zip)
def accepts(data, ack_path, sig_path, public_path, key_sha, consumer):
    n.ident(consumer);pub=n.read_bounded(public_path,4096)
    if n.sha(pub)!=n.digest(key_sha):raise n.Refusal("CONSUMER_KEY_NOT_PINNED")
    b=n.read_bounded(ack_path,12000);p=n.decode(b)
    if not isinstance(p,dict) or set(p)!=ACK_KEYS or p.get("schema")!="nexus-lite/receiver-ack/1" or p.get("consumer")!=consumer or b!=n.raw(p):raise n.Refusal("ACK_INVALID_CONTRACT")
    requested=n.utc(p["ack_at"])
    if requested>n.now():raise n.Refusal("ACK_FUTURE")
    for k in ("artifact_sha256","receipt_sha256"):n.digest(p[k])
    if any(type(p[k]) is not int or p[k]<=0 for k in ("run_id","run_attempt","artifact_id")):raise n.Refusal("BAD_RUN_IDS")
    target=next((x for x in n.journal(data) if x["type"]=="DELIVERY_OBSERVED" and all(x["payload"][k]==p[k] for k in BINDINGS)),None)
    if target is None:raise n.Refusal("ACK_WITHOUT_VERIFIED_DELIVERY")
    if requested<n.utc(target["payload"]["monitor_observed_at"]):raise n.Refusal("ACK_PREDATES_RUN")
    sig=n.read_bounded(sig_path,64)
    if len(sig)!=64:raise n.Refusal("ACK_INVALID_SIGNATURE_LENGTH")
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);(d/"k").write_bytes(pub);(d/"s").write_bytes(sig);(d/"a").write_bytes(b)
        try:
            # There is no shell and no signature oracle over external endpoints.
            kind=subprocess.run(["openssl","pkey","-pubin","-in",str(d/"k"),"-outform","DER"],capture_output=True,timeout=4)
            if kind.returncode or len(kind.stdout)!=44 or not kind.stdout.startswith(bytes.fromhex("302a300506032b6570032100")):raise n.Refusal("ED25519_PUBLIC_KEY_REQUIRED")
            proc=subprocess.run(["openssl","pkeyutl","-verify","-pubin","-inkey",str(d/"k"),"-sigfile",str(d/"s"),"-rawin","-in",str(d/"a")],capture_output=True,timeout=4)
        except (FileNotFoundError,subprocess.TimeoutExpired) as e:raise n.Refusal("SIGNATURE_VERIFIER_UNAVAILABLE") from e
    if proc.returncode:raise n.Refusal("ACK_SIGNATURE_INVALID")
    return n.append(data,"EXTERNAL_ACK",{"ack":p,"public_key_sha256":key_sha,"ack_sha256":n.sha(b),"signature_base64":base64.b64encode(sig).decode(),"delivery_event_sha256":target["event_sha256"]},"external:"+target["event_sha256"])
