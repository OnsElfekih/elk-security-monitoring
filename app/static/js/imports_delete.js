"use strict";
/* Add safe deletion UI without replacing the KAN-71 imports.js renderer. */
(() => {
  const tableBody = document.getElementById("imports-history-body");
  const container = document.querySelector(".imports-history");
  if (!tableBody || !container) return;

  const bar = document.createElement("div");
  bar.className = "imports-history-tools";
  const selectLabel = document.createElement("label");
  const all = document.createElement("input");
  all.type = "checkbox";
  all.className = "imports-select-all";
  all.setAttribute("aria-label", "Sélectionner les imports affichés");
  selectLabel.append(all, document.createTextNode("Tout sélectionner"));
  const count = document.createElement("span");
  count.textContent = "0 sélectionné(s)";
  const multi = document.createElement("button");
  multi.type = "button";
  multi.textContent = "Supprimer la sélection";
  multi.disabled = true;
  bar.append(selectLabel, count, multi);
  container.insertBefore(bar, container.querySelector(".imports-table-scroll"));
  const message = document.createElement("p");
  message.className = "imports-delete-message";
  message.setAttribute("role", "status");
  bar.after(message);

  const modal = document.createElement("dialog");
  modal.className = "imports-delete-dialog";
  const heading = document.createElement("h3");
  heading.textContent = "Confirmer la suppression";
  const explanation = document.createElement("p");
  const modeSelect = document.createElement("select");
  modeSelect.setAttribute("aria-label", "Type de suppression");
  const options = [
    ["history", "Retirer uniquement de l'historique MongoDB"],
    ["full", "Supprimer historique + fichier + logs Elasticsearch"]
  ];
  for (const [value, text] of options) {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = text;
    modeSelect.append(option);
  }
  const caution = document.createElement("p");
  caution.className = "imports-delete-explanation";
  const verifyLabel = document.createElement("label");
  verifyLabel.className = "imports-delete-acknowledge";
  const verify = document.createElement("input");
  verify.type = "checkbox";
  verify.setAttribute("aria-label", "Confirmer la suppression définitive des données");
  const verifyText = document.createElement("span");
  verifyText.textContent = "Je confirme la suppression définitive du fichier et de ses événements.";
  verifyLabel.append(verify, verifyText);
  const actions = document.createElement("div");
  actions.className = "imports-delete-actions";
  const cancel = document.createElement("button");
  cancel.type = "button";
  cancel.textContent = "Annuler";
  const go = document.createElement("button");
  go.type = "button";
  go.className = "danger";
  go.textContent = "Confirmer la suppression";
  actions.append(cancel, go);
  modal.append(heading, explanation, modeSelect, caution, verifyLabel, actions);
  document.body.append(modal);

  let importMap = new Map();
  let selectedIds = new Set();
  let busy = false;
  let lookupRunning = false;
  const updateCounter = () => {
    count.textContent = `${selectedIds.size} sélectionné(s)`;
    multi.disabled = !selectedIds.size || busy;
    const boxes = [...tableBody.querySelectorAll("input.imports-select-row")];
    all.checked = boxes.length > 0 && boxes.every(box => box.checked);
    all.indeterminate = boxes.some(box => box.checked) && !all.checked;
    all.disabled = busy || boxes.length === 0;
  };
  const announce = (text, error = false) => {
    message.textContent = text;
    message.classList.toggle("error", error);
  };

  const loadIndex = async () => {
    const response = await fetch("/api/imports", {cache: "no-store"});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Historique inaccessible");
    importMap = new Map((data.files || []).map(entry => [entry.import_id.slice(0, 8), entry]));
  };

  async function decorate() {
    if (lookupRunning || busy) return;
    const rows = [...tableBody.querySelectorAll("tr")].filter(tr => tr.cells.length === 7 && !tr.dataset.deleteUi);
    if (!rows.length) return;
    lookupRunning = true;
    try {
      await loadIndex();
      selectedIds = new Set([...selectedIds].filter(id => [...importMap.values()].some(e => e.import_id === id)));
      for (const row of rows) {
        const idPrefix = row.cells[0].textContent.trim();
        const entry = importMap.get(idPrefix);
        if (!entry) continue;
        row.dataset.deleteUi = "yes";
        const box = document.createElement("input");
        box.type = "checkbox";
        box.className = "imports-select-row";
        box.checked = selectedIds.has(entry.import_id);
        box.setAttribute("aria-label", `Sélectionner ${entry.filename}`);
        box.addEventListener("change", () => {
          if (box.checked) selectedIds.add(entry.import_id);
          else selectedIds.delete(entry.import_id);
          updateCounter();
        });
        row.cells[0].prepend(box, document.createTextNode(" "));
        const button = document.createElement("button");
        button.type = "button";
        button.className = "imports-delete-row";
        button.textContent = "Supprimer";
        button.addEventListener("click", () => openModal([entry.import_id], entry.filename));
        row.cells[6].append(button);
      }
    } catch (e) {
      announce(e.message, true);
    } finally {
      lookupRunning = false;
      updateCounter();
    }
  }

  // The original imports.js recreates the table whenever history is refreshed.
  const observer = new MutationObserver(() => {
    const undecorated = [...tableBody.querySelectorAll("tr")].some(
      tr => tr.cells.length === 7 && !tr.dataset.deleteUi
    );
    if (undecorated) void decorate();
  });
  observer.observe(tableBody, {childList: true});
  void decorate();

  all.addEventListener("change", () => {
    selectedIds.clear();
    for (const box of tableBody.querySelectorAll("input.imports-select-row")) {
      box.checked = all.checked;
      if (all.checked) {
        const row = box.closest("tr");
        const entry = importMap.get(row.cells[0].textContent.trim());
        if (entry) selectedIds.add(entry.import_id);
      }
    }
    updateCounter();
  });

  let pendingIds = [];
  const updateModeText = () => {
    const full = modeSelect.value === "full";
    caution.textContent = full
      ? "Suppression définitive : le fichier, ses événements Elasticsearch et son historique seront retirés. Les autres imports restent intacts."
      : "Seul l'enregistrement de l'historique sera supprimé. Les événements Elasticsearch et le fichier resteront conservés.";
    verifyLabel.hidden = !full;
    verify.checked = false;
    go.disabled = full;
    go.textContent = full ? "Supprimer définitivement" : "Retirer de l'historique";
  };
  modeSelect.addEventListener("change", updateModeText);
  verify.addEventListener("change", () => {
    go.disabled = busy || (modeSelect.value === "full" && !verify.checked);
  });
  const openModal = (ids, label) => {
    if (busy) return;
    pendingIds = [...ids];
modeSelect.value = "full";
    explanation.textContent = ids.length === 1
      ? `Import : ${label}. Choisissez les données à supprimer.`
      : `${ids.length} imports sélectionnés. Choisissez les données à supprimer.`;
    updateModeText();
    modal.showModal();
  };
  multi.addEventListener("click", () => openModal([...selectedIds], ""));
  cancel.addEventListener("click", () => modal.close());
  go.addEventListener("click", async () => {
    if (!pendingIds.length || busy) return;
    if (modeSelect.value === "full" && !verify.checked) return;
    busy = true;
    go.disabled = true;
    cancel.disabled = true;
    const ids = [...pendingIds];
    const mode = modeSelect.value;
    announce("Suppression en cours...");
    try {
      const response = await fetch("/api/imports/delete", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({import_ids: ids, mode})
      });
      const data = await response.json();
      if (!response.ok && !Array.isArray(data.deleted)) throw new Error(data.error || `Erreur HTTP ${response.status}`);
      const errors = data.errors || [];
      const success = data.deleted || [];
      selectedIds.clear();
      announce(`${success.length} import(s) supprimé(s).` + (errors.length
        ? ` ${errors.length} échec(s) : ${errors.map(x => x.error).join(" | ")}` : ""), !!errors.length);
      modal.close();
      document.getElementById("imports-events").hidden = true;
      document.getElementById("imports-refresh").click();
    } catch (e) {
      announce(e.message, true);
    } finally {
      busy = false;
      go.disabled = modeSelect.value === "full" && !verify.checked;
      cancel.disabled = false;
      updateCounter();
    }
  });
})();
