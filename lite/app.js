'use strict';
const by=id=>document.getElementById(id), node=(tag,t,cl)=>{const a=document.createElement(tag);a.textContent=String(t??'');if(cl)a.className=cl;return a;};
let running=false;
function card(name,value,description,warn){const b=node('div','','card');b.append(node('p',name),node('p',value,warn?'value warn':'value'),node('p',description));return b;}
function render(s){const f=s.feed||{},j=s.journal||{};by('cards').replaceChildren(
 card('Lokale Verbindung',s.runtime,'Nur lokaler Prozess'),
 card('Snapshot-Integrität',f.integrity||'NOT_VERIFIED',f.mode||f.reason||'Kein Feed',!f.sha256),
 card('Aktualität',f.state||'BLOCKED',f.source_as_of||'Kein Quellzeitpunkt',f.state!=='FRESH'),
 card('Transport',s.transport,'Hashgebunden an diesen Feed',s.transport!=='BYTE_READBACK_VERIFIED'),
 card('Empfänger-ACK',s.external_consumer_ack,'Getrennt von Transport und Freigabe',s.external_consumer_ack!=='SIGNED_ACK_RECORDED'),
 card('Freigabe',s.release,'GitHub-Schreiben deaktiviert',true));
 const a=(f.orders||[]).map(o=>{const r=node('tr','');for(const v of [o.id,o.role||'UNMAPPED',o.upstream_status])r.append(node('td',v));return r;});by('orders').replaceChildren(...a);if(!a.length){const r=node('tr','');const c=node('td','Keine verifizierte Projektion verfügbar.');c.colSpan=3;r.append(c);by('orders').append(r);}
 const proof=by('proof');proof.replaceChildren();for(const [k,v] of [['Quellzeit',f.source_as_of],['Prüfzeit',f.checked_at],['Quell-SHA',f.source_sha256],['Feed-SHA',f.sha256],['Quellcommit',f.commit],['Monitor-Zeit',f.current_delivery?.monitor_observed_at],['Monitor-Run',f.current_delivery?.run_id],['Provider',s.provider_live],['Journal',j.health],['Lokale Writebacks',j.writebacks],['Lokale Quittungen',j.local_acks]]){proof.append(node('dt',k),node('dd',v??'Nicht belegt'));}
 by('info').textContent=f.state==='FRESH'?'Snapshot aktuell nach Quellzeit. Keine Live-Provider-Aussage.':'Snapshot nicht aktuell oder nicht verfügbar. Kein neuer Writeback möglich.';
}
async function refresh(){if(running)return;running=true;const c=new AbortController(),timer=setTimeout(()=>c.abort(),4500);try{const r=await fetch('/api/status',{credentials:'omit',cache:'no-store',signal:c.signal});if(!r.ok)throw Error('HTTP '+r.status);render(await r.json());}catch{by('info').textContent='Lokale Verbindung nicht bestätigt.';by('cards').replaceChildren();by('proof').replaceChildren();by('orders').replaceChildren();}finally{clearTimeout(timer);running=false;}}
by('refresh').addEventListener('click',refresh);refresh();setInterval(()=>{if(!document.hidden)refresh();},15000);
