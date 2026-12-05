#!/usr/bin/env python3
"""Read-only WIKI alignment planner. Never renames or writes a canonical registry.
Inputs: scoped provider metadata, verified raw-byte files, layer contract, registry snapshot.
Output: pending handoff, not an apply plan for a live writer.
"""
from __future__ import annotations
import argparse, hashlib, json, re, unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

AGENTS = {'CLA','GPT','DSK','GEM','PPX','KIL','HUM','SYS'}
PROTECTED = {'panel_state.json','panel.css','panel.js','sha256sums','readme.md','folder.md','control-data.json','nexus-control-panel.html'}

def sha(data): return hashlib.sha256(data).hexdigest()
def key(s): return unicodedata.normalize('NFC',s).casefold().rstrip(' .')
def parse_date(s): return date.fromisoformat(s).strftime('%y_%m_%d')
def file_name(s):
    return isinstance(s,str) and bool(s) and s not in {'.','..'} and '/' not in s and '\\' not in s and '\x00' not in s

def load_registry(raw):
    rows=[]
    for line in raw.decode('utf-8-sig').splitlines():
        if not line.strip(): raise ValueError('REGISTRY_EMPTY_LINE')
        r=json.loads(line)
        if not isinstance(r,dict): raise ValueError('REGISTRY_NOT_OBJECT')
        rows.append(r)
    return rows

def proposed(row):
    name=row['name']
    # File and folder contracts, raw sources, historical reports and native documents remain untouched.
    if name.startswith(('_','.')) or key(name) in PROTECTED or row.get('scope')!='WIKI_NEW_DERIVATIVE':
        return None,'PRESERVE_ORIGINAL'
    if row.get('mime_type','').startswith('application/vnd.google-apps.'):
        return None,'NATIVE_OBJECT_PRESERVE'
    if not row.get('naming_authority_ref') or not row.get('provenance_ref'):
        return None,'AUTHORITY_OR_PROVENANCE_REQUIRED'
    agent=row.get('agent_code'); version=row.get('wiki_version'); day=row.get('source_date')
    if agent not in AGENTS or type(version) is not int or version<1 or not day:
        return None,'IDENTITY_DATE_VERSION_REQUIRED'
    try: prefix=parse_date(day)
    except (TypeError,ValueError): return None,'INVALID_DATE'
    content=row.get('content_slug')
    if not isinstance(content,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,119}',content):
        return None,'EXPLICIT_CONTENT_SLUG_REQUIRED'
    ext=Path(name).suffix.lower()
    if not re.fullmatch(r'\.[a-z0-9]{1,12}',ext): return None,'EXTENSION_UNRESOLVED'
    status=row.get('wiki_status','NR')
    if status not in {'DRAFT','NR'}: return None,'HUMAN_OR_QUARANTINE_GATE'
    candidate=f'{prefix}_{agent}_{content}_v{version}_{status}{ext}'
    return candidate,'PROPOSE_NEW_DERIVATIVE_NOT_RENAME'

def plan(items, registry_raw, layers, raw_dir):
    registry=load_registry(registry_raw)
    by_id={}
    for r in registry:
        ident=r.get('provider_file_id')
        if ident: by_id.setdefault(ident,[]).append(r)
    extmap={e.lower():v['name'] for v in layers['layers'] for e in v['extensions']}
    fallback=layers['fallback']['name']; seen=set(); occupied={}; result=[]
    for r in items:
        ident=r.get('provider_file_id'); name=r.get('name'); parent=r.get('parent_id')
        if not isinstance(ident,str) or not re.fullmatch(r'[A-Za-z0-9_-]{8,}',ident) or not file_name(name) or not isinstance(parent,str) or not parent:
            raise ValueError('INVALID_PROVIDER_METADATA')
        if ident in seen: raise ValueError('DUPLICATE_PROVIDER_ID')
        seen.add(ident); occupied.setdefault((parent,key(name)),set()).add(ident)
    for r in sorted(items,key=lambda x:x['provider_file_id']):
        ident=r['provider_file_id']; name=r['name']; parent=r['parent_id']; mime=r.get('mime_type',''); native=mime.startswith('application/vnd.google-apps.')
        candidate,reason=proposed(r); digest=None; raw_status='RAW_NOT_PROVIDED'; data=None
        if not native and r.get('raw_file') is not None:
            raw=r['raw_file']
            if not file_name(raw): raise ValueError('UNSAFE_RAW_PATH')
            p=raw_dir/raw
            if p.is_symlink() or not p.is_file(): raise ValueError('RAW_FILE_UNAVAILABLE')
            data=p.read_bytes(); digest=sha(data)
            if r.get('expected_sha256')!=digest: raise ValueError('RAW_HASH_MISMATCH')
            raw_status='LOCAL_BYTES_MATCH_EXPECTED'
        elif native: raw_status='NATIVE_REPRESENTATION_REQUIRED'
        existing=by_id.get(ident,[])
        same=any(x.get('content_sha256')==digest and x.get('version')==r.get('provider_modified_at') and x.get('registration_status')=='REGISTERED' for x in existing) if digest else False
        registration='EXISTING_EXACT' if same else 'REVIEW_EXISTING_ID' if existing else 'REGISTRATION_PENDING'
        entry=None
        if not existing and digest and r.get('provider_modified_at') and r.get('provenance_ref') and r.get('eligible') is True:
            # This is deliberately not valid for the registered-event gate: registered_at remains null.
            entry={'artifact_id':'gdrive:'+ident,'provider_file_id':ident,'name':name,
                   'canonical_uri':'https://drive.google.com/file/d/'+ident+'/view','version':r['provider_modified_at'],
                   'provider_modified_at':r['provider_modified_at'],'provenance':{'type':'WIKI_ALIGNMENT_CANDIDATE','source':r['provenance_ref']},
                   'verification_status':'REVIEW_PENDING','registration_status':'REGISTRATION_PENDING','registered_at':None,
                   'owner':r.get('owner'),'ticket_id':r.get('ticket_id'),'content_sha256':digest,
                   'sha256_scope':'complete_raw_file_bytes','ledger_number':None,'technical_approval':False}
        result.append({'provider_file_id':ident,'parent_id':parent,'name':name,'mime_type':mime,'layer':extmap.get(Path(name).suffix.lower(),fallback),
                       'authority':None,'role_id':r.get('role_id'),'agent_code':r.get('agent_code'),'raw_status':raw_status,'sha256':digest,
                       'registry_status':registration,'candidate_event':entry,'proposed_derivative_name':candidate,'naming_status':reason})
    targets={}
    for row in result:
        if row['proposed_derivative_name']:
            k=(row['parent_id'],key(row['proposed_derivative_name'])); targets.setdefault(k,[]).append(row)
    for k, rs in targets.items():
        if len(rs)>1 or k in occupied:
            for row in rs: row.update(proposed_derivative_name=None,naming_status='COLLISION_BLOCKED')
    return {'schema':'nexus-wiki-alignment-plan/1','registry_snapshot_sha256':sha(registry_raw),'registry_rows':len(registry),
            'rows':result,'scope':'EXPLICIT_INPUT_ONLY','mode':'DRY_RUN_ONLY','release_status':'NO_RELEASE','review_status':'REVIEW_PENDING',
            'writes_to_originals':0,'writer_handoff':'Re-read provider identity/version/bytes and use existing authorized CAS writer; not a live append payload.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inventory',type=Path,required=True);p.add_argument('--registry',type=Path,required=True);p.add_argument('--layers',type=Path,required=True);p.add_argument('--raw-dir',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    # Prevent an output path aliasing an existing input (exclusive creation, no overwrite).
    result=plan(json.loads(a.inventory.read_text(encoding='utf-8')),a.registry.read_bytes(),json.loads(a.layers.read_text(encoding='utf-8')),a.raw_dir)
    with a.out.open('x',encoding='utf-8',newline='\n') as f: json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'status':'DRY_RUN','rows':len(result['rows']),'pending_candidates':sum(r['candidate_event'] is not None for r in result['rows']),'release_status':'NO_RELEASE'}))
if __name__=='__main__': main()
