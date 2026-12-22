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
const transfer = byId("imports-transfer");
const progress = byId("imports-progress");
const percent = byId("imports-percent");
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
  transfer.hidden = true;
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

// Empêcher le navigateur d’ouvrir un fichier déposé en dehors de la zone.
for (const type of ["dragover", "drop"]) {
  document.addEventListener(type, event => {
    if (event.dataTransfer.types.includes("Files")) event.preventDefault();
  });
}
dropArea.addEventListener("dragover", event => {
  if (!event.dataTransfer.types.includes("Files")) return;
  event.preventDefault();
  event.dataTransfer.dropEffect = busy ? "none" : "copy";
  dropArea.classList.toggle("dragging", !busy);
});
dropArea.addEventListener("dragleave", event => {
  if (!dropArea.contains(event.relatedTarget)) dropArea.classList.remove("dragging");
});
dropArea.addEventListener("drop", event => {
  event.preventDefault();
  dropArea.classList.remove("dragging");
  if (busy || !event.dataTransfer.files.length) return;
  selectFile([...event.dataTransfer.files]);
});

function showProgress(value) {
  if (value === null) {
    progress.removeAttribute("value");
    percent.textContent = "";
  } else {
    progress.value = value;
    percent.textContent = value + " %";
  }
}

function send(action) {
  const body = new FormData();
  body.append("files", file);
  const preview = action === "preview";
  byId("imports-phase").textContent = preview ? "Envoi pour validation" : "Envoi pour import";
  transfer.hidden = false;
  showProgress(0);
  setMessage("Transfert du fichier en cours…");
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/imports/" + action);
    xhr.responseType = "json";
    xhr.upload.onprogress = event => {
      showProgress(event.lengthComputable && event.total
        ? Math.floor(100 * event.loaded / event.total) : null);
    };
    xhr.upload.onload = () => {
      showProgress(100);
      setMessage(preview ? "Validation du contenu en cours…" : "Vérification avant publication…");
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300 && xhr.response) {
        resolve(xhr.response);
      } else {
        reject(new Error(xhr.response?.error || "Le serveur a refusé le fichier."));
      }
    };
    xhr.onerror = xhr.onabort = () => reject(new Error("Transfert interrompu. Vérifiez la connexion."));
    xhr.send(body);
  });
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
  try {
    const data = await send("preview");
    renderPreview(data.files[0]);
    validated = data.accepted;
    setMessage(validated ? "Fichier validé. Confirmez l’import." : "Corrigez les erreurs avant de confirmer.", !validated);
  } catch (error) {
    transfer.hidden = true;
    setMessage(error.message, true);
  } finally {
    setBusy(false);
  }
});

confirmBtn.addEventListener("click", async () => {
  if (!validated || busy) return;
  setBusy(true);
  try {
    const data = await send("confirm");
    file = null;
    clearPreview();
    byId("imports-selected").textContent = "Aucun fichier sélectionné.";
    setMessage(data.message);
    await refreshHistory();
  } catch (error) {
    transfer.hidden = true;
    setMessage(error.message, true);
  } finally {
    setBusy(false);
  }
});

const historyForm = byId("history-filters");
const historyBody = byId("imports-history-body");
const historyResult = byId("history-result");
const previous = byId("history-prev"), next = byId("history-next");
const preview = byId("imports-events");
let applied = new URLSearchParams({size: "10"});
let page = 1, historyRequest = 0, previewRequest = 0;

function historyRow(entry) {
  const tr = document.createElement("tr");
  tr.dataset.importId = entry.import_id;
  tr.dataset.filename = entry.filename;
  const code = document.createElement("code");
  code.textContent = entry.import_id;
  tr.insertCell().append(code);
  const labels = {indexed:"Indexé", processing:"En cours", unknown:"Inconnu", error:"Erreur"};
  for (const value of [entry.filename, entry.extension.toUpperCase(),
      `${entry.indexed ?? "?"} / ${entry.expected}`,
      new Date(entry.created_at).toLocaleString("fr-FR", {timeZone:"UTC"}), labels[entry.status]]) {
    tr.append(makeCell(value));
  }
  if (entry.diagnostic) {
    tr.cells[5].classList.add("imports-error");
    tr.cells[5].append(document.createElement("br"), entry.diagnostic);
  }
  const button = document.createElement("button");
  button.type = "button";
  button.className = "imports-secondary";
  button.textContent = "Aperçu";
  button.setAttribute("aria-label", "Aperçu des logs de " + entry.filename);
  button.addEventListener("click", () => showEvents(entry));
  const link = document.createElement("a");
  link.href = "/recherche?" + new URLSearchParams({import_id: entry.import_id});
  link.textContent = "Voir les logs";
  link.setAttribute("aria-label", "Voir les logs de " + entry.filename);
  tr.insertCell().append(button, link);
  return tr;
}

async function refreshHistory(target = 1) {
  const serial = ++historyRequest;
  previewRequest++;
  preview.hidden = true;
  const params = new URLSearchParams(applied);
  params.set("page", target);
  previous.disabled = next.disabled = true;
  historyBody.replaceChildren();
  byId("history-page").textContent = "";
  historyResult.classList.remove("imports-error");
  historyResult.textContent = "Recherche en cours…";
  try {
    const res = await fetch("/api/imports?" + params, {cache:"no-store"});
    const data = await res.json();
    if (serial !== historyRequest) return;
    if (!res.ok) throw new Error(data.error || "Historique indisponible.");
    const paging = data.pagination;
    if (target > 1 && target > paging.total_pages) return refreshHistory(paging.total_pages || 1);
    page = paging.page;
    historyBody.replaceChildren(...data.files.map(historyRow));
    historyResult.textContent = data.total ? `${data.total} import(s) trouvé(s)` : "Aucun import trouvé.";
    byId("history-page").textContent = data.total ? `Page ${page} sur ${paging.total_pages}` : "";
    previous.disabled = !paging.has_previous;
    next.disabled = !paging.has_next;
  } catch (error) {
    if (serial !== historyRequest) return;
    historyResult.classList.add("imports-error");
    historyResult.textContent = error.message;
  }
}

async function showEvents(entry) {
  const serial = ++previewRequest;
  preview.hidden = false;
  preview.textContent = "Chargement des événements…";
  preview.focus();
  try {
    const res = await fetch(`/api/imports/${entry.import_id}/events?size=20`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Logs indisponibles.");
    if (serial !== previewRequest) return;
    const title = document.createElement("h3");
    title.textContent = `${entry.filename} — ${data.events.length} sur ${data.total} événements`;
    const wrap = document.createElement("div");
    wrap.className = "imports-table-scroll";
    preview.replaceChildren(title, wrap);
    renderTable(wrap, data.events);
  } catch (error) {
    if (serial === previewRequest) preview.textContent = error.message;
  }
}
historyForm.addEventListener("submit", event => {
  event.preventDefault();
  applied = new URLSearchParams();
  for (const [key, value] of new FormData(historyForm)) {
    if (value.trim()) applied.set(key, value.trim() + (["start", "end"].includes(key) ? "Z" : ""));
  }
  refreshHistory();
});
historyForm.addEventListener("reset", () => {
  applied = new URLSearchParams({size:"10"});
  refreshHistory();
});
previous.addEventListener("click", () => refreshHistory(page - 1));
next.addEventListener("click", () => refreshHistory(page + 1));
byId("imports-refresh").addEventListener("click", () => refreshHistory(page));
refreshHistory();
