"use strict";
// NEXUS Control Panel (local). Two modes, one renderer:
//  http://127.0.0.1:8770/panel  -> live: initial GET /api/panel, then push stream (fetch + SSE parsing), fallback polling with ETag
//  file:///G:/.../NEXUS-CONTROL-PANEL.html -> snapshot: loads panel_snapshot.js (written by the single writer), reloads every 30 s
// textContent only; token stays in sessionStorage (same key as the Control Tower).
(function () {
  const KEY = "nexus_tower_token", LIVE_URL = "http://127.0.0.1:8770/panel";
  const FILE_MODE = location.protocol === "file:";
  const LIGHT = { GREEN: "Grün · belegt", YELLOW: "Gelb · wartet", RED: "Rot · Problem", GREY: "Grau · unbekannt" };
  const ORDER_LIGHT = { GREEN: "green", YELLOW: "yellow", RED: "red" };
  const $ = (id) => document.getElementById(id);
  const el = (tag, text, cls) => { const e = document.createElement(tag); if (text != null) e.textContent = String(text); if (cls) e.className = cls; return e; };
  const ui = { view: sessionStorage.getItem("nexus_panel_view") || "overview", state: null, mode: "off", q: "", light: "ALL", sort: null, etag: "" };
  let token = "";

  const fmt = (t) => { const d = new Date(t); return isFinite(d) ? d.toLocaleString("de-AT", { timeZone: "Europe/Vienna" }) : "—"; };
  const ageTxt = (t) => { const s = Math.round((Date.now() - new Date(t)) / 1000); if (!isFinite(s)) return "—"; return s < 90 ? s + " s" : s < 5400 ? Math.round(s / 60) + " min" : Math.round(s / 3600) + " h"; };
  const pill = (light, text) => el("span", text || LIGHT[light] || light, "pill " + (ORDER_LIGHT[light] || "grey"));
  const link = (url, text) => { if (!url) return el("span", text); const a = el("a", text); a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer"; return a; };

  // ------------------------------------------------------------ data in
  function accept(state) {
    if (!state || !state.content_sha256) return;
    ui.state = state; render();
  }
  async function api(path, opt = {}) {
    const headers = { Authorization: "Bearer " + token, ...(opt.headers || {}) };
    const r = await fetch(path, { ...opt, headers, cache: "no-store" });
    if (r.status === 401) { $("login").classList.remove("hidden"); throw new Error("401"); }
    return r;
  }
  async function poll() {
    try {
      const r = await api("/api/panel", { headers: ui.etag ? { "If-None-Match": ui.etag } : {} });
      if (r.status === 200) { ui.etag = r.headers.get("ETag") || ""; accept(await r.json()); }
      if (ui.mode !== "live") setMode("poll");
    } catch (e) { setMode("off"); }
  }
  async function stream() {
    try {
      const r = await api("/api/panel/stream");
      if (!r.ok || !r.body) throw new Error("HTTP " + r.status);
      setMode("live");
      const reader = r.body.getReader(), dec = new TextDecoder(); let buf = "";
      for (;;) {
        const { value, done } = await reader.read(); if (done) break;
        buf += dec.decode(value, { stream: true });
        let i; while ((i = buf.indexOf("\n\n")) >= 0) { handleEvent(buf.slice(0, i)); buf = buf.slice(i + 2); }
      }
    } catch (e) { /* fall through to reconnect */ }
    setMode("poll"); setTimeout(stream, 5000);
  }
  function handleEvent(block) {
    const ev = (block.match(/^event: (.*)$/m) || [])[1], data = (block.match(/^data: (.*)$/m) || [])[1];
    if (!data) return;
    const obj = JSON.parse(data);
    if (ev === "state") accept(obj);
    else if (ev === "tick" && ui.state) { ui.state.generated_at = obj.generated_at; renderMeta(); }
  }
  function setMode(m) {
    ui.mode = m;
    const c = $("conn"); c.className = "conn " + m;
    c.textContent = { live: "LIVE · Push", poll: "Polling 20 s", off: "getrennt", snap: "Snapshot · Datei" }[m];
  }
  function startFileMode() {
    setMode("snap"); $("refresh").textContent = "Live öffnen";
    const s = document.createElement("script"); s.src = "panel_snapshot.js?" + Date.now();
    s.onload = () => accept(window.NEXUS_PANEL_SNAPSHOT);
    s.onerror = () => { $("meta").textContent = "panel_snapshot.js fehlt – lokaler Stack noch nicht gelaufen oder export_dir nicht gesetzt."; };
    document.body.append(s);
    setTimeout(() => location.reload(), 30000);
  }
  function startHttpMode() {
    const m = location.hash.match(/[#&]t=([0-9a-f]{32,})/);
    if (m) { sessionStorage.setItem(KEY, m[1]); history.replaceState(null, "", location.pathname); }
    token = sessionStorage.getItem(KEY) || "";
    if (!token) { $("login").classList.remove("hidden"); return; }
    poll(); stream(); setInterval(() => { if (ui.mode !== "live" && !document.hidden) poll(); }, 20000);
  }
  // ------------------------------------------------------------ render
  function renderMeta() {
    const s = ui.state; if (!s) return;
    const o = $("overall"); o.className = "light " + (ORDER_LIGHT[s.overall] || "grey"); o.textContent = LIGHT[s.overall] || s.overall;
    const old = (Date.now() - new Date(s.generated_at)) / 1000 > 120;
    $("meta").textContent = `Gesammelt ${fmt(s.generated_at)} (Wien) · vor ${ageTxt(s.generated_at)}${old ? " · VERALTET" : ""} · SHA-256 ${s.content_sha256.slice(0, 12)} · ${s.writer}`;
  }
  function table(cols, rows, key) {
    const t = el("table"), head = el("tr");
    cols.forEach(([label, getter], idx) => {
      const th = el("th", label + (ui.sort && ui.sort.key === key && ui.sort.idx === idx ? (ui.sort.dir > 0 ? " ▲" : " ▼") : ""));
      th.addEventListener("click", () => { ui.sort = { key, idx, dir: ui.sort && ui.sort.idx === idx && ui.sort.key === key ? -ui.sort.dir : 1 }; render(); });
      head.append(th);
    });
    const thead = el("thead"); thead.append(head); t.append(thead);
    let data = rows.slice();
    if (ui.sort && ui.sort.key === key) {
      const g = cols[ui.sort.idx][2] || ((r) => String(cols[ui.sort.idx][1](r).textContent ?? cols[ui.sort.idx][1](r)));
      data.sort((a, b) => String(g(a)).localeCompare(String(g(b)), "de", { numeric: true }) * ui.sort.dir);
    }
    const tb = el("tbody");
    for (const r of data) { const tr = el("tr"); for (const [, getter] of cols) { const td = el("td"); const v = getter(r); td.append(v instanceof Node ? v : el("span", v ?? "")); tr.append(td); } tb.append(tr); }
    t.append(tb); return t;
  }
  function card(title, ...children) { const c = el("section", null, "card"); c.append(el("h2", title), ...children); return c; }
  function kpi(label, value, light) { const k = el("div", null, "kpi " + (ORDER_LIGHT[light] || "grey")); k.append(el("span", label, "muted"), el("b", value)); return k; }

  function viewOverview(s) {
    const orders = (s.sources.control.data || {}).orders || [];
    const count = (l) => orders.filter((o) => o.state === l).length;
    const gh = s.sources.github.data || {};
    const k = el("div", null, "kpis");
    k.append(kpi("Gesamt", LIGHT[s.overall], s.overall), kpi("Blocker", s.blockers.length, s.blockers.some((b) => b.light === "RED") ? "RED" : s.blockers.length ? "YELLOW" : "GREEN"),
      kpi("WO Rot / Gelb / Grün", `${count("RED")} / ${count("YELLOW")} / ${count("GREEN")}`, count("RED") ? "RED" : "YELLOW"),
      kpi("Workflows rot", gh.failing ?? "?", gh.failing ? "RED" : gh.failing === 0 ? "GREEN" : "GREY"),
      kpi("Offene PRs", (gh.pulls || []).length, "YELLOW"),
      kpi("Ledger pending", ((s.sources.ledger.data || {}).count) ?? "?", ((s.sources.ledger.data || {}).count) ? "YELLOW" : "GREEN"));
    const blk = table([["Ampel", (b) => pill(b.light), (b) => b.light], ["Bereich", (b) => link(b.url, b.area)], ["Grund", (b) => b.reason],
      ["Wer", (b) => b.owner], ["Lösung", (b) => fixCell(b.fix)], ["Seit", (b) => b.since ? fmt(b.since) : "—"]], s.blockers, "blk");
    const proj = table([["Projekt", (p) => p.title], ["Ampel", (p) => pill(p.state), (p) => p.state], ["Freigabe", (p) => p.release], ["Stand", (p) => p.summary]],
      (s.sources.control.data || {}).projects || [], "proj");
    return [k, card("Blocker (Rot zuerst)", blk), card("Projekte · Stand control-data " + (s.sources.control.as_of ? fmt(s.sources.control.as_of) : "—"), proj)];
  }
  function fixCell(fix) {
    const w = el("span"); w.append(el("span", fix + " "));
    const cmd = (fix.match(/python [^,]+/) || [])[0];
    if (cmd && navigator.clipboard) { const b = el("button", "kopieren"); b.type = "button"; b.addEventListener("click", () => navigator.clipboard.writeText(cmd.trim())); w.append(b); }
    return w;
  }
  function viewOrders(s) {
    const all = (s.sources.control.data || {}).orders || [];
    const tools = el("div", null, "tools"), q = el("input"); q.placeholder = "Suche (ID, Projekt, Titel, Bearbeiter) …"; q.value = ui.q;
    q.addEventListener("input", () => { ui.q = q.value; renderBody(); setTimeout(() => { const n = document.querySelector(".tools input"); n.focus(); n.setSelectionRange(ui.q.length, ui.q.length); }); });
    tools.append(q);
    for (const l of ["ALL", "RED", "YELLOW", "GREEN"]) { const b = el("button", l === "ALL" ? "Alle" : LIGHT[l], "chip" + (ui.light === l ? " on" : "")); b.type = "button"; b.addEventListener("click", () => { ui.light = l; render(); }); tools.append(b); }
    const ql = ui.q.toLowerCase();
    const rows = all.filter((o) => (ui.light === "ALL" || o.state === ui.light) && (!ql || JSON.stringify(o).toLowerCase().includes(ql)));
    const t = table([["ID", (o) => o.id], ["Prio", (o) => o.prio], ["Ampel", (o) => pill(o.state), (o) => o.state], ["Titel", (o) => o.title],
      ["Ersteller → Bearbeiter", (o) => `${o.creator} → ${o.assignee}`], ["ACK", (o) => o.ack], ["Nächster Schritt", (o) => o.next]], rows, "wo");
    const dp = s.sources.datapoint, idx = ((dp.data || {}).orders) || [];
    const dpBody = dp.status === "OK" ? table([["Auftrag", (o) => o.order], ["Schreiber", (o) => o.writer], ["Geprüft", (o) => fmt(o.checkedAt), (o) => o.checkedAt],
      ["Review", (o) => o.review], ["Freigabe", (o) => o.approval], ["Zustellung", (o) => o.delivery]], idx, "dp") : el("p", `Datenpunkt: ${dp.status} · ${dp.reason}`, "muted");
    return [card(`Work Orders (control-data) · ${rows.length}/${all.length}`, tools, t), card("Work-Order-Datenpunkt (Index v2)", dpBody)];
  }
  function viewGithub(s) {
    const g = s.sources.github; if (g.status !== "OK") return [card("GitHub", el("p", `${g.status} · ${g.reason}`, "muted"))];
    const d = g.data;
    const pr = table([["PR", (p) => link(p.url, "#" + p.number), (p) => p.number], ["Titel", (p) => p.title], ["Branch", (p) => p.branch],
      ["CI", (p) => pill(p.ci, p.ci + " · " + p.checks), (p) => p.ci], ["Aktualisiert", (p) => fmt(p.updated_at), (p) => p.updated_at]], d.pulls, "pr");
    const wf = table([["Workflow", (w) => link(w.url, w.name), (w) => w.name], ["Ergebnis", (w) => pill(w.conclusion === "success" ? "GREEN" : w.conclusion === "failure" ? "RED" : "YELLOW", w.conclusion || w.status), (w) => w.conclusion],
      ["Grund (Job-Log)", (w) => w.reasons.join(", ") || "—"], ["Lauf", (w) => fmt(w.created_at), (w) => w.created_at]], d.workflows, "wf");
    return [card(`Offene Pull Requests · ${d.pulls.length}`, pr), card(`Workflows auf main (letzter Lauf) · ${d.failing} rot`, wf)];
  }
  function viewSources(s) {
    const rows = Object.entries(s.sources).map(([name, v]) => ({ name, ...v }));
    return [card("Quellen", table([["Quelle", (r) => r.name], ["Status", (r) => pill(r.light, r.status), (r) => r.status], ["Grund", (r) => r.reason || "—"],
      ["Geprüft", (r) => fmt(r.checked_at)], ["Datenalter", (r) => r.as_of ? ageTxt(r.as_of) : "—"], ["Details", (r) => r.path || r.url || r.repo || "—"]], rows, "src")),
      card("Regeln", el("p", "Grau = keine Evidenz (Token fehlt, Pfad fehlt). Gelb = veraltet/wartet. Rot = Quelle blockiert oder Workflow rot. Gesamt = schlechtester Wert. Ein Hash ändert sich nur bei Inhaltsänderung; nur dann wird ins Drive exportiert.", "muted"))];
  }
  function viewLedger(s) {
    const l = s.sources.ledger, list = ((l.data || {}).pending) || [];
    const ul = el("ul"); list.forEach((p) => ul.append(el("li", p)));
    return [card(`LEDGER-PENDING · ${list.length}`, list.length ? ul : el("p", l.status === "OK" ? "Keine offenen Ledger-Nummern im lokalen Repo-Klon." : `${l.status} · ${l.reason}`, "muted"))];
  }
  const VIEWS = { overview: viewOverview, orders: viewOrders, github: viewGithub, sources: viewSources, ledger: viewLedger };
  function renderBody() { if (ui.state) $("view").replaceChildren(...VIEWS[ui.view](ui.state)); }
  function render() { renderMeta(); renderBody(); }

  // ------------------------------------------------------------ wiring
  $("tabs").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-view]"); if (!b) return;
    ui.view = b.dataset.view; sessionStorage.setItem("nexus_panel_view", ui.view); document.querySelectorAll("#tabs button").forEach((x) => x.classList.toggle("on", x === b)); renderBody();
  });
  $("refresh").addEventListener("click", async () => {
    if (FILE_MODE) { window.open(LIVE_URL, "_blank", "noopener"); return; }
    try { await api("/api/panel/refresh", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }); } catch (e) { /* shown by mode */ }
  });
  $("tokbtn").addEventListener("click", () => { token = $("tok").value.trim(); sessionStorage.setItem(KEY, token); $("login").classList.add("hidden"); startHttpMode(); });
  document.querySelectorAll("#tabs button").forEach((x) => x.classList.toggle("on", x.dataset.view === ui.view));
  setInterval(renderMeta, 5000);
  if (FILE_MODE) startFileMode(); else startHttpMode();
})();
