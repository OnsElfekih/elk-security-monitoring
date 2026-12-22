"use strict";
const byId = x => document.getElementById(x);
const input = byId("imports-input"), msg = byId("imports-message"), confirmBtn = byId("imports-confirm");
function formatBytes(n) { return n < 1024 * 1024 ? `${(n / 1024).toFixed(1)} Ko` : `${(n / (1024 * 1024)).toFixed(2)} Mo`; }
function setMessage(s, error=false) { msg.textContent=s; msg.style.color=error?"#ae2837":"#53667f"; }
function makeCell(text) { const td=document.createElement("td");td.textContent=String(text ?? "");return td; }
function renderTable(container, objects) {
  container.replaceChildren();
  if(!objects || !objects.length){container.textContent="Aucun événement à afficher.";return;}
  const cols=[...new Set(objects.flatMap(x=>Object.keys(x)))].slice(0,7);
  const table=document.createElement("table");table.className="imports-table";
  const tr=document.createElement("tr");cols.forEach(k=>{const th=document.createElement("th");th.textContent=k;tr.append(th);});
  const head=document.createElement("thead");head.append(tr);table.append(head);
  const body=document.createElement("tbody");objects.forEach(obj=>{const row=document.createElement("tr");cols.forEach(k=>row.append(makeCell(obj[k])));body.append(row);});table.append(body);container.append(table);
}
const validateBtn = byId("imports-validate");
const resetBtn = byId("imports-reset");
const dropArea = document.querySelector(".imports-drop");
let file = null;
let validated = false;
let busy = false;

function setBusy(value) {
  busy = value;
  input.disabled = resetBtn.disabled = busy;
  validateBtn.disabled = busy || !file;
  confirmBtn.disabled = busy || !validated;
  dropArea.setAttribute("aria-disabled", String(busy));
}

function clearPreview() {
  validated = false;
  confirmBtn.disabled = true;
  byId("imports-preview").textContent = "Aucune prévisualisation.";
  for (const id of ["stat-files", "stat-valid", "stat-rejected"]) byId(id).textContent = "0";
}

function selectFile(files) {
  if (busy) return;
  clearPreview();
  const candidate = files[0];
  input.value = "";
  file = null;
  const target = byId("imports-selected");
  target.textContent = "Aucun fichier sélectionné.";
  setBusy(false);
  if (files.length > 1) return setMessage("Choisissez un seul fichier à la fois.", true);
  if (!candidate) return setMessage("Sélectionnez un fichier, puis lancez la prévisualisation.");
  if (!/\.(txt|csv|json|jsonl)$/i.test(candidate.name)) {
    return setMessage("Format non autorisé. Choisissez un fichier TXT, CSV, JSON ou JSONL.", true);
  }
  file = candidate;
  const row = document.createElement("div");
  row.className = "imports-file";
  const meta = document.createElement("div");
  meta.className = "imports-file-meta";
  const name = document.createElement("strong");
  name.textContent = file.name;
  const size = document.createElement("small");
  size.textContent = formatBytes(file.size);
  meta.append(name, size);
  const badge = document.createElement("span");
  badge.className = "imports-file-format";
  badge.textContent = file.name.split(".").pop().toUpperCase();
  row.append(meta, badge);
  target.replaceChildren(row);
  setBusy(false);
  setMessage("Prévisualisez le fichier avant de confirmer.");
}

input.addEventListener("change", () => selectFile([...input.files]));
dropArea.addEventListener("click", () => { if (!busy) input.click(); });
dropArea.addEventListener("keydown", event => {
  if (event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    dropArea.click();
  }
});
resetBtn.addEventListener("click", () => selectFile([]));

async function send(url) {
  const body = new FormData();
  body.append("files", file);
  const response = await fetch(url, {method: "POST", body});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Transfert impossible.");
  return data;
}

function renderPreview(report) {
  const target = byId("imports-preview");
  const table = document.createElement("div");
  table.className = "imports-table-scroll";
  target.replaceChildren(table);
  renderTable(table, report.sample);
  if (report.errors.length) {
    const error = document.createElement("p");
    error.className = "imports-error";
    error.textContent = report.errors.join(" | ");
    target.prepend(error);
  }
  byId("stat-files").textContent = "1";
  byId("stat-valid").textContent = report.valid.toLocaleString("fr-FR");
  byId("stat-rejected").textContent = report.rejected.toLocaleString("fr-FR");
}

validateBtn.addEventListener("click", async () => {
  if (!file || busy) return;
  clearPreview();
  setBusy(true);
  setMessage("Validation du fichier en cours…");
  try {
    const data = await send("/api/imports/preview");
    renderPreview(data.files[0]);
    validated = data.accepted;
    setMessage(validated ? "Fichier validé. Confirmez l’import." : "Corrigez les erreurs avant de confirmer.", !validated);
  } catch (error) {
    setMessage(error.message, true);
  } finally {
    setBusy(false);
  }
});

confirmBtn.addEventListener("click", async () => {
  if (!validated || busy) return;
  setBusy(true);
  setMessage("Envoi du fichier en cours…");
  try {
    const data = await send("/api/imports/confirm");
    file = null;
    clearPreview();
    byId("imports-selected").textContent = "Aucun fichier sélectionné.";
    setMessage(data.message);
    await refreshHistory();
  } catch (error) {
    setMessage(error.message, true);
  } finally {
    setBusy(false);
  }
});

async function refreshHistory(){
  const tbody=byId("imports-history-body");
  try {const res=await fetch("/api/imports");const data=await res.json();if(!res.ok)throw new Error(data.error||"Erreur historique");tbody.replaceChildren();
    for(const entry of data.files){
      const tr=document.createElement("tr");[entry.import_id.slice(0,8),entry.filename,entry.extension.toUpperCase(),`${entry.indexed ?? "?"} / ${entry.expected}`,new Date(entry.created_at).toLocaleString("fr-FR"),entry.status].forEach(value=>tr.append(makeCell(value)));
      const td=document.createElement("td"),button=document.createElement("button");button.textContent="Voir les logs";button.className="imports-secondary";button.addEventListener("click",()=>showEvents(entry.import_id,entry.filename));td.append(button);tr.append(td);tbody.append(tr);
    }
    if(!data.files.length){const tr=document.createElement("tr"),td=makeCell("Aucune importation enregistrée.");td.colSpan=7;tr.append(td);tbody.append(tr);}
  }catch(error){tbody.replaceChildren();const tr=document.createElement("tr"),td=makeCell(error.message);td.colSpan=7;tr.append(td);tbody.append(tr);}
}
async function showEvents(id,name){const el=byId("imports-events");el.hidden=false;el.textContent="Chargement des événements...";
  try {const res=await fetch(`/api/imports/${id}/events?size=20`);const data=await res.json();if(!res.ok)throw new Error(data.error);el.replaceChildren();const title=document.createElement("h3");title.textContent=`${name} — ${data.total} événements indexés`;el.append(title);const wrap=document.createElement("div");wrap.className="imports-table-scroll";el.append(wrap);renderTable(wrap,data.events);}
  catch(error){el.textContent=error.message;}
}
byId("imports-refresh").addEventListener("click",refreshHistory);
refreshHistory();
