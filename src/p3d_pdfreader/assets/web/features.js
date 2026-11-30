/* P3D PDF Reader Web - Funktionen wie in der Desktop-App (1.0.67): Pruefytypen, Projektspalten, Importliste, 2TAG,
   Multi-Tag, Multi-Ansicht, Kommentare, "wie angezeigt", Tabellenkomfort. Wird vor app.js geladen und nutzt dessen
   Namen erst beim Aufruf. Zeilen und PDFs erzeugt der Server (core); hier wird nur angezeigt. */
"use strict";

const MULTI_VISIBLE = 6;                     // Vergleichsfelder gleichzeitig (wie Desktop: 3 x 2)
const SCAN_LABELS = ["Ersteller", "Checked", "Rev", "Rev-Datum", "Rev-Text"];
const linkActive = () => !!(state.info.link && state.info.link.link2);
const linked = () => !!(state.info.link && state.info.link.linked);
const projectMode = () => !!state.info.project_mode;
const saveView = () => store.set("view", state.view);
const clip = (v, max = 200) => String(v ?? "").slice(0, max);

// ---- Gemeinsame Einstellungen anzeigen -----------------------------------------------------------------------
function applyInfo(info) {
  state.info = info;
  for (const [k, list] of [["review_values", state.reviewValues], ["change_values", state.changeValues],
    ["review_faulty", state.reviewFaulty], ["review_accepted", state.reviewAccepted]])
    if (Array.isArray(info[k])) list.splice(0, list.length, ...info[k]);
  const link = info.link || {}, parts = [];
  if (info.project) parts.push(`Projekt: ${info.project}${info.project_mode ? " (Projektmodus)" : ""}`);
  parts.push(link.source ? `Importliste: ${link.source.split(/[\\/]/).pop()} (${link.rows} Zeilen, Datenlink 2 ${link.link2 ? "aktiv" : "inaktiv"})` : "Keine Importliste");
  if (info.tag_edit) parts.push(`Zeichen ersetzt: ${info.tag_edit}`);
  $("#sharedInfo").textContent = parts.join(" · ");
  $("#sharedInfo").title = parts.join("\n") + "\nEinstellen in der Desktop-App am Server-PC.";
  const join = $("#joinMode");
  join.innerHTML = Object.entries(info.join_modes || {}).map(([k, t]) => `<option value="${k}">${esc(t)}</option>`).join("");
  join.value = state.view.join;
  join.disabled = !linked();
  $$("[data-link]").forEach(b => { if (b !== join) b.disabled = !linkActive(); });
  $$("[data-cmd=linkCols]").forEach(b => (b.disabled = !linked()));
  $$("[data-cmd=linkReview]").forEach(b => (b.disabled = !linkActive()));
  paintToggles();
}

function paintToggles() {
  const on = { twoTag: state.view.two_tag, linkCols: state.view.link_cols && linked(), showRemoved: state.view.removed,
    scanCols: state.scanCols, reviewTable: state.reviewTable, notes: state.notesOn, faults: state.faultsOnly };
  for (const [cmd, value] of Object.entries(on)) $$(`[data-cmd=${cmd}]`).forEach(b => b.classList.toggle("on", !!value));
  $("#typesText").textContent = state.view.exclude.length ? "Prüftypen: gefiltert" : "Prüftypen: alle";
}

// ---- Spalten ----------------------------------------------------------------------------------------------------
const checkCols = () => projectMode() ? ["Projekt-Prüfung", "Projekt-Hinweis"].map((label, i) => ({
  key: "c:" + i, label, width: i ? 220 : 130, get: r => (r.check || [])[i] || "" })) : [];
const importCols = () => linked() && state.view.link_cols ? state.info.link.columns.map((label, i) => ({
  key: "i:" + i + ":" + label, label, imp: true, width: i ? 130 : 56, num: !i,
  get: r => (r.imp || [])[i] ?? "" })) : [];
const tagCell = c => c.key !== "tag" ? c : { ...c, get: r => r.shown ?? r.tag,
  cls: r => dismissed(r) ? "" : r.multi ? "dirty multi" : r.rule_fault ? "dirty" : "", tip: r => r.multi || (r.rule_fault ? (r.check || [])[1] : "") };

function allTagColumns() {
  const scan = state.scanCols ? SCAN_LABELS.map((label, i) => ({ key: "s:" + i, label, width: 96, get: r => (r.scan || [])[i] || "" })) : [];
  const base = tagCols.slice(0, 4).map(tagCell);
  return [...base, ...checkCols(), ...auditCols(), ...scan, ...importCols()];
}

// Gemerkte Auswahl und Reihenfolge je Tabelle (nur dieser Browser)
function arranged(name, cols) {
  const saved = store.get("cols." + name, null);
  if (!saved) return cols;
  const rank = c => { const i = saved.order.indexOf(c.label); return i < 0 ? saved.order.length + cols.indexOf(c) : i; };
  return [...cols].sort((a, b) => rank(a) - rank(b)).filter(c => !saved.hidden.includes(c.label));
}

function applyColumns() {
  tblTags.setColumns(arranged("tags", allTagColumns()));
  const base = allCols.filter(c => c.key !== "pdf").map(tagCell);
  const at = base.findIndex(c => c.key === "pages") + 1;
  tblAll.setColumns([...base.slice(0, at), ...checkCols(), ...base.slice(at), allCols[allCols.length - 1]]);
}

function columnsDialog() {
  const cols = allTagColumns();
  const saved = store.get("cols.tags", { order: [], hidden: [] });
  const rank = c => { const i = saved.order.indexOf(c.label); return i < 0 ? saved.order.length + cols.indexOf(c) : i; };
  const list = [...cols].sort((a, b) => rank(a) - rank(b));
  const m = modal(`<h2>Spalten der Tag-Tabelle</h2><div class="col-list">${list.map(c => `<div class="col">
      <label><input type="checkbox" value="${esc(c.label)}" ${saved.hidden.includes(c.label) ? "" : "checked"}> ${esc(c.label)}</label>
      <button class="tb" data-move="-1" title="Nach oben">▲</button><button class="tb" data-move="1" title="Nach unten">▼</button></div>`).join("")}</div>
    <div class="buttons"><button class="btn" id="cReset">Zurücksetzen</button><button class="btn" id="cClose">Abbrechen</button>
      <button class="btn primary" id="cOk">Übernehmen</button></div>`);
  $$("[data-move]", m).forEach(b => (b.onclick = () => {
    const row = b.closest(".col"), other = +b.dataset.move < 0 ? row.previousElementSibling : row.nextElementSibling;
    if (other) +b.dataset.move < 0 ? other.before(row) : other.after(row);
  }));
  $("#cReset", m).onclick = () => { store.set("cols.tags", null); closeModal(); applyColumns(); };
  $("#cClose", m).onclick = closeModal;
  $("#cOk", m).onclick = () => {
    const boxes = $$(".col input", m);
    store.set("cols.tags", { order: boxes.map(b => b.value), hidden: boxes.filter(b => !b.checked).map(b => b.value) });
    closeModal(); applyColumns();
  };
}

// Spalten der Reviewtabelle an PDF-Kopien: so wie die Tag-Tabelle eingestellt ist
function tableSpec() {
  return state.reviewTable ? tblTags.cols.map(c => ({ label: c.label, width: c.width || 100, imp: !!c.imp })) : false;
}

// Nach Aenderung einer Ansichtswahl alles neu holen
async function reload() {
  if (OFFLINE) { applyColumns(); tblTags.refresh(); tblAll.refresh(); return; }
  if (pendingCount()) await saveAudit(true);
  applyInfo(await getJson("info"));
  applyColumns();
  state.allTags = null;
  if (state.file) {
    state.tags = await getJson(`files/${state.file.id}/tags`);
    tblTags.setRows(state.tags);
    state.nav = null; viewer.setMarks(null); viewer.setInfo("");
    markReviewInViewer();
    await refreshNotes();
  }
  if ($("#sheet-all").classList.contains("active")) await loadAllTags();
  if ($("#sheet-link").classList.contains("active")) await loadLinkReview();
}

function setTags(tags) {
  state.tags = tags; tblTags.setRows(tags); state.allTags = null; markReviewInViewer();
}

// ---- Prueftypen ----------------------------------------------------------------------------------------------------
async function typesDialog() {
  if (!state.files.length) return status("Noch keine PDFs eingelesen.");
  const types = await getJson("types");
  const m = modal(`<h2>Prüftypen</h2><div class="note">Nur angehakte Typen werden geprüft: Tabellen, Viewer, Redline, Multi-Tag-PDF,
      Review und Export. Gilt nur für diesen Browser. Doppelklick auf eine Zeile = nur dieser Typ.</div>
    <table class="types"><tr><th>Prüfen</th><th>Typ</th><th>Anzahl Tags</th><th>PDFs</th></tr>${types.map(t => `
      <tr data-type="${esc(t.type)}"><td><input type="checkbox" value="${esc(t.type)}" ${state.view.exclude.includes(t.type) ? "" : "checked"}></td>
      <td>${esc(t.type)}</td><td>${t.tags}</td><td>${t.pdfs}</td></tr>`).join("")}</table>
    <div class="buttons"><button class="btn" id="tAll">Alle</button><button class="btn" id="tNone">Keine</button>
      <button class="btn" id="tClose">Abbrechen</button><button class="btn primary" id="tOk">Übernehmen</button></div>`);
  const boxes = $$("input", m);
  const check = () => ($("#tOk", m).disabled = !boxes.some(b => b.checked));
  boxes.forEach(b => (b.onchange = check));
  $("#tAll", m).onclick = () => { boxes.forEach(b => (b.checked = true)); check(); };
  $("#tNone", m).onclick = () => { boxes.forEach(b => (b.checked = false)); check(); };
  $$("tr[data-type]", m).forEach(tr => (tr.ondblclick = () => { boxes.forEach(b => (b.checked = b.value === tr.dataset.type)); check(); }));
  $("#tClose", m).onclick = closeModal;
  $("#tOk", m).onclick = () => {
    state.view.exclude = boxes.filter(b => !b.checked).map(b => b.value);
    saveView(); closeModal(); run(reload);
  };
  check();
}

// ---- Review Importliste -------------------------------------------------------------------------------------------
let tblLink = null;
async function loadLinkReview() {
  const data = await getJson("linkreview");
  const cols = data.headers.map((label, i) => ({ key: "l" + i, label, width: i < 3 ? 190 : 120, get: r => r.v[i] }));
  if (!tblLink) tblLink = new Table($("#tblLink"), { columns: cols, key: r => r.n, empty: "Keine Zeilen",
    onActivate: r => { const f = state.files.find(x => x.name === r.v[1]); if (f && r.v[4]) gotoTag(f.id, r.v[3], r.v[4]); else status("Zu dieser Zeile gibt es keine Fundstelle."); } });
  tblLink.setColumns(cols);
  tblLink.setRows(data.rows.map((v, n) => ({ v, n })), false);
  $("#linkNote").textContent = Object.entries(data.summary).map(([k, v]) => `${k}: ${v}`).join(" · ");
}

// ---- Excel wie angezeigt ----------------------------------------------------------------------------------------
function excelView(table, title) {
  const view = table ? table.view.filter(r => !dismissed(r)) : [];     // „Nicht relevant“ steht nicht in der Liste
  if (!view.length) return status("Keine Zeilen für Excel.");
  const marks = [];
  view.forEach((r, i) => table.cols.forEach((c, j) => {
    if ((c.cls && c.cls(r).includes("dirty")) || (r.duplicate && !dismissed(r))) marks.push([i, j]);
  }));
  const rows = view.map(r => table.cols.map(c => c.num ? table.value(r, c) : table.text(r, c)));
  run(() => download("table", { title, headers: table.cols.map(c => c.label), widths: table.cols.map(c => c.width || 100), rows, marks }, "Excel wie angezeigt"));
}

// ---- Zeilen: Menue, Kopieren, Einfuegen -----------------------------------------------------------------------------
function closeMenu() { $$(".menu").forEach(m => m.remove()); }
function menu(x, y, items) {
  closeMenu();
  const el = document.createElement("div");
  el.className = "menu";
  for (const item of items) {
    if (!item) { el.appendChild(document.createElement("hr")); continue; }
    const b = Object.assign(document.createElement("button"), { textContent: item[0], disabled: item[2] === false });
    b.onclick = () => { closeMenu(); item[1](); };
    el.appendChild(b);
  }
  document.body.appendChild(el);
  el.style.left = Math.min(x, window.innerWidth - el.offsetWidth - 4) + "px";
  el.style.top = Math.min(y, window.innerHeight - el.offsetHeight - 4) + "px";
}

const selectionText = () => {
  const rows = tblTags.selected();
  if (rows.length === 1) return String(tblTags.text(rows[0], tblTags.cols[tblTags.currentCol]));
  return rows.map(r => tblTags.cols.map(c => tblTags.text(r, c)).join("\t")).join("\n");
};

function setCell(row, col, value) {
  if (!col || !col.edit || row.na || row.removed) return 0;
  if (col.options && !col.options.includes(value)) return 0;
  if (String((row.audit || {})[col.edit] || "") === value) return 0;
  editAudit(row, col.edit, value);
  return 1;
}

function pasteText(text) {
  const block = text.replace(/\r/g, "").replace(/\n$/, "").split("\n").map(l => l.split("\t"));
  const rows = tblTags.selected();
  if (!rows.length) return;
  let n = 0;
  if (block.length === 1 && block[0].length === 1) {
    for (const r of rows) n += setCell(r, tblTags.cols[tblTags.currentCol], block[0][0]);
  } else {
    const start = tblTags.view.indexOf(rows[0]);
    block.forEach((line, i) => line.forEach((value, j) => {
      const r = tblTags.view[start + i];
      if (r) n += setCell(r, tblTags.cols[tblTags.currentCol + j], value);
    }));
  }
  status(n ? `${n} Zelle(n) eingefügt – „Review speichern“ oder Strg+S.` : "Einfügen wirkt nur auf die Review-Spalten.");
}
const clearCells = () => {
  let n = 0;
  for (const r of tblTags.selected()) n += setCell(r, tblTags.cols[tblTags.currentCol], "");
  if (n) status(`${n} Zelle(n) geleert – „Review speichern“ oder Strg+S.`);
};

async function removeRows(removed) {
  const pairs = tblTags.selected().filter(r => !r.na && !!r.removed !== removed).map(r => [r.type, r.tag]);
  if (!pairs.length || !state.file) return;
  if (removed && !window.confirm(`${pairs.length} Zeile(n) aus dem Review nehmen? Wird sofort gespeichert; die PDF bleibt unverändert.`)) return;
  await saveAudit(true);
  const res = await postJson("remove", { id: state.file.id, pairs, removed });
  setTags(res.tags);
  status(`${res.changed} Zeile(n) ${removed ? "aus dem Review genommen" : "wiederhergestellt"}.`);
}

async function autofill() {
  if (!needFile()) return;
  await saveAudit(true);
  const user = auditUser(), id = state.file.id;
  const dry = await postJson("autofill", { id, user });
  if (!dry.changed) return status("Autofill OK: keine OK-Werte zum Ausfüllen.");
  if (!window.confirm(`Autofill OK: ${dry.changed} Tag(s) ausfüllen und speichern?`)) return;
  const res = await postJson("autofill", { id, user, apply: true });
  setTags(res.tags);
  status(`Autofill OK: ${res.changed} Tag(s) gespeichert.`);
}

function tagMenu(e) {
  if (!e.target.closest(".t-row")) return;
  e.preventDefault();
  const rows = tblTags.selected(), col = tblTags.cols[tblTags.currentCol], row = tblTags.current;
  const editable = !OFFLINE && !!(col && col.edit);
  const copy = () => navigator.clipboard ? navigator.clipboard.writeText(selectionText()) : (tblTags.el.focus(), document.execCommand("copy"));
  menu(e.clientX, e.clientY, [
    ["Kopieren (Strg+C)", copy],
    [`„${col ? col.label : ""}“ in markierte Zeilen übernehmen …`, () => {
      const value = window.prompt(`Wert für „${col.label}“ in ${rows.length} Zeile(n):`, String((row.audit || {})[col.edit] || ""));
      if (value !== null) rows.forEach(r => setCell(r, col, value));
    }, editable],
    ["Zellen leeren (Entf)", clearCells, editable],
    ["Alles markieren (Strg+A)", () => tblTags.selectAll()],
    null,
    ["Multi-Ansicht öffnen", () => run(() => openMulti(row)), !OFFLINE && !!(row && row.multi)],
    ["Zeile(n) aus Review nehmen", () => run(() => removeRows(true)), !OFFLINE && rows.some(r => !r.na && !r.removed)],
    ["Zeile(n) wiederherstellen", () => run(() => removeRows(false)), !OFFLINE && rows.some(r => r.removed)],
    null,
    ["Spalten …", columnsDialog],
    ["Excel wie angezeigt", () => excelView(tblTags, "Tags"), !OFFLINE],
  ]);
}

// ---- Kommentare (rote Eintraege) ----------------------------------------------------------------------------------
const notePositions = file => store.get("notes." + file.name, null);
async function notesFor(file) {
  return postJson("notes", { id: file.id, placed: notePositions(file) });
}
function wireNotes(view, file) {
  view.onNoteMove = (key, x, y) => run(async () => {
    const data = view.notes;
    store.set("notes." + file.name, { ...data.placed, [key]: [x, y] });
    view.setNotes(await notesFor(file));
  });
  view.onNoteReset = key => run(async () => {
    const placed = { ...view.notes.placed };
    delete placed[key];
    store.set("notes." + file.name, placed);
    view.setNotes(await notesFor(file));
  });
}
async function refreshNotes() {
  if (OFFLINE) return;
  const views = state.multi ? state.multi.panes.filter(p => p.view).map(p => [p.view, p.file]) : [[viewer, state.file]];
  for (const [view, file] of views) {
    if (!state.notesOn || !file || !linkActive()) { view.setNotes(null); continue; }
    wireNotes(view, file);
    view.setNotes(await notesFor(file));
  }
}

// ---- Multi-Ansicht ----------------------------------------------------------------------------------------------
function closeMulti() {
  if (!state.multi) return;
  state.multi = null;
  $("#multi").hidden = true; $("#multi").innerHTML = ""; $("#viewer").hidden = false; $("#singleBtn").hidden = true;
  if (viewer.file) viewer.fit();
}

async function openMulti(row) {
  if (!row || row.na || !state.file || !linkActive()) return;
  const refs = await postJson("references", { id: state.file.id, type: row.type, tag: row.tag });
  closeMulti();
  const root = $("#multi");
  $("#viewer").hidden = true; root.hidden = false; $("#singleBtn").hidden = false;
  root.innerHTML = `<div class="multi-main" style="display:flex;min-height:0;min-width:0"></div><div class="multi-grid"></div><div class="multi-folded"></div>`;
  const multi = state.multi = { root, tag: row.shown ?? row.tag, panes: [] };
  refs.forEach((ref, i) => {
    const el = document.createElement("div");
    el.className = "multi-pane" + (i ? "" : " review");
    el.style.flex = "1";
    el.innerHTML = `<div class="multi-head"><span class="multi-tab">${esc(ref.drawing || "–")}</span>
        <span class="multi-entries" title="${esc(ref.entries.join("\n"))}">${esc(ref.entries.join(" · "))}</span>
        <button class="tb" data-act="fold" title="Einklappen">▁</button><button class="tb" data-act="max" title="Vollbild">⛶</button>
        <button class="tb" data-act="close" title="Schließen">✕</button></div><div class="viewer"></div>`;
    (i ? $(".multi-grid", root) : $(".multi-main", root)).appendChild(el);
    const file = ref.file == null ? null : state.files.find(f => f.id === ref.file);
    const pane = { el, ref, file, view: null };
    multi.panes.push(pane);
    el.addEventListener("click", e => {
      const act = e.target.closest("[data-act]");
      if (act) paneAction(pane, act.dataset.act);
    });
    if (!file) { $(".viewer", el).innerHTML = `<div class="v-empty">Zeichnung nicht eingelesen</div>`; return; }
    pane.view = new Viewer($(".viewer", el));
    pane.view.mono = viewer.mono;
  });
  for (const pane of multi.panes.slice(MULTI_VISIBLE + 1)) paneAction(pane, "fold");   // Rest in die Leiste
  for (const pane of multi.panes) {
    if (!pane.view || state.multi !== multi) continue;
    await pane.view.open(pane.file);
    const hits = pane.ref.hits;
    if (hits.length && pane.el.style.display !== "none") {
      pane.view.faulty = [hits];
      pane.view.setPage(hits[0][0], false);
      if (pane.el.classList.contains("review")) pane.view.fit();
      pane.view.zoomRect(hits[0][1]);
      pane.view.draw();
    }
  }
  await refreshNotes();
}

function paneAction(pane, act) {
  const multi = state.multi;
  if (!multi) return;
  const main = $(".multi-main", multi.root), grid = $(".multi-grid", multi.root);
  if (act === "close") { pane.el.remove(); multi.panes.splice(multi.panes.indexOf(pane), 1); }
  if (act === "fold") {
    pane.el.hidden = true; pane.el.style.display = "none";
    const b = Object.assign(document.createElement("button"), { className: "tb", textContent: pane.ref.drawing || "–" });
    b.onclick = () => {
      pane.el.hidden = false; pane.el.style.display = ""; b.remove(); layoutMulti();
      const hits = pane.ref.hits;
      if (pane.view && hits.length) {
        pane.view.faulty = [hits]; pane.view.setPage(hits[0][0], false); pane.view.zoomRect(hits[0][1]); pane.view.draw();
      }
    };
    $(".multi-folded", multi.root).appendChild(b);
  }
  if (act === "max") {
    multi.max = multi.max === pane ? null : pane;
    for (const p of multi.panes) if (!p.el.hidden) p.el.style.display = !multi.max || p === multi.max ? "" : "none";
  }
  layoutMulti();
  function layoutMulti() {
    const shows = el => $$(".multi-pane", el).some(p => p.style.display !== "none");
    main.style.display = shows(main) ? "flex" : "none";
    grid.style.display = shows(grid) ? "" : "none";
    multi.root.classList.toggle("max", main.style.display === "none" || grid.style.display === "none");
  }
}

// ---- PDF erstellen -------------------------------------------------------------------------------------------------
// Was ein Viewer-Feld gerade zeigt: Ausschnitt, Rahmen, Eintraege (Farben bestimmt der Server)
function panelOf(view, extra) {
  if (!view.file || view.page < 0) return null;
  const [w, h] = view.size, cw = view.root.clientWidth, ch = view.root.clientHeight;
  const pts = [[0, 0], [cw, 0], [0, ch], [cw, ch]].map(p => view.toPage(p[0], p[1]));
  const clipRect = [Math.max(0, Math.min(...pts.map(p => p[0]))), Math.max(0, Math.min(...pts.map(p => p[1]))),
    Math.min(w, Math.max(...pts.map(p => p[0]))), Math.min(h, Math.max(...pts.map(p => p[1])))];
  const rects = [], lines = [], texts = [], pad = r => [r[0] - 3, r[1] - 3, r[2] + 3, r[3] + 3];
  const add = (groups, kind) => { for (const hits of groups) for (const [p, r] of hits) if (p === view.page) rects.push([kind, pad(r)]); };
  add(view.dups, "dup"); add(view.found, "ok"); add(view.faulty, "bad");
  if (view.marks) add([view.marks.hits], "mark");
  if (view.notes) for (const n of view.notes.notes) {
    if (n.page !== view.page) continue;
    rects.push(["note", n.rect]);
    texts.push([n.rect[0], n.rect[1], n.lines, !!n.emsr && !n.alert]);
    lines.push([...view.leader(n), !!n.emsr && !n.alert]);
  }
  return { id: view.file.id, page: view.page, clip: clipRect, mono: view.mono, rotation: view.rot, rects, lines, texts, ...extra };
}

function viewPanels() {
  if (!state.multi) {
    const panel = panelOf(viewer, { slot: [0, 0, 1, 1] });
    return { panels: panel ? [panel] : [], aspect: viewer.root.clientWidth / Math.max(1, viewer.root.clientHeight),
      name: state.file.drawing_no || state.file.name, title: state.file.name };
  }
  const area = state.multi.root.getBoundingClientRect(), panels = [];
  for (const pane of state.multi.panes) {
    if (!pane.view || pane.el.style.display === "none") continue;
    const b = pane.el.getBoundingClientRect();
    if (!b.width) continue;
    const slot = [(b.left - area.left) / area.width, (b.top - area.top) / area.height,
      (b.right - area.left) / area.width, (b.bottom - area.top) / area.height];
    const panel = panelOf(pane.view, { slot, title: clip(pane.ref.drawing), subtitle: clip(pane.ref.entries.join(" · "), 300),
      tab: pane.el.classList.contains("review") ? "review" : "other" });
    if (panel) panels.push(panel);
  }
  return { panels, aspect: area.width / Math.max(1, area.height), name: "MultiReview_" + state.multi.tag,
    title: "Multi-Review – " + state.multi.tag };
}

function viewPdfDialog() {
  if (!needFile()) return;
  const m = modal(`<h2>PDF erstellen</h2>
    <label><input type="radio" name="vkind" value="view" checked> Aktuelle Ansicht (wie angezeigt)</label>
    <label><input type="radio" name="vkind" value="full" ${linkActive() ? "" : "disabled"}> Ganze PDF(s) mit Kommentaren</label>
    <div class="note">„Ganze PDF(s)“ braucht eine Importliste mit Datenlink 2; in der Multi-Ansicht alle sichtbaren Felder in einer Datei.</div>
    <div class="buttons"><button class="btn" id="vClose">Abbrechen</button><button class="btn primary" id="vGo">Erstellen</button></div>`);
  $("#vClose", m).onclick = closeModal;
  $("#vGo", m).onclick = () => {
    const kind = $("input[name=vkind]:checked", m).value;
    const view = kind === "view" ? viewPanels() : null;      // vor dem Schliessen messen
    closeModal();
    run(async () => {
      if (view) return download("viewpdf", view, "PDF wie angezeigt");
      await saveAudit(true);
      const files = state.multi ? state.multi.panes.filter(p => p.file && p.el.style.display !== "none").map(p => p.file) : [state.file];
      const placed = Object.fromEntries(files.map(f => [f.id, notePositions(f)]));
      await download("multitag", { ids: files.map(f => f.id), merge: true, placed, mono: viewer.mono, table: tableSpec() }, "PDF mit Kommentaren");
    });
  };
}

function multitagDialog() {
  if (!state.files.length) return status("Noch keine PDFs eingelesen.");
  const marked = tblFiles.selected().filter(f => !f.error);
  const m = modal(`<h2>Multi-Tag-PDF</h2>
    <div class="section">PDFs</div>
    ${state.file ? `<label><input type="radio" name="mscope" value="one" checked> Nur gewählte PDF</label>` : ""}
    <label><input type="radio" name="mscope" value="marked" ${marked.length > 1 ? "" : "disabled"}> Markierte PDFs (${marked.length})</label>
    <label><input type="radio" name="mscope" value="all" ${state.file ? "" : "checked"}> Alle eingelesenen PDFs (${state.files.length})</label>
    <div class="section">Bei mehreren PDFs</div>
    <label><input type="checkbox" id="mAll" ${store.get("multiAll", false) ? "checked" : ""}> Auch PDFs ohne Multi-Tag ausgeben</label>
    <div class="buttons"><button class="btn" id="mClose">Abbrechen</button><button class="btn primary" id="mGo">Erstellen</button></div>`);
  $("#mClose", m).onclick = closeModal;
  $("#mGo", m).onclick = () => {
    const scope = $("input[name=mscope]:checked", m).value, keep_all = $("#mAll", m).checked;
    store.set("multiAll", keep_all);
    closeModal();
    const files = scope === "one" ? [state.file] : scope === "marked" ? marked : state.files.filter(f => !f.error);
    const placed = Object.fromEntries(files.map(f => [f.id, notePositions(f)]));
    run(async () => {
      await saveAudit(true);
      await download("multitag", { ids: files.map(f => f.id), keep_all, placed, mono: viewer.mono, table: tableSpec() }, "Multi-Tag-PDF");
    });
  };
}

// ---- Befehle und Ereignisse (app.js ruft setupFeatures nach dem Anlegen seiner Objekte) ------------------------------
function featureCommands() {
  const viewToggle = key => () => { state.view[key] = !state.view[key]; saveView(); run(reload); };
  return {
    types: () => run(typesDialog),
    faults: () => { state.faultsOnly = !state.faultsOnly; paintToggles(); tblTags.refresh(); tblAll.refresh(); },
    linkReview: () => { if (!linkActive()) return; $("#linkTab").hidden = false; showSheet("link"); },
    handbook: () => window.open("/handbuch/", "_blank", "noopener"),
    twoTag: viewToggle("two_tag"), linkCols: viewToggle("link_cols"), showRemoved: viewToggle("removed"),
    scanCols: () => { state.scanCols = !state.scanCols; store.set("scanCols", state.scanCols); paintToggles(); applyColumns(); },
    reviewTable: () => { state.reviewTable = !state.reviewTable; store.set("reviewTable", state.reviewTable); paintToggles(); },
    notes: () => run(async () => {
      state.notesOn = !state.notesOn; paintToggles();
      await refreshNotes();
      if (state.notesOn && !state.multi && viewer.notes && !viewer.notes.notes.length) status("Keine Einträge in dieser PDF.");
    }),
    columns: columnsDialog,
    autofill: () => run(autofill),
    multitag: () => linkActive() && multitagDialog(),
    viewPdf: viewPdfDialog,
    single: closeMulti,
    excelFiles: () => excelView(tblFiles, "PID_Dateien"),
    excelTags: () => excelView(tblTags, "Tags"),
    excelAll: () => excelView(tblAll, "Alle_Tags"),
    excelLink: () => linkActive() && run(() => download("linkreview", {}, "Review Importliste")),
  };
}

function setupFeatures() {
  $("#joinMode").onchange = e => { state.view.join = e.target.value; saveView(); run(reload); };
  $("#linkFilter").oninput = e => { if (tblLink) { tblLink.globalFilter = e.target.value.trim().toLowerCase(); tblLink.refresh(); } };
  tblTags.el.addEventListener("contextmenu", tagMenu);
  tblTags.body.addEventListener("dblclick", e => {             // Doppelklick auf ein Multi-Tag: Multi-Ansicht
    const div = e.target.closest(".t-row"), cell = e.target.closest(".t-row > div");
    if (!div || !cell || OFFLINE) return;
    const col = tblTags.cols[[...div.children].indexOf(cell)], row = tblTags.view[+div.dataset.i];
    if (col && col.key === "tag" && row.multi) run(() => openMulti(row));
  });
  tblTags.el.addEventListener("copy", e => {
    if (e.target.closest("input, select")) return;
    e.clipboardData.setData("text/plain", selectionText()); e.preventDefault();
  });
  tblTags.el.addEventListener("paste", e => {
    if (OFFLINE || e.target.closest("input, select")) return;
    e.preventDefault(); pasteText(e.clipboardData.getData("text/plain"));
  });
  tblTags.el.addEventListener("keydown", e => {
    if (e.target.closest("input, select")) return;
    if (e.key === "Delete" && !OFFLINE) clearCells();
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "a") { e.preventDefault(); tblTags.selectAll(); }
  });
  document.addEventListener("mousedown", e => { if (!e.target.closest(".menu")) closeMenu(); });
}
