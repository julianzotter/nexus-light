const pointOrigin = 'https://nexus-work-sync.julianzotter.chatgpt.site';
const pointPath = '/api/v1/work-orders/WO-20261124-ID05-SYSTEMEVAL';
let pointRead = null, pointError = '', pointPending = null, pointWindow = null;
function isReceipt(v) {
  return v?.version === 1 && v.order === 'WO-20261124-ID05-SYSTEMEVAL' && Number.isFinite(Date.parse(v.checkedAt))
    && v.git?.repo === 'julianzotter/nexus-platform' && v.git?.pr === 129 && v.drive?.id === '1ekmdh6AIdLuOd35jpCq3kQhLlwze6CsP'
    && /^[a-f0-9]{40}$/.test(v.git.head) && /^[a-f0-9]{40}$/.test(v.git.targetSha) && /^[a-f0-9]{64}$/.test(v.drive.hash)
    && v.process && ['pr','commit','delivery','ack','review','approval'].every(k=>typeof v.process[k]==='string');
}
function repaintPoint() { const view=document.querySelector('.proof'); if(view && state.data) view.outerHTML=orderEvidenceView(); }
function applyPoint(v) {
  if(!isReceipt(v)) throw new Error('Ungültiger Datenbeleg');
  if(orderReceipt && Date.parse(v.checkedAt)<Date.parse(orderReceipt.checkedAt)) throw new Error('Älterer Beleg empfangen');
  orderReceipt=v; pointRead=new Date().toISOString(); pointError=''; repaintPoint();
}
function refreshPoint() {
  if(pointPending) return pointPending;
  pointPending=(async()=>{
    try {const res=await fetch(pointOrigin+pointPath,{credentials:'include',cache:'no-store',signal:AbortSignal.timeout(7500)});
      if(!res.ok || !res.headers.get('Content-Type')?.includes('application/json'))throw new Error('Geschützten Datenpunkt öffnen');
      await Promise.resolve(applyPoint(await res.json())); return true;
    } catch {pointError='Privaten Datenpunkt öffnen und anmelden. Ein vorhandener Beleg behält seinen Prüfzeitpunkt.';repaintPoint();return false;}
  })().finally(()=>{pointPending=null});
  return pointPending;
}
document.addEventListener('click',event=>{if(event.target.closest?.('#connectPoint')) pointWindow=window.open(pointOrigin+'/','nexusPrivatePoint');});
window.addEventListener('message',event=>{if(event.origin!==pointOrigin || !pointWindow || event.source!==pointWindow || event.data?.type!=='nexus-work-order-receipt')return;
  try{applyPoint(event.data.value)}catch{pointError='Ungültiger Datenpunktbeleg';repaintPoint();}
});

// v2: index of all work orders, revalidated every 20 s while the tab is visible (ETag -> 304 is cheap).
// Cross-origin read needs the owner session at the data point; without it the popup posts the index here.
const pointIndexPath = '/api/v1/work-orders';
let pointIndex = null, pointIndexRead = null, pointIndexError = '', pointIndexTimer = null;
function isIndex(v) {
  return v?.version === 2 && Array.isArray(v.orders) && v.orders.every(o => typeof o?.order === 'string' && Number.isFinite(Date.parse(o.checkedAt)));
}
function pointIndexView() {
  const head = '<div class="panel-head"><div><h2>Work Orders · privater Datenpunkt</h2><p>' +
    (pointIndex ? esc(pointIndex.orders.length + ' Aufträge · Stand ' + (pointIndex.updatedAt ? localTime(pointIndex.updatedAt) : 'offen') + ' · abgerufen ' + localTime(pointIndexRead) + ' · Aktualisierung alle 20 s') :
      esc(pointIndexError || 'Noch nicht abgerufen.')) + '</p></div></div>';
  const rows = (pointIndex?.orders || []).map(o => '<tr><td><b>' + esc(o.order) + '</b><small>' + esc(o.title || '') + '</small></td><td>' + esc(o.writer) +
    '</td><td>' + esc(localTime(o.checkedAt)) + '</td><td>' + esc(o.review) + '</td><td>' + esc(o.delivery) + '</td><td>' + esc(o.approval) + '</td></tr>').join('');
  return '<section class="panel point-index">' + head + (rows ? '<div class="table-wrap"><table><thead><tr><th>Auftrag</th><th>Schreiber</th><th>Geprüft</th><th>Review</th><th>Zustellung</th><th>Freigabe</th></tr></thead><tbody>' + rows + '</tbody></table></div>' : '') + '</section>';
}
function repaintIndex() {
  const view = document.querySelector('.point-index');
  // No index yet: the compact source-check panel already says "open the private data point"; no second empty panel.
  if (!pointIndex) { view?.remove(); return; }
  if (view) view.outerHTML = pointIndexView();
  else document.querySelector('.proof')?.insertAdjacentHTML('afterend', pointIndexView());
}
function applyIndex(v) {
  if (!isIndex(v)) throw new Error('Ungültiger Index');
  if (pointIndex?.updatedAt && v.updatedAt && Date.parse(v.updatedAt) < Date.parse(pointIndex.updatedAt)) return;
  pointIndex = v; pointIndexRead = new Date().toISOString(); pointIndexError = ''; repaintIndex();
}
async function refreshIndex() {
  if (document.hidden || !state.data) return;
  try {
    const res = await fetch(pointOrigin + pointIndexPath, { credentials: 'include', cache: 'no-cache', signal: AbortSignal.timeout(7500) });
    if (!res.ok || !res.headers.get('Content-Type')?.includes('application/json')) throw new Error();
    applyIndex(await res.json());
  } catch { pointIndexError = 'Index nicht lesbar: privaten Datenpunkt öffnen und anmelden. Letzter Stand bleibt sichtbar.'; repaintIndex(); }
}
window.addEventListener('message', event => {
  if (event.origin !== pointOrigin || !pointWindow || event.source !== pointWindow || event.data?.type !== 'nexus-work-order-index') return;
  try { applyIndex(event.data.value); } catch { pointIndexError = 'Ungültiger Index vom Datenpunkt'; repaintIndex(); }
});
window.addEventListener('hashchange', () => setTimeout(repaintIndex, 0));
document.addEventListener('visibilitychange', () => { if (!document.hidden) void refreshIndex(); });
pointIndexTimer = setInterval(refreshIndex, 20000);
setTimeout(refreshIndex, 1500);
