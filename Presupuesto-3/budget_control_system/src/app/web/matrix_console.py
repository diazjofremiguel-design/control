"""HTML de la consola de conexión de matriz.

Página autocontenida (sin dependencias externas ni CDN): funciona offline dentro
del contenedor. Consume la API JSON relativa (/api/v1/matrix...). El elemento
distintivo es el semáforo de estado, coherente con el que usa el control
presupuestario del sistema.
"""

MATRIX_CONSOLE_HTML = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Conexión de matriz · Control Presupuestario</title>
<style>
  :root {
    --paper:#f4f6f8; --panel:#ffffff; --ink:#1b2733; --muted:#66788a;
    --rule:#dbe1e8; --accent:#0f6e78; --accent-ink:#0b5259;
    --green:#1f9d55; --amber:#cf8a12; --red:#c0392b; --slate:#8a99a8;
    --mono: ui-monospace, "SF Mono", "Cascadia Mono", Menlo, Consolas, monospace;
    --sans: system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  }
  * { box-sizing:border-box; }
  body {
    margin:0; background:var(--paper); color:var(--ink); font-family:var(--sans);
    line-height:1.5; -webkit-font-smoothing:antialiased;
  }
  .wrap { max-width:960px; margin:0 auto; padding:32px 20px 64px; }

  header.masthead { border-bottom:2px solid var(--ink); padding-bottom:16px; margin-bottom:28px; }
  .eyebrow { font-family:var(--mono); font-size:11px; letter-spacing:.14em; text-transform:uppercase; color:var(--accent); margin:0 0 6px; }
  h1 { font-size:26px; font-weight:650; margin:0; letter-spacing:-.01em; }
  .sub { color:var(--muted); font-size:14px; margin-top:4px; }

  /* Barra de estado de conexión: la firma de la página */
  .status-bar { display:flex; gap:20px; flex-wrap:wrap; margin-top:18px; padding:14px 16px; background:var(--panel); border:1px solid var(--rule); border-radius:10px; }
  .stat { display:flex; flex-direction:column; gap:2px; }
  .stat .k { font-family:var(--mono); font-size:11px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
  .stat .v { font-family:var(--mono); font-size:18px; font-weight:600; }

  /* Zona para adjuntar */
  .drop { margin-top:26px; border:1.5px dashed var(--rule); border-radius:12px; background:var(--panel);
          padding:34px 20px; text-align:center; transition:border-color .15s, background .15s; cursor:pointer; }
  .drop.drag { border-color:var(--accent); background:#f0f8f9; }
  .drop h2 { margin:0 0 4px; font-size:16px; font-weight:600; }
  .drop p { margin:0; color:var(--muted); font-size:13px; }
  .drop .cta { display:inline-block; margin-top:14px; background:var(--accent); color:#fff; border:none;
               padding:9px 16px; border-radius:8px; font-size:14px; font-weight:600; cursor:pointer; }
  .drop .cta:hover { background:var(--accent-ink); }
  .drop label.opt { display:block; margin-top:12px; color:var(--muted); font-size:13px; }

  /* Tabla de matrices conectadas */
  .section-title { font-family:var(--mono); font-size:12px; letter-spacing:.1em; text-transform:uppercase;
                   color:var(--muted); margin:34px 0 10px; }
  table { width:100%; border-collapse:collapse; background:var(--panel); border:1px solid var(--rule); border-radius:10px; overflow:hidden; }
  th, td { text-align:left; padding:11px 12px; font-size:13.5px; border-bottom:1px solid var(--rule); vertical-align:middle; }
  th { font-family:var(--mono); font-size:11px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); background:#fbfcfd; }
  tr:last-child td { border-bottom:none; }
  td.num, th.num { font-family:var(--mono); text-align:right; }
  .file { font-weight:600; }
  .hash { font-family:var(--mono); font-size:11px; color:var(--slate); }

  /* Semáforo de estado (firma, coherente con el control del sistema) */
  .chip { display:inline-flex; align-items:center; gap:7px; font-size:12.5px; font-weight:600; }
  .dot { width:9px; height:9px; border-radius:50%; flex:none; }
  .dot.green { background:var(--green); } .dot.amber { background:var(--amber); }
  .dot.red { background:var(--red); } .dot.slate { background:var(--slate); }

  .actions { display:flex; gap:6px; flex-wrap:wrap; }
  .btn { border:1px solid var(--rule); background:#fff; color:var(--ink); padding:5px 10px; border-radius:7px;
         font-size:12.5px; cursor:pointer; }
  .btn:hover { border-color:var(--accent); color:var(--accent); }
  .btn.danger:hover { border-color:var(--red); color:var(--red); }

  .empty { text-align:center; color:var(--muted); padding:26px; font-size:14px; }
  .toast { position:fixed; bottom:20px; left:50%; transform:translateX(-50%); background:var(--ink); color:#fff;
           padding:11px 18px; border-radius:9px; font-size:13.5px; opacity:0; transition:opacity .2s; pointer-events:none; }
  .toast.show { opacity:1; }
  .toast.err { background:var(--red); }

  /* Panel de previsualización */
  dialog { border:1px solid var(--rule); border-radius:12px; padding:0; max-width:520px; width:92%; }
  dialog::backdrop { background:rgba(27,39,51,.4); }
  .dlg-head { padding:16px 18px; border-bottom:1px solid var(--rule); display:flex; justify-content:space-between; align-items:center; }
  .dlg-head h3 { margin:0; font-size:15px; }
  .dlg-body { padding:16px 18px; }
  .dlg-body table { border:none; }
  .x { background:none; border:none; font-size:20px; cursor:pointer; color:var(--muted); line-height:1; }
  a.plain { color:var(--accent); text-decoration:none; }
  a.plain:hover { text-decoration:underline; }

  @media (prefers-reduced-motion: reduce) { * { transition:none !important; } }
</style>
</head>
<body>
<div class="wrap">
  <header class="masthead">
    <p class="eyebrow">Control Presupuestario · Módulo de conexión</p>
    <h1>Conexión de matriz de presupuesto</h1>
    <div class="sub">Adjunta la matriz Excel, valida su contenido y sincronízala con el sistema.</div>
    <div class="status-bar" id="statusBar">
      <div class="stat"><span class="k">Matrices conectadas</span><span class="v" id="stCount">—</span></div>
      <div class="stat"><span class="k">Sincronizadas</span><span class="v" id="stSynced">—</span></div>
      <div class="stat"><span class="k">Última sincronización</span><span class="v" id="stLast">—</span></div>
    </div>
  </header>

  <div class="drop" id="drop" tabindex="0" role="button" aria-label="Adjuntar matriz Excel">
    <h2>Adjuntar matriz</h2>
    <p>Arrastra aquí un archivo .xlsx, o selecciónalo.</p>
    <button class="cta" id="pick" type="button">Seleccionar archivo</button>
    <label class="opt"><input type="checkbox" id="autoSync" /> Sincronizar al sistema tras validar</label>
    <input type="file" id="fileInput" accept=".xlsx,.xlsm" hidden />
  </div>

  <div class="section-title">Matrices conectadas</div>
  <table>
    <thead>
      <tr>
        <th>Archivo</th><th>Estado</th><th class="num">Ítems</th>
        <th class="num">Total anual</th><th>Actualizado</th><th>Acciones</th>
      </tr>
    </thead>
    <tbody id="rows"><tr><td colspan="6" class="empty">Cargando…</td></tr></tbody>
  </table>

  <p class="sub" style="margin-top:20px">
    ¿Prefieres la API? Documentación interactiva en <a class="plain" href="/docs">/docs</a>.
  </p>
</div>

<dialog id="previewDlg">
  <div class="dlg-head"><h3>Previsualización</h3><button class="x" id="closeDlg" aria-label="Cerrar">&times;</button></div>
  <div class="dlg-body" id="previewBody"></div>
</dialog>

<div class="toast" id="toast"></div>

<script>
const API = "matrix"; // relativo a /api/v1/
const STATUS = {
  attached:  {dot:"slate", label:"Adjuntada"},
  validated: {dot:"amber", label:"Validada"},
  synced:    {dot:"green", label:"Sincronizada"},
  error:     {dot:"red",   label:"Error"},
};
const fmt = new Intl.NumberFormat("es-CL");

function toast(msg, isErr=false){
  const t = document.getElementById("toast");
  t.textContent = msg; t.className = "toast show" + (isErr?" err":"");
  setTimeout(()=>{ t.className = "toast"; }, 2600);
}
function fmtDate(s){ if(!s) return "—"; const d=new Date(s); return d.toLocaleString("es-CL",{dateStyle:"short",timeStyle:"short"}); }

async function refresh(){
  const res = await fetch(API);
  const list = await res.json();
  const rows = document.getElementById("rows");
  document.getElementById("stCount").textContent = list.length;
  const synced = list.filter(m=>m.status==="synced");
  document.getElementById("stSynced").textContent = synced.length;
  const last = synced.map(m=>m.last_synced_at).filter(Boolean).sort().pop();
  document.getElementById("stLast").textContent = last ? fmtDate(last) : "—";

  if(!list.length){ rows.innerHTML = '<tr><td colspan="6" class="empty">Aún no hay matrices conectadas. Adjunta una arriba.</td></tr>'; return; }
  rows.innerHTML = list.map(m=>{
    const s = STATUS[m.status] || STATUS.attached;
    return `<tr>
      <td><div class="file">${escapeHtml(m.filename)}</div><div class="hash">${m.content_sha256.slice(0,16)}…</div></td>
      <td><span class="chip"><span class="dot ${s.dot}"></span>${s.label}</span></td>
      <td class="num">${m.item_count||0}</td>
      <td class="num">${fmt.format(Math.round(m.total_annual||0))}</td>
      <td>${fmtDate(m.last_synced_at || m.uploaded_at)}</td>
      <td><div class="actions">
        <button class="btn" onclick="preview(${m.id})">Previsualizar</button>
        <button class="btn" onclick="sync(${m.id})">Sincronizar</button>
        <button class="btn danger" onclick="detach(${m.id})">Desconectar</button>
      </div></td>
    </tr>`;
  }).join("");
}
function escapeHtml(s){ return String(s).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

async function upload(file){
  if(!file) return;
  const auto = document.getElementById("autoSync").checked;
  const fd = new FormData(); fd.append("file", file);
  toast("Adjuntando " + file.name + "…");
  const res = await fetch(`${API}/attach?auto_sync=${auto}`, {method:"POST", body:fd});
  if(!res.ok){ const e = await res.json().catch(()=>({})); toast(e.detail || "No se pudo adjuntar", true); return; }
  const m = await res.json();
  toast(m.status==="error" ? ("Adjuntada con error: "+m.message) : "Matriz adjuntada y validada", m.status==="error");
  refresh();
}

async function sync(id){
  toast("Sincronizando…");
  const res = await fetch(`${API}/${id}/sync`, {method:"POST"});
  if(!res.ok){ toast("No se pudo sincronizar", true); return; }
  const r = await res.json();
  toast(`Sincronizada: ${r.items_imported} ítems, ${r.budget_lines_upserted} líneas`);
  refresh();
}

async function detach(id){
  if(!confirm("¿Desconectar esta matriz? Se elimina el registro y el archivo almacenado.")) return;
  const res = await fetch(`${API}/${id}`, {method:"DELETE"});
  if(res.status!==204){ toast("No se pudo desconectar", true); return; }
  toast("Matriz desconectada"); refresh();
}

async function preview(id){
  const res = await fetch(`${API}/${id}/preview`);
  if(!res.ok){ toast("No se pudo previsualizar", true); return; }
  const p = await res.json();
  const body = document.getElementById("previewBody");
  const rows = p.by_account.map(a=>`<tr><td>${escapeHtml(a.account_name)}</td><td class="num">${a.item_count}</td><td class="num">${fmt.format(Math.round(a.total_annual))}</td></tr>`).join("");
  body.innerHTML = `
    <p class="sub" style="margin-top:0">Año fiscal ${p.fiscal_year} · ${p.periods} periodos · ${p.item_count} ítems</p>
    <table><thead><tr><th>Cuenta</th><th class="num">Ítems</th><th class="num">Total anual</th></tr></thead>
    <tbody>${rows}<tr><td class="file">TOTAL</td><td class="num">${p.item_count}</td><td class="num">${fmt.format(Math.round(p.total_annual))}</td></tr></tbody></table>`;
  document.getElementById("previewDlg").showModal();
}

// Wiring
const drop = document.getElementById("drop");
const fileInput = document.getElementById("fileInput");
document.getElementById("pick").addEventListener("click", (e)=>{ e.stopPropagation(); fileInput.click(); });
drop.addEventListener("click", ()=> fileInput.click());
drop.addEventListener("keydown", (e)=>{ if(e.key==="Enter"||e.key===" ") fileInput.click(); });
fileInput.addEventListener("change", ()=> upload(fileInput.files[0]));
["dragenter","dragover"].forEach(ev=> drop.addEventListener(ev, e=>{ e.preventDefault(); drop.classList.add("drag"); }));
["dragleave","drop"].forEach(ev=> drop.addEventListener(ev, e=>{ e.preventDefault(); drop.classList.remove("drag"); }));
drop.addEventListener("drop", e=> upload(e.dataTransfer.files[0]));
document.getElementById("closeDlg").addEventListener("click", ()=> document.getElementById("previewDlg").close());

refresh();
</script>
</body>
</html>
"""
