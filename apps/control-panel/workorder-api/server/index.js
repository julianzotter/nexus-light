// NEXUS private work-order data point v2 (ChatGPT Sites worker, R2 binding BUCKET).
// v1 (single order WO-20261124-ID05-SYSTEMEVAL, schema version 1) stays readable and writable unchanged.
// v2: any work order, index for the panel, ETag revalidation (304) for near-live polling.
// Authentication is the owner-private Sites gate (OAI-Sites-Authorization); this code only adds the
// writer contract: server-side PUT (no Origin), X-Nexus-Sync header, JSON <= 8 kB, schema, monotonic checkedAt.
export const panelOrigin = 'https://nexus-sync-diagnose.julianzotter.chatgpt.site';
export const LEGACY_ORDER = 'WO-20261124-ID05-SYSTEMEVAL';
const BASE = '/api/v1/work-orders';
const INDEX_KEY = 'work-orders/_index.json';
const ORDER_RE = /^WO-\d{8}-ID\d\d-[A-Z0-9][A-Z0-9-]{1,40}$/;
const WRITERS = new Set(['ID01', 'ID02', 'ID03', 'ID04', 'ID05', 'ID06', 'ID07', 'ID08']); // registry/roles: not INACTIVE
const MAX_BYTES = 8192;
const sha40 = x => typeof x === 'string' && /^[0-9a-f]{40}$/.test(x);
const sha64 = x => typeof x === 'string' && /^[0-9a-f]{64}$/.test(x);
const short = x => typeof x === 'string' && x.length > 0 && x.length < 140;
const opt = (x, f) => x === undefined || f(x);
const recordKey = order => `work-orders/${order}.json`;

export function validLegacy(v, now = Date.now()) {
  return v?.version === 1 && v.order === LEGACY_ORDER && typeof v.checkedAt === 'string' &&
    Number.isFinite(Date.parse(v.checkedAt)) && Date.parse(v.checkedAt) <= now + 60000 &&
    v.drive?.id === '1ekmdh6AIdLuOd35jpCq3kQhLlwze6CsP' && sha64(v.drive.hash) && short(v.drive.status) &&
    v.git?.repo === 'julianzotter/nexus-platform' && v.git.pr === 129 && v.git.branch === 'main' &&
    v.git.path === 'reports/system-evaluation/26_11_24_2351_ID05_WORKORDER_SYSTEMEVAL_LEDGER-PENDING.md' &&
    sha40(v.git.targetSha) && sha40(v.git.head) && short(v.git.status) && short(v.git.branchStatus) &&
    short(v.git.prStatus) && sha40(v.process?.commit) && ['pr', 'delivery', 'ack', 'review', 'approval'].every(k => short(v.process[k]));
}

function validGit(g) {
  return g && /^julianzotter\/[A-Za-z0-9._-]{1,100}$/.test(g.repo) && short(g.branch) && sha40(g.head) && short(g.status) &&
    opt(g.pr, x => Number.isInteger(x) && x > 0) && opt(g.path, x => short(x) && !x.includes('..')) && opt(g.targetSha, sha40);
}

function validDrive(d) {
  return d && /^[A-Za-z0-9_-]{10,80}$/.test(d.id) && sha64(d.hash) && short(d.status);
}

/** Schema v2: one receipt per work order. At least one source (git or drive). */
export function validV2(v, order, now = Date.now()) {
  const t = Date.parse(v?.checkedAt);
  return v?.version === 2 && v.order === order && ORDER_RE.test(order) && WRITERS.has(v.writer) &&
    Number.isFinite(t) && t <= now + 60000 && (v.git || v.drive) && opt(v.git, validGit) && opt(v.drive, validDrive) &&
    v.process && ['pr', 'delivery', 'ack', 'review', 'approval'].every(k => short(v.process[k])) &&
    opt(v.process.commit, sha40) && opt(v.title, short);
}

export function summary(v) {
  return { order: v.order, version: v.version, writer: v.writer || 'ID05', checkedAt: v.checkedAt,
    title: v.title || '', approval: v.process.approval, review: v.process.review, delivery: v.process.delivery };
}

function headers(request) {
  const h = { 'Cache-Control': 'private, no-cache', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer', Vary: 'Origin' };
  if (request.headers.get('Origin') === panelOrigin) {
    Object.assign(h, { 'Access-Control-Allow-Origin': panelOrigin, 'Access-Control-Allow-Credentials': 'true', 'Access-Control-Expose-Headers': 'ETag' });
  }
  return h;
}

const json = (h, data, status = 200) => new Response(JSON.stringify(data), { status, headers: { ...h, 'Content-Type': 'application/json' } });

async function readObject(env, key, request, h) {
  const got = await env.BUCKET.get(key);
  if (!got) return null;
  if (request.headers.get('If-None-Match') === got.httpEtag) return new Response(null, { status: 304, headers: { ...h, ETag: got.httpEtag } });
  return new Response(got.body, { headers: { ...h, 'Content-Type': 'application/json', ETag: got.httpEtag } });
}

async function updateIndex(env, entry) {
  for (let attempt = 0; attempt < 3; attempt++) {
    const old = await env.BUCKET.get(INDEX_KEY);
    const idx = old ? JSON.parse(await old.text()) : { version: 2, orders: [] };
    idx.orders = [entry, ...idx.orders.filter(o => o.order !== entry.order)]
      .sort((a, b) => Date.parse(b.checkedAt) - Date.parse(a.checkedAt));
    idx.updatedAt = idx.orders[0].checkedAt;
    const put = await env.BUCKET.put(INDEX_KEY, JSON.stringify(idx),
      { onlyIf: old ? { etagMatches: old.etag } : { etagDoesNotMatch: '*' }, httpMetadata: { contentType: 'application/json' } });
    if (put) return true;
  }
  return false;
}

async function writeOrder(request, env, order, h) {
  if (request.headers.get('Origin') || !['verified-v1', 'verified-v2'].includes(request.headers.get('X-Nexus-Sync')) ||
      request.headers.get('Content-Type') !== 'application/json') return json(h, { error: 'WRITER_ONLY' }, 403);
  const len = Number(request.headers.get('Content-Length'));
  if (!len || len > MAX_BYTES) return json(h, { error: 'SIZE' }, 413);
  let v; try { v = await request.json(); } catch { return json(h, { error: 'JSON' }, 400); }
  const ok = order === LEGACY_ORDER && v?.version === 1 ? validLegacy(v) : validV2(v, order);
  if (!ok) return json(h, { error: 'SCHEMA' }, 422);
  const key = recordKey(order), old = await env.BUCKET.get(key), serialized = JSON.stringify(v);
  if (old) {
    const prior = await old.text();
    if (prior === serialized) return json(h, { status: 'UNCHANGED', etag: old.etag });
    if (Date.parse(JSON.parse(prior).checkedAt) >= Date.parse(v.checkedAt)) return json(h, { error: 'STALE_OR_CONFLICT' }, 409);
  }
  const put = await env.BUCKET.put(key, serialized,
    { onlyIf: old ? { etagMatches: old.etag } : { etagDoesNotMatch: '*' }, httpMetadata: { contentType: 'application/json' } });
  if (!put) return json(h, { error: 'CONCURRENT_UPDATE' }, 409);
  const indexed = await updateIndex(env, summary(v));
  return json(h, { status: 'STORED', etag: put.etag, indexed });
}

export async function handle(request, env, page) {
  const path = new URL(request.url).pathname, h = headers(request);
  if (path === '/') return request.method === 'GET' ? new Response(page(), { headers: { ...h, 'Content-Type': 'text/html; charset=utf-8' } }) : json(h, { error: 'METHOD' }, 405);
  if (request.method === 'OPTIONS' && request.headers.get('Origin') === panelOrigin) {
    return new Response(null, { status: 204, headers: { ...h, 'Access-Control-Allow-Methods': 'GET', 'Access-Control-Allow-Headers': 'If-None-Match' } });
  }
  if (!env.BUCKET) return json(h, { error: 'STORAGE_UNAVAILABLE' }, 503);
  if (path === BASE) {
    if (request.method !== 'GET') return json(h, { error: 'METHOD' }, 405);
    return (await readObject(env, INDEX_KEY, request, h)) || json(h, { version: 2, orders: [] });
  }
  const order = path.startsWith(BASE + '/') ? path.slice(BASE.length + 1) : '';
  if (!ORDER_RE.test(order)) return json(h, { error: 'UNKNOWN_POINT' }, 404);
  if (request.method === 'GET') return (await readObject(env, recordKey(order), request, h)) || json(h, { error: 'AWAITING_FIRST_VERIFIED_SYNC' }, 503);
  if (request.method === 'PUT') return writeOrder(request, env, order, h);
  return json(h, { error: 'METHOD' }, 405);
}

function page() {
  return `<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>NEXUS · Work-Order-Datenpunkt</title><style>body{font:1rem/1.6 system-ui;max-width:65rem;margin:3rem auto;padding:0 1.5rem;color:#172036}table{border-collapse:collapse;width:100%}td,th{text-align:left;border-bottom:1px solid #cbd5e1;padding:.3rem .5rem;overflow-wrap:anywhere}p{color:#475569}</style><main><h1>Work-Order-Datenpunkt</h1><p id="info" role="status">Daten werden abgerufen …</p><button id="refresh">Aktualisieren</button> <a href="${BASE}">Index-JSON</a><table><thead><tr><th>Auftrag</th><th>Schreiber</th><th>Geprüft</th><th>Review</th><th>Freigabe</th></tr></thead><tbody id="rows"></tbody></table></main><script>
  const rows=document.querySelector('#rows'),info=document.querySelector('#info'),button=document.querySelector('#refresh');
  function cell(t){const td=document.createElement('td');td.textContent=t;return td}
  async function read(){button.disabled=true;try{const r=await fetch('${BASE}',{cache:'no-cache'});if(!r.ok)throw Error('HTTP '+r.status);const idx=await r.json();
    rows.replaceChildren(...idx.orders.map(o=>{const tr=document.createElement('tr');tr.append(cell(o.order),cell(o.writer),cell(o.checkedAt),cell(o.review),cell(o.approval));return tr}));
    info.textContent=idx.orders.length+' Aufträge · Abruf '+new Date().toLocaleString('de-AT',{timeZone:'Europe/Vienna'})+' (Wien)';
    if(window.opener){const l=await fetch('${BASE}/${LEGACY_ORDER}',{cache:'no-cache'});if(l.ok)window.opener.postMessage({type:'nexus-work-order-receipt',value:await l.json()},'${panelOrigin}');
      window.opener.postMessage({type:'nexus-work-order-index',value:idx},'${panelOrigin}')}}
    catch(e){info.textContent='Datenpunkt nicht gelesen · '+e.message}finally{button.disabled=false}}
  button.onclick=read;read();
  </script></html>`;
}

export default { fetch: (request, env) => handle(request, env, page) };
