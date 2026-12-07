// node --test apps/control-panel/workorder-api/server/index.test.mjs  (no network, mocked R2)
import test from 'node:test';
import assert from 'node:assert/strict';
import worker, { handle, LEGACY_ORDER, panelOrigin, validV2 } from './index.js';

function bucket() {
  const store = new Map(); let n = 0;
  const obj = (k) => { const v = store.get(k); return v && { body: v.text, etag: v.etag, httpEtag: `"${v.etag}"`, text: async () => v.text }; };
  return { store, get: async k => obj(k) || null,
    put: async (k, text, { onlyIf } = {}) => {
      const cur = store.get(k);
      if (onlyIf?.etagMatches && cur?.etag !== onlyIf.etagMatches) return null;
      if (onlyIf?.etagDoesNotMatch === '*' && cur) return null;
      const etag = 'e' + (++n); store.set(k, { text, etag }); return { etag };
    } };
}
const URL0 = 'https://nexus-work-sync.julianzotter.chatgpt.site/api/v1/work-orders';
const req = (path, init = {}) => new Request(URL0 + path, init);
const put = (order, body, extra = {}) => { const s = JSON.stringify(body);
  return req('/' + order, { method: 'PUT', body: s, headers: { 'Content-Type': 'application/json', 'Content-Length': String(s.length), 'X-Nexus-Sync': 'verified-v2', ...extra } }); };
const v2 = (order, checkedAt = '2026-11-29T10:00:00Z') => ({ version: 2, order, writer: 'ID06', checkedAt, title: 'Test',
  git: { repo: 'julianzotter/nexus-platform', branch: 'main', head: 'a'.repeat(40), status: 'MERGED', pr: 136 },
  process: { pr: 'MERGED', delivery: 'NOT_OBSERVED', ack: 'NOT_OBSERVED', review: 'PENDING', approval: 'OPEN' } });
const env = () => ({ BUCKET: bucket() });

test('v2 write, index and ETag revalidation', async () => {
  const e = env(), order = 'WO-20261129-ID06-PANEL';
  let r = await worker.fetch(put(order, v2(order)), e);
  assert.equal(r.status, 200); assert.equal((await r.json()).indexed, true);
  r = await worker.fetch(req(''), e); const etag = r.headers.get('ETag');
  const idx = await r.json(); assert.equal(idx.orders[0].order, order); assert.equal(idx.orders[0].writer, 'ID06');
  r = await worker.fetch(req('', { headers: { 'If-None-Match': etag } }), e); assert.equal(r.status, 304);
  r = await worker.fetch(req('/' + order), e); assert.equal((await r.json()).title, 'Test');
});

test('stale, browser and schema writes are refused', async () => {
  const e = env(), order = 'WO-20261129-ID06-PANEL';
  await worker.fetch(put(order, v2(order)), e);
  assert.equal((await worker.fetch(put(order, v2(order, '2026-11-29T09:00:00Z')), e)).status, 409);
  assert.equal((await worker.fetch(put(order, v2(order), { Origin: panelOrigin }), e)).status, 403);
  assert.equal((await worker.fetch(put(order, { ...v2(order), writer: 'ID09' }), e)).status, 422);
  assert.equal((await worker.fetch(put('WO-x', v2('WO-x')), e)).status, 404);
  const big = { ...v2(order, '2026-11-29T11:00:00Z'), title: 'x'.repeat(9000) };
  assert.equal((await worker.fetch(put(order, big), e)).status, 413);
});

test('index keeps one entry per order, newest first', async () => {
  const e = env();
  await worker.fetch(put('WO-20261129-ID06-AA', v2('WO-20261129-ID06-AA', '2026-11-29T10:00:00Z')), e);
  await worker.fetch(put('WO-20261129-ID03-BB', { ...v2('WO-20261129-ID03-BB', '2026-11-29T12:00:00Z'), writer: 'ID03' }), e);
  await worker.fetch(put('WO-20261129-ID06-AA', v2('WO-20261129-ID06-AA', '2026-11-29T13:00:00Z')), e);
  const idx = await (await worker.fetch(req(''), e)).json();
  assert.deepEqual(idx.orders.map(o => o.order), ['WO-20261129-ID06-AA', 'WO-20261129-ID03-BB']);
  assert.equal(idx.updatedAt, '2026-11-29T13:00:00Z');
});

test('CORS only for the panel origin, legacy order still routed', async () => {
  const e = env();
  let r = await worker.fetch(req('/' + LEGACY_ORDER, { headers: { Origin: panelOrigin } }), e);
  assert.equal(r.status, 503); assert.equal(r.headers.get('Access-Control-Allow-Origin'), panelOrigin);
  r = await worker.fetch(req('', { headers: { Origin: 'https://evil.example' } }), e);
  assert.equal(r.headers.get('Access-Control-Allow-Origin'), null);
  assert.ok(!validV2({ ...v2('WO-20261129-ID06-AA'), git: undefined }, 'WO-20261129-ID06-AA'));
  assert.equal((await handle(req(''), {}, () => '')).status, 503);
});
