"use strict";
(() => {
  const get = id => document.getElementById(id);
  const form = get("search-form");
  const tbody = get("search-body");
  let currentPage = 1;
  let currentFilters = new URLSearchParams();
  let requestSerial = 0;
  let items = [];
  let searchTimer = null;
  let optionTimer = null;
  let optionsSerial = 0;
  let currentIps = [];

  let currentKeywords = [];
  let keywordOptionsSerial = 0;
  let keywordTimer = null;
  const qField = get("search-q");
  const qList = get("search-q-list");
  const qCombo = get("search-q-combo");
  const selectedHistory = new Set();
  const ipField = get("search-ip");
  const ipList = get("search-ip-list");
  const ipToggle = get("search-ip-toggle");
  const ipCombo = get("search-ip-combo");
  let activeOption = -1;

  function scheduleSearch(delay=450) {
    clearTimeout(searchTimer);
    requestSerial++;
    get("search-prev").disabled = get("search-next").disabled = true;
    get("search-export").disabled = true;
    currentPage = 1;
    searchTimer = setTimeout(runSearch, delay);
  }

  function closeIpOptions() {
    ipList.hidden = true;
    ipField.setAttribute("aria-expanded", "false");
    activeOption = -1;
  }

  function renderIpOptions() {
    ipList.replaceChildren();
    const typed = ipField.value.trim().toLowerCase();
    const matches = currentIps.filter(ip => String(ip).toLowerCase().includes(typed));
    if (!matches.length) {
      const empty = document.createElement("span");
      empty.className = "search-options-empty";
      empty.textContent = typed ? "Aucune IP trouvée. Vous pouvez saisir une autre IP." : "Aucune IP disponible.";
      ipList.append(empty);
    }
    for (const [index, ip] of matches.entries()) {
      const option = document.createElement("button");
      option.type = "button";
      option.id = `search-ip-option-${index}`;
      option.setAttribute("role", "option");
      option.setAttribute("aria-selected", "false");
      option.className = "search-ip-option";
      option.textContent = ip;
      option.addEventListener("pointerdown", event => event.preventDefault());
      option.addEventListener("click", () => {
        ipField.value = ip;
        closeIpOptions();
        scheduleSearch(0);
      });
      ipList.append(option);
    }
    ipList.hidden = false;
    ipField.setAttribute("aria-expanded", "true");
  }

  function moveIpSelection(delta) {
    const options = [...ipList.querySelectorAll('[role="option"]')];
    if (!options.length) return;
    activeOption = (activeOption + delta + options.length) % options.length;
    options.forEach((node,i) => {
      node.classList.toggle("active", i === activeOption);
      node.setAttribute("aria-selected", String(i === activeOption));
    });
    options[activeOption].scrollIntoView({block:"nearest"});
  }

  function populateFilter(id, values, title, missing = false) {
    const field = get(id);
    const selected = field.value;
    field.replaceChildren(new Option(title, ""));
    if (missing) field.add(new Option("Non renseigné", "__missing__"));
    for (const name of values) field.add(new Option(name, name));
    restoreFilter(field, selected);
  }

  function restoreFilter(field, value) {
    if (field.tagName === "SELECT" && value && ![...field.options].some(o => o.value === value)) {
      field.add(new Option(value, value));
    }
    field.value = value;
  }

  async function loadOptions(prefix = "") {
    const serial = ++optionsSerial;
    const query = new URLSearchParams();
    if (get("search-source").value) query.set("source", get("search-source").value);
    if (prefix) query.set("ip_prefix", prefix);
    try {
      const result = await fetchJson(`/api/search/options?${query}`);
      if (serial !== optionsSerial) return;
      currentIps = result.ips || [];
      populateFilter("search-attack", result.attacks || [], "Toutes les classes");
      populateFilter("search-level", result.levels || [], "Tous les niveaux", true);
      populateFilter("search-service", result.services || [], "Tous les services", true);
      if (!ipList.hidden) renderIpOptions();
    } catch (error) {
      if (serial !== optionsSerial) return;
      currentIps = [];
      if (!ipList.hidden) {
        ipList.replaceChildren();
        const note = document.createElement("span");
        note.className = "search-options-empty";
        note.textContent = "Suggestions indisponibles. La saisie reste possible.";
        ipList.append(note);
      }
    }
  }

  function closeKeywordOptions() {
    qList.hidden = true;
    qField.setAttribute("aria-expanded", "false");
  }
  function renderKeywordOptions() {
    qList.replaceChildren();
    const typed = qField.value.trim().toLowerCase();
    const matches = currentKeywords.filter(v => String(v).toLowerCase().startsWith(typed));
    if (!matches.length) {
      const hint = document.createElement("span");
      hint.className = "search-options-empty";
      hint.textContent = "Aucune suggestion. Vous pouvez saisir un autre mot-clé.";
      qList.append(hint);
    }
    for (const value of matches) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "search-ip-option";
      button.setAttribute("role", "option");
      button.textContent = value;
      button.addEventListener("pointerdown", ev => ev.preventDefault());
      button.addEventListener("click", () => {
        qField.value = value;
        closeKeywordOptions();
        scheduleSearch(0);
      });
      qList.append(button);
    }
    qList.hidden = false;
    qField.setAttribute("aria-expanded", "true");
  }
  async function loadKeywordOptions() {
    const serial = ++keywordOptionsSerial;
    const params = new URLSearchParams();
    const src = get("search-source").value;
    if (src) params.set("source", src);
    if (qField.value.trim()) params.set("q_prefix", qField.value.trim());
    try {
      const data = await fetchJson(`/api/search/options?${params}`);
      if (serial !== keywordOptionsSerial) return;
      currentKeywords = data.keywords || [];
      if (!qList.hidden || document.activeElement === qField) renderKeywordOptions();
    } catch (err) {
      if (serial !== keywordOptionsSerial) return;
      currentKeywords = [];
      if (!qList.hidden) renderKeywordOptions();
    }
  }
  function scheduleKeywordOptions() {
    clearTimeout(keywordTimer);
    keywordTimer = setTimeout(loadKeywordOptions, 250);
  }

  function scheduleOptions(prefix) {
    clearTimeout(optionTimer);
    optionTimer = setTimeout(() => loadOptions(prefix), 230);
  }


  function message(text, isError = false) {
    const el = get("search-message");
    el.textContent = text;
    el.classList.toggle("error", isError);
  }
  function cell(text) {
    const td = document.createElement("td");
    td.textContent = text == null || text === "" ? "—" : String(text);
    return td;
  }
  function rowMessage(text, cols, target) {
    const tr = document.createElement("tr");
    const td = cell(text);
    td.colSpan = cols;
    td.className = "search-message-cell";
    tr.append(td);
    target.replaceChildren(tr);
  }
  function displayDate(input) {
    if (!input) return "—";
    const parsed = new Date(input);
    return Number.isNaN(parsed.getTime()) ? String(input) : parsed.toLocaleString("fr-FR", {timeZone:"UTC"}) + " UTC";
  }
  function sourceForIndex(index) {
    return {"security-network":"network","security-auth-json":"json","security-auth-txt":"txt"}[index] || null;
  }
  function sourceLabel(index) {
    return {"security-network":"Réseau","security-auth-json":"JSON","security-auth-txt":"TXT"}[index] || index || "—";
  }
  function field(data, names) {
    for (const name of names) if (data?.[name] != null && data[name] !== "") return data[name];
    return "—";
  }
  function readForm() {
    const p = new URLSearchParams();

    for (const name of [
      "q",
      "full_text",
      "import_id",
      "source",
      "source_ip",
      "attack_label",
      "status",
      "level",
      "service",
      "sort_by",
      "order"
    ]) {
      const value =
        form.elements.namedItem(name)?.value?.trim() || "";

      if (value) p.set(name, value);
    }

    for (const name of ["start", "end"]) {
      const value = form.elements.namedItem(name).value;
      if (value) p.set(name, value + "Z");
    }
    p.set("size", get("search-size").value);

    return p;
  }
  function filtersFromHistory(h) {
    const mapping = {
      full_text: h.full_text || "",
      import_id: h.filters?.import_id || "",
      q: h.keyword || "", source: h.source === "all" ? "" : (h.source || ""),
      source_ip: h.filters?.source_ip || "", attack_label: h.filters?.attack_label || "",
      status: h.filters?.status || "",
      level: h.filters?.level || "", service: h.filters?.service || "",
      start: (h.filters?.start || "").replace(/Z$/, ""),
      end: (h.filters?.end || "").replace(/Z$/, "")
    };
    for (const [key,value] of Object.entries(mapping)) {
      const field = form.elements.namedItem(key);
      if (field) restoreFilter(field, value);
    }
    currentPage = 1;
    loadOptions(mapping.source_ip);
    scheduleSearch(0);
  }
  async function fetchJson(url) {
    const res = await fetch(url, {headers:{"Accept":"application/json"}});
    const payload = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(payload.message || payload.error || `Erreur HTTP ${res.status}`);
    return payload;
  }
  function showRows(list) {
    tbody.replaceChildren();
    if (!list.length) {rowMessage("Aucun événement pour ces filtres.", 10, tbody);return;}
    for (const e of list) {
      const d = e.data || {};
      const tr = document.createElement("tr");
      const eventType = field(d,["event_type","event_category","scenario","attack_label","message"]);
      const cols = [displayDate(d["@timestamp"]),sourceLabel(e.index),field(d,["source_ip"]),field(d,["username","user.name","account","user_name"]),eventType,field(d,["level"]),field(d,["service"]),field(d,["status","outcome","attack_label"]),field(d,["source_file"] )];
      for (const value of cols) tr.append(cell(value));
      const actions = document.createElement("td");
      const b = document.createElement("button");
      b.type = "button";
      b.className = "search-secondary";
      b.textContent = "Ouvrir";
      b.addEventListener("click", () => showDetail(e));
      actions.append(b);tr.append(actions);tbody.append(tr);
    }
  }
  async function showDetail(event) {
    const detail = get("search-detail");
    detail.hidden = false;
    get("search-detail-data").textContent = "Chargement...";
    detail.scrollIntoView({behavior:"smooth",block:"nearest"});
    try {
      const source = sourceForIndex(event.index);
      if (!source) throw new Error("Source non reconnue");
      const path = `/api/events/${encodeURIComponent(source)}/${encodeURIComponent(event.id)}`;
      const data = await fetchJson(path);
      get("search-detail-data").textContent = JSON.stringify(data.event || event, null, 2);
    } catch (e) {get("search-detail-data").textContent = e.message;}
  }
  async function runSearch() {
    const serial = ++requestSerial;
    currentFilters = readForm();
    const p = new URLSearchParams(currentFilters);
    p.set("page", String(currentPage));

    get("search-detail").hidden = true;
    get("search-prev").disabled = get("search-next").disabled = true;
    get("search-export").disabled = true;
    rowMessage("Recherche en cours...", 10, tbody);
    message("Recherche Elasticsearch en cours...");
    try {
      const response = await fetchJson(`/api/events?${p.toString()}`);
      if (serial !== requestSerial) return;
      items = response.events || [];
      showRows(items);
      const pagination = response.pagination || {};
      get("search-count").textContent = `${Number(response.total || 0).toLocaleString("fr-FR")} résultat(s)`;
      get("search-summary").textContent = `Affichage de ${items.length} événement(s) · tri par ${get("search-sort").value} ${get("search-order").value}`;
      get("search-page-label").textContent = response.total
        ? `Page ${pagination.page} sur ${pagination.total_pages} · ${pagination.size} par page`
        : "Aucun résultat";
      if (response.total > pagination.window_limit) {
        get("search-summary").textContent += " · Seuls les 10 000 premiers résultats sont paginés. L’export couvre tous les résultats.";
      }
      get("search-export").disabled = false;
      get("search-prev").disabled = !pagination.has_previous;
      get("search-next").disabled = !pagination.has_next;
      message("Recherche terminée.");
      refreshHistory();
    } catch (error) {
      if (serial !== requestSerial) return;
      items = [];
      rowMessage(error.message, 10, tbody);
      get("search-count").textContent = "Résultats indisponibles";
      get("search-summary").textContent = "";
      get("search-page-label").textContent = "";
      get("search-prev").disabled = true;
      get("search-next").disabled = true;
      message(error.message, true);
    }
  }
  function updateSelectedHistoryControls() {
    const button = get("search-delete-history");
    button.disabled = selectedHistory.size === 0;
    button.textContent = `Supprimer la sélection (${selectedHistory.size})`;
    const checks = [...document.querySelectorAll(".search-history-checkbox")];
    const all = get("search-history-all");
    all.checked = checks.length > 0 && checks.every(c => c.checked);
    all.indeterminate = checks.some(c => c.checked) && !all.checked;
  }
  async function refreshHistory() {
    const body = get("search-history-body");
    try {
      const res = await fetchJson("/api/history?page=1&size=10");
      get("search-clear-history").disabled = !res.total;
      body.replaceChildren();
      selectedHistory.clear();
      if (!(res.history || []).length) {
        rowMessage("Aucune recherche enregistrée.",7,body);
        updateSelectedHistoryControls();
        return;
      }
      for (const h of res.history) {
        const tr = document.createElement("tr");
        const selectTd = document.createElement("td");
        const check = document.createElement("input");
        check.type = "checkbox";
        check.className = "search-history-checkbox";
        check.value = h.id;
        check.setAttribute("aria-label", `Sélectionner la recherche du ${displayDate(h.searched_at)}`);
        check.addEventListener("change", () => {
          if (check.checked) selectedHistory.add(h.id);
          else selectedHistory.delete(h.id);
          updateSelectedHistoryControls();
        });
        selectTd.append(check);
        tr.append(selectTd);
        const filters = Object.entries(h.filters || {}).filter(([,v]) => v).map(([k,v]) => `${k}=${v === "__missing__" ? "non renseigné" : v}`).join(", ");
        for (const v of [displayDate(h.searched_at),h.source,[h.keyword, h.full_text ? `Plein texte : ${h.full_text}` : ""].filter(Boolean).join(" | ") || "—",filters || "—",h.total]) tr.append(cell(v));
        const action = document.createElement("td");
        const button = document.createElement("button");
        button.type = "button";
        button.className = "search-secondary";
        button.textContent = "Rejouer";
        button.addEventListener("click", () => filtersFromHistory(h));
        action.append(button);
        tr.append(action);
        body.append(tr);
      }
      updateSelectedHistoryControls();
    } catch (error) {
      get("search-clear-history").disabled = true;
      rowMessage("Historique indisponible : " + error.message, 7, body);
      selectedHistory.clear();
      updateSelectedHistoryControls();
    }
  }
  get("search-history-all").addEventListener("change", event => {
    for (const check of document.querySelectorAll(".search-history-checkbox")) {
      check.checked = event.target.checked;
      if (check.checked) selectedHistory.add(check.value);
      else selectedHistory.delete(check.value);
    }
    updateSelectedHistoryControls();
  });
  get("search-delete-history").addEventListener("click", async () => {
    const ids = [...selectedHistory];
    if (!ids.length || !window.confirm(`Supprimer définitivement ${ids.length} recherche(s) de l'historique ?`)) return;
    const button = get("search-delete-history");
    button.disabled = true;
    const status = get("search-history-message");
    try {
      const res = await fetch("/api/search/history/delete", {
        method: "POST",
        headers: {"Content-Type": "application/json", "Accept": "application/json"},
        body: JSON.stringify({ids}),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.error || `Erreur HTTP ${res.status}`);
      status.textContent = `${data.deleted} recherche(s) supprimée(s).`;
      status.classList.remove("error");
      await refreshHistory();
    } catch (error) {
      status.textContent = error.message;
      status.classList.add("error");
      updateSelectedHistoryControls();
    }
  });
  // Fenêtre intégrée : confirmation explicite avant suppression globale.
  const clearDialog = get("search-clear-dialog");
  const clearPhrase = get("search-clear-phrase");
  const clearAccept = get("search-clear-accept");
  const clearCancel = get("search-clear-cancel");
  const clearFeedback = get("search-clear-feedback");
  const clearTrigger = get("search-clear-history");
  const confirmationText = "SUPPRIMER TOUT";
  let clearPending = false;

  function validateClearPhrase() {
    clearAccept.disabled = clearPending || clearPhrase.value.trim() !== confirmationText;
    if (!clearPending) {
      clearFeedback.textContent = clearAccept.disabled
        ? "La suppression reste désactivée tant que la confirmation n'est pas saisie."
        : "Confirmation saisie. Vous pouvez supprimer l'historique.";
      clearFeedback.classList.remove("error");
    }
  }

  clearTrigger.addEventListener("click", async () => {
    if (clearTrigger.disabled || clearPending) return;
    clearPhrase.value = "";
    clearFeedback.textContent = "La suppression reste désactivée tant que la confirmation n'est pas saisie.";
    clearFeedback.classList.remove("error");
    clearAccept.textContent = "Supprimer définitivement";
    validateClearPhrase();
    get("search-clear-count").textContent = "Toutes les recherches";
    try {
      const history = await fetchJson("/api/history?page=1&size=10");
      const total = Number(history.total || 0);
      get("search-clear-count").textContent = `${total.toLocaleString("fr-FR")} recherche(s)`;
      if (!total) { clearTrigger.disabled = true; return; }
    } catch (_) { /* La confirmation peut s'ouvrir si le compteur est indisponible. */ }
    if (!clearDialog.open) clearDialog.showModal();
    clearPhrase.focus();
  });

  clearPhrase.addEventListener("input", validateClearPhrase);
  clearCancel.addEventListener("click", () => { if (!clearPending) clearDialog.close(); });
  clearDialog.addEventListener("cancel", event => {
    if (clearPending) event.preventDefault();
  });
  clearDialog.addEventListener("click", event => {
    if (event.target === clearDialog && !clearPending) clearDialog.close();
  });

  clearAccept.addEventListener("click", async () => {
    if (clearPending || clearPhrase.value.trim() !== confirmationText) return;
    clearPending = true;
    clearAccept.disabled = true;
    clearCancel.disabled = true;
    clearAccept.textContent = "Suppression...";
    clearFeedback.textContent = "Suppression de l'historique en cours...";
    try {
      const response = await fetch("/api/search/history/clear", {
        method: "POST",
        headers: {"Content-Type": "application/json", "Accept": "application/json"},
        body: JSON.stringify({confirmation: confirmationText}),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.error || `Erreur HTTP ${response.status}`);
      clearDialog.close();
      await refreshHistory();
      const status = get("search-history-message");
      status.textContent = `${data.deleted} recherche(s) supprimée(s) de l'historique.`;
      status.classList.remove("error");
    } catch (error) {
      clearFeedback.textContent = error.message;
      clearFeedback.classList.add("error");
    } finally {
      clearPending = false;
      clearCancel.disabled = false;
      clearAccept.textContent = "Supprimer définitivement";
      validateClearPhrase();
    }
  });
  form.addEventListener("submit", event => event.preventDefault());
  for (const control of form.querySelectorAll("input, select")) {
    if (control === ipField || control === qField || control.id === "search-full-text") continue;
    const eventType = control.tagName === "SELECT" ? "change" : "input";
    control.addEventListener(eventType, () => {
      if (control.id === "search-source") {
        // Do not retain class from a previous source if it is unavailable.
        get("search-attack").value = "";
        get("search-level").value = "";
        get("search-service").value = "";
        loadOptions(ipField.value.trim());
        loadKeywordOptions();
      }
      scheduleSearch(250);
    });
  }

  get("search-full-text").addEventListener("input", () => {
    currentPage = 1;
    scheduleSearch(500);
  });

  qField.addEventListener("focus", () => {renderKeywordOptions(); loadKeywordOptions();});
  qField.addEventListener("input", () => {renderKeywordOptions(); scheduleKeywordOptions(); scheduleSearch(480);});
  qField.addEventListener("keydown", event => {
    if (event.key === "Escape") closeKeywordOptions();
    if (event.key === "Enter" && !qList.hidden) {
      const first = qList.querySelector('[role="option"]');
      if (first) {event.preventDefault(); first.click();}
    }
  });
  get("search-q-toggle").addEventListener("click", () => {
    if (qList.hidden) {qField.focus(); renderKeywordOptions(); loadKeywordOptions();}
    else closeKeywordOptions();
  });
  ipField.addEventListener("focus", () => {
    renderIpOptions();
    scheduleOptions(ipField.value.trim());
  });
  ipField.addEventListener("input", () => {
    renderIpOptions();
    scheduleOptions(ipField.value.trim());
    scheduleSearch(500);
  });
  ipField.addEventListener("keydown", event => {
    if (event.key === "Escape") closeIpOptions();
    if (event.key === "ArrowDown") {
      event.preventDefault();
      if (ipList.hidden) renderIpOptions();
      moveIpSelection(1);
    }
    if (event.key === "ArrowUp") {event.preventDefault();moveIpSelection(-1);}
    if (event.key === "Enter" && !ipList.hidden && activeOption >= 0) {
      event.preventDefault();
      const options = ipList.querySelectorAll('[role="option"]');
      options[activeOption]?.click();
    }
  });
  ipToggle.addEventListener("click", () => {
    if (ipList.hidden) {
      ipField.focus();
      renderIpOptions();
      loadOptions(ipField.value.trim());
    } else closeIpOptions();
  });
  document.addEventListener("pointerdown", event => {
    if (!ipCombo.contains(event.target)) closeIpOptions();
    if (!qCombo.contains(event.target)) closeKeywordOptions();
  });
  get("search-reset").addEventListener("click",()=>{form.reset();closeIpOptions();closeKeywordOptions();currentPage=1;loadOptions();loadKeywordOptions();scheduleSearch(0);});
  get("search-prev").addEventListener("click",()=>{if(currentPage>1){currentPage--;runSearch();}});
  get("search-next").addEventListener("click",()=>{currentPage++;runSearch();});
  get("search-export").addEventListener("click",()=>{const params=new URLSearchParams(currentFilters);params.delete("size");window.location.assign(`/api/events/export?${params.toString()}`);});
  get("search-close-detail").addEventListener("click",()=>{get("search-detail").hidden=true;});
  get("search-refresh-history").addEventListener("click",refreshHistory);
  get("search-import").value = new URLSearchParams(location.search).get("import_id") || "";
  loadOptions();
  loadKeywordOptions();
  runSearch();
})();
