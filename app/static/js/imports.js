"use strict";
const byId = x => document.getElementById(x);
const input = byId("imports-input"), msg = byId("imports-message"), confirmBtn = byId("imports-confirm");
let reports = [], validated = false;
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
function selectPreview(i){
  document.querySelectorAll("#imports-tabs button").forEach((b,j)=>{b.classList.toggle("active",j===i);b.setAttribute("aria-selected",j===i?"true":"false");});
  const r=reports[i]; if(!r)return;
  const target=byId("imports-preview");target.replaceChildren();
  const note=document.createElement("p");note.textContent=`${r.filename} — ${r.valid} valides, ${r.rejected} rejetés`;
  target.append(note);const table=document.createElement("div");table.className="imports-table-scroll";target.append(table);renderTable(table,r.sample);
  if(r.errors.length){const err=document.createElement("p");err.className="imports-error";err.textContent=r.errors.join(" | ");target.append(err);}
}
function clearPreview(){reports=[];validated=false;confirmBtn.disabled=true;byId("imports-tabs").replaceChildren();byId("imports-preview").textContent="Aucune prévisualisation.";["stat-files","stat-valid","stat-rejected"].forEach(x=>byId(x).textContent="0");}
function selected(){
  clearPreview();
  const files=[...input.files], target=byId("imports-selected");
  target.replaceChildren();
  const summary=byId("imports-selection-summary");
  summary.hidden=!files.length;
  summary.textContent=files.length+" fichier(s) sélectionné(s)";
  if(!files.length){target.textContent="Aucun fichier sélectionné.";}
  for(const f of files){
    const row=document.createElement("div");row.className="imports-file";
    const meta=document.createElement("div");meta.className="imports-file-meta";
    const name=document.createElement("strong");name.textContent=f.name;
    const detail=document.createElement("small");detail.textContent=formatBytes(f.size);
    meta.append(name,detail);
    const right=document.createElement("div");right.className="imports-file-right";
    const count=document.createElement("span");count.textContent="À valider";
    const badge=document.createElement("span");badge.className="imports-file-format";
    badge.textContent=f.name.split(".").pop().toUpperCase();
    right.append(count,badge);row.append(meta,right);target.append(row);
  }
  setMessage("Prévisualisez les fichiers avant de confirmer.");
}
input.addEventListener("change",selected);

input.addEventListener("click", async (event) => {

    event.preventDefault();

    const allowed = /\.(csv|txt|json|jsonl)$/i;

    if (!window.showDirectoryPicker) {
        setMessage("Navigateur non compatible.", true);
        return;
    }

    try {

        const root = await window.showDirectoryPicker({
            mode: "read"
        });

        const folders = [root];
        const chosen = new Set();

        const dialog = document.createElement("dialog");

        dialog.style.cssText = `
            width: min(750px, 90vw);
            border: 1px solid #cbd5e1;
            border-radius: 10px;
            padding: 24px;
            background: white;
            color: #24364b;
        `;

        dialog.innerHTML = `
            <h2>Selection des fichiers</h2>
            <p>Formats autorises : CSV, TXT, JSON, JSONL</p>

            <button type="button" id="picker-back">
                Dossier precedent
            </button>

            <p id="picker-path"></p>

            <div id="picker-list" style="
                max-height: 400px;
                overflow: auto;
                border: 1px solid #e2e8f0;
                margin: 15px 0;
            "></div>

            <p id="picker-count">0 fichier selectionne</p>

            <div style="
                display:flex;
                justify-content:flex-end;
                gap:10px;
            ">
                <button type="button" id="picker-cancel">
                    Annuler
                </button>

                <button type="button" id="picker-confirm" disabled>
                    Selectionner
                </button>
            </div>
        `;

        document.body.appendChild(dialog);

        const list = dialog.querySelector("#picker-list");
        const confirm = dialog.querySelector("#picker-confirm");
        const back = dialog.querySelector("#picker-back");
        const count = dialog.querySelector("#picker-count");

        function updateCount() {

            count.textContent =
                `${chosen.size} fichier(s) selectionne(s)`;

            confirm.disabled = chosen.size === 0;
        }

        async function renderFolder() {

            list.replaceChildren();
            chosen.clear();
            updateCount();

            back.disabled = true;

            const current = folders[folders.length - 1];

            dialog.querySelector("#picker-path").textContent =
                folders.map(folder => folder.name).join(" / ");

            const entries = [];

            for await (const [name, handle] of current.entries()) {
                entries.push({name, handle});
            }

            entries.sort((a, b) => {

                if (a.handle.kind !== b.handle.kind) {
                    return a.handle.kind === "directory" ? -1 : 1;
                }

                return a.name.localeCompare(b.name);
            });

            for (const {name, handle} of entries) {

                const row = document.createElement("div");

                row.style.cssText = `
                    padding: 10px;
                    border-bottom: 1px solid #e2e8f0;
                `;

                if (handle.kind === "directory") {

                    const button = document.createElement("button");

                    button.type = "button";
                    button.textContent = "[Dossier] " + name;

                    button.onclick = () => {
                        folders.push(handle);
                        renderSafely();
                    };

                    row.appendChild(button);

                } else {

                    const valid = allowed.test(name);

                    const label = document.createElement("label");
                    const checkbox = document.createElement("input");

                    checkbox.type = "checkbox";
                    checkbox.disabled = !valid;

                    label.style.cssText = `
                        display: flex;
                        align-items: center;
                        gap: 10px;
                        color: ${valid ? "#24364b" : "#9ca3af"};
                        cursor: ${valid ? "pointer" : "not-allowed"};
                    `;

                    if (!valid) {
                        row.style.background = "#f8fafc";
                        row.style.cursor = "not-allowed";
                        label.title = "Format non autorise";
                    }

                    checkbox.onchange = () => {

                        if (!valid) return;

                        if (checkbox.checked) {
                            chosen.add(handle);
                        } else {
                            chosen.delete(handle);
                        }

                        updateCount();
                    };

                    label.append(
                        checkbox,
                        document.createTextNode(name)
                    );

                    row.appendChild(label);
                }

                list.appendChild(row);
            }

            if (entries.length === 0) {
                list.textContent = "Dossier vide.";
            }

            back.disabled = folders.length <= 1;
        }

        async function renderSafely() {
            try {
                await renderFolder();
            } catch (error) {
                list.textContent = error.message;
            }
        }

        back.onclick = () => {

            if (folders.length > 1) {
                folders.pop();
                renderSafely();
            }
        };

        dialog.querySelector("#picker-cancel").onclick = () => {
            dialog.close();
        };

        confirm.onclick = async () => {

            confirm.disabled = true;

            try {

                const transfer = new DataTransfer();

                for (const handle of chosen) {

                    const file = await handle.getFile();

                    if (allowed.test(file.name)) {
                        transfer.items.add(file);
                    }
                }

                input.files = transfer.files;

                input.dispatchEvent(
                    new Event("change", {bubbles: true})
                );

                dialog.close();

            } catch (error) {
                setMessage(error.message, true);
                updateCount();
            }
        };

        dialog.addEventListener("close", () => {
            dialog.remove();
        }, {once: true});

        dialog.showModal();

        await renderSafely();

    } catch (error) {

        if (error.name !== "AbortError") {
            setMessage(error.message, true);
        }
    }
});










byId("imports-reset").addEventListener("click",()=>{input.value="";selected();});
function formData(){const data=new FormData();[...input.files].forEach(file=>data.append("files",file));return data;}
async function send(url){const response=await fetch(url,{method:"POST",body:formData()});const data=await response.json().catch(()=>({}));if(!response.ok)throw new Error(data.error||`Erreur HTTP ${response.status}`);return data;}
byId("imports-validate").addEventListener("click",async()=>{
  if(!input.files.length){setMessage("Sélectionnez des fichiers.",true);return;}
  setMessage("Lecture et validation des fichiers...");clearPreview();
  try {
    const data=await send("/api/imports/preview");reports=data.files;validated=data.accepted;
    byId("stat-files").textContent=reports.length;
    byId("stat-valid").textContent=reports.reduce((a,x)=>a+x.valid,0).toLocaleString("fr-FR");
    byId("stat-rejected").textContent=reports.reduce((a,x)=>a+x.rejected,0).toLocaleString("fr-FR");
    reports.forEach((r,i)=>{const b=document.createElement("button");b.textContent=r.filename;b.type="button";b.className="imports-secondary";b.setAttribute("role","tab");b.addEventListener("click",()=>selectPreview(i));byId("imports-tabs").append(b);});
    selectPreview(0);confirmBtn.disabled=!validated;
    const counters=document.querySelectorAll(".imports-file-right span:first-child");
    reports.forEach((r,i)=>{if(counters[i])counters[i].textContent=`${r.valid} événement(s)`;});
    byId("imports-selection-summary").textContent=reports.length+" fichiers sélectionnés · "+reports.reduce((a,x)=>a+x.valid,0).toLocaleString("fr-FR")+" événements valides";
    setMessage(validated?"Lot validé. Confirmez l'importation.":"Fichiers invalides : corrigez les erreurs avant de confirmer.",!validated);
  }catch(error){setMessage(error.message,true);}
});
byId("imports-confirm").addEventListener("click",async()=>{
  if(!validated)return;confirmBtn.disabled=true;setMessage("Envoi du lot en cours...");
  try { const data=await send("/api/imports/confirm");setMessage(data.message||"Fichiers reçus.");input.value="";clearPreview();byId("imports-selected").textContent="Aucun fichier sélectionné.";byId("imports-selection-summary").hidden=true;await refreshHistory();}
  catch(error){setMessage(error.message,true);confirmBtn.disabled=false;}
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
