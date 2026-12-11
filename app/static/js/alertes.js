(() => {
  'use strict';

  const el = id => document.getElementById(id);

  let selected = null;
  let busy = false;
  let loading = false;
  let requestNumber = 0;

  const statuses = {
    open: 'Ouverte',
    acknowledged: 'Acquittée',
    resolved: 'Résolue'
  };

  const origins = {
    rules: 'Règles métier',
    ml: 'ML uniquement',
    hybrid: 'Règles + ML'
  };

  const format = new Intl.DateTimeFormat('fr-FR', {
    dateStyle: 'short',
    timeStyle: 'short',
    timeZone: 'UTC'
  });

  function formatUtc(value) {
    if (!value) return 'Non disponible';

    const date = new Date(value);

    return isNaN(date.getTime())
      ? String(value)
      : `${format.format(date)} UTC`;
  }

  function showMessage(message, error = false) {
    const root = el('alerts-message');
    root.textContent = message;
    root.classList.toggle('error', error);
  }

  function switchTab(target) {
    const showList = target === 'list';

    el('alerts-view-list').hidden = !showList;
    el('alerts-view-ml').hidden = showList;

    el('alerts-tab-list').classList.toggle('active', showList);
    el('alerts-tab-ml').classList.toggle('active', !showList);

    el('alerts-tab-list').setAttribute(
      'aria-selected', String(showList)
    );

    el('alerts-tab-ml').setAttribute(
      'aria-selected', String(!showList)
    );
  }

  function line(parent, label, value) {
    const div = document.createElement('div');
    const dt = document.createElement('dt');
    const dd = document.createElement('dd');

    dt.textContent = label;

    dd.textContent =
      value == null || value === ''
        ? 'Non disponible'
        : String(value);

    div.append(dt, dd);
    parent.append(div);
  }

  function updateActions() {
    const disabled = busy || loading || !selected;
    const status = selected?.status;

    el('alerts-comment').disabled = disabled;

    el('alerts-add-comment').disabled =
      disabled || !el('alerts-comment').value.trim();

    el('alerts-acknowledge').disabled =
      disabled || status !== 'open';

    el('alerts-resolve').disabled =
      disabled || status !== 'acknowledged';

    el('alerts-reset').disabled = busy;
    el('alerts-filters')
      .querySelector('button[type="submit"]').disabled = busy;
  }

  function clearSelection() {
    selected = null;

    el('alerts-detail-state').textContent =
      'Aucune sélection';

    const root = el('alerts-detail-content');

    root.replaceChildren();
    root.className = 'alerts-detail-placeholder';
    root.textContent = 'Sélectionnez une alerte';

    el('alerts-comment').value = '';

    updateActions();
  }

  function renderComments(parent, comments) {
    const section = document.createElement('section');
    section.className = 'alerts-comments-history';

    const title = document.createElement('h3');
    title.textContent = 'Historique des commentaires';
    section.append(title);

    if (!comments.length) {
      const p = document.createElement('p');
      p.textContent = 'Aucun commentaire';
      section.append(p);
    }

    comments.forEach(comment => {
      const article = document.createElement('article');

      const date = document.createElement('small');

      date.textContent = formatUtc(
        comment.created_at
      );

      const text = document.createElement('p');

      text.textContent =
        typeof comment === 'string'
          ? comment
          : comment.text;

      article.append(date, text);
      section.append(article);
    });

    parent.append(section);
  }

  function renderDetails(item) {
    selected = item;

    el('alerts-detail-state').textContent =
      statuses[item.status] || item.status;

    const root = el('alerts-detail-content');

    root.replaceChildren();
    root.className = '';

    const dl = document.createElement('dl');
    dl.className = 'alerts-definition';

    line(dl, 'Identifiant', item.id);
    line(dl, 'Détection', item.rule);

    line(
      dl, 'Origine',
      origins[item.detection_origin]
    );

    line(dl, 'IP source', item.source_ip);
    line(dl, 'Comptes', item.username);

    line(
      dl, 'Début de fenêtre',
      formatUtc(item.timestamp)
    );

    line(
      dl, 'Fin de fenêtre',
      formatUtc(item.window_end)
    );

    line(dl, 'Source', item.source?.toUpperCase());

    line(
      dl, 'Modèle',
      item.algorithm === 'one_class_svm'
        ? `One-Class SVM ${item.model_version}`
        : item.algorithm
    );

    line(dl, 'Score ML', item.score);
    line(dl, 'Seuil ML', item.threshold);

    const f = item.features || {};

    line(dl, 'Tentatives', f.total_attempts);
    line(dl, 'Échecs', f.failed_attempts);
    line(dl, 'Succès', f.successful_attempts);

    line(
      dl, 'Taux d’échec',
      f.failure_ratio == null
        ? null
        : `${(f.failure_ratio * 100).toFixed(2)} %`
    );

    line(dl, 'Comptes distincts', f.unique_users);
    line(dl, 'Comptes en échec', f.failed_users);

    line(
      dl, 'Maximum d’échecs par compte',
      f.max_failures_per_user
    );

    line(dl, 'Nombre d’événements', item.event_count);

    line(
      dl, 'Événements associés',
      (item.event_ids || []).join(', ')
    );

    line(dl, 'Création', formatUtc(item.created_at));

    line(
      dl, 'Acquittement',
      formatUtc(item.acknowledged_at)
    );

    line(
      dl, 'Résolution',
      formatUtc(item.resolved_at)
    );

    root.append(dl);

    renderComments(root, item.comments || []);

    updateActions();
  }

  function renderItems(items, preferredId = null) {
    const root = el('alerts-list');

    root.replaceChildren();
    clearSelection();

    if (!items.length) {
      const empty = document.createElement('div');
      empty.className = 'alerts-empty';

      empty.textContent =
        'Aucune alerte ne correspond aux critères.';

      root.append(empty);
      return;
    }

    items.forEach(item => {
      const button = document.createElement('button');

      button.type = 'button';
      button.className = 'alerts-list-item';

      const header = document.createElement('div');
      header.className = 'alerts-item-head';

      const name = document.createElement('strong');

      name.textContent =
        `${item.rule} · ${item.source_ip}`;

      const status = document.createElement('span');

      status.textContent =
        statuses[item.status] || item.status;

      const description = document.createElement('p');

      description.textContent =
        `${formatUtc(item.timestamp)} · ${item.source.toUpperCase()}`;

      header.append(name, status);
      button.append(header, description);

      function select() {
        root.querySelectorAll('.alerts-list-item')
          .forEach(b => b.classList.remove('is-selected'));

        button.classList.add('is-selected');

        el('alerts-comment').value = '';

        renderDetails(item);
      }

      button.addEventListener('click', () => {
        if (!busy && !loading) select();
      });

      root.append(button);

      if (item.id === preferredId) select();
    });
  }

  async function loadAlerts(preferredId = null, message = '') {
    const start = el('alerts-start').value;
    const end = el('alerts-end').value;

    if (start && end && start > end) {
      showMessage('Période invalide.', true);
      return;
    }

    const params = new URLSearchParams();

    for (const [id, name] of [
      ['alerts-status', 'status'],
      ['alerts-rule', 'rule'],
      ['alerts-source', 'source'],
      ['alerts-ip', 'source_ip']
    ]) {
      const value = el(id).value.trim();
      if (value) params.set(name, value);
    }

    if (start) {
      params.set('start', new Date(start + 'Z').toISOString());
    }

    if (end) {
      params.set('end', new Date(end + 'Z').toISOString());
    }

    params.set('limit', '200');

    const currentRequest = ++requestNumber;

    loading = true;
    updateActions();

    showMessage('Chargement des alertes...');

    try {
      const response = await fetch(
        '/api/alerts?' + params.toString()
      );

      const data = await response.json();

      if (currentRequest !== requestNumber) return;

      if (!response.ok || !data.available) {
        throw new Error(
          data.message || 'Service indisponible'
        );
      }

      el('alerts-component-state').textContent = 'Connectée';

      el('alerts-count').textContent =
        `${data.items.length} / ${data.total} alerte(s)`;

      renderItems(data.items, preferredId);

      const limited = data.total > data.items.length
        ? ' Seuls les 200 premiers résultats sont affichés.'
        : '';

      showMessage(
        (message || 'Alertes chargées.') + limited
      );

    } catch (error) {
      if (currentRequest !== requestNumber) return;

      renderItems([]);

      el('alerts-component-state').textContent =
        'Non connectée';

      el('alerts-count').textContent = 'Non disponible';

      showMessage(error.message, true);

    } finally {
      if (currentRequest === requestNumber) {
        loading = false;
        updateActions();
      }
    }
  }

  async function performAction(action) {
    if (!selected || busy || loading) return;

    const id = selected.id;
    const comment = el('alerts-comment').value.trim();

    if (action === 'comments' && !comment) return;

    if (action === 'acknowledge' &&
        selected.status !== 'open') return;

    if (action === 'resolve' &&
        selected.status !== 'acknowledged') return;

    busy = true;
    updateActions();

    try {
      const options = { method: 'POST' };

      if (action === 'comments') {
        options.headers = {
          'Content-Type': 'application/json'
        };

        options.body = JSON.stringify({ comment });
      }

      const response = await fetch(
        `/api/alerts/${encodeURIComponent(id)}/${action}`,
        options
      );

      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(
          data.message || 'Action impossible'
        );
      }

      const messages = {
        acknowledge: 'Alerte acquittée.',
        resolve: 'Alerte résolue.',
        comments: 'Commentaire enregistré.'
      };

      el('alerts-comment').value = '';

      await loadAlerts(id, messages[action]);

    } catch (error) {
      showMessage(error.message, true);

    } finally {
      busy = false;
      updateActions();
    }
  }

  async function loadMl() {
    try {
      const response = await fetch('/api/ml/status');
      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.message || 'Service ML indisponible'
        );
      }

      const state = data.trained
        ? 'Entraîné'
        : 'Non disponible';

      el('ml-algorithm').textContent =
        data.algorithm || 'Non disponible';

      el('ml-component-state').textContent = state;
      el('ml-state').textContent = state;

      el('ml-version').textContent =
        data.model_version || 'Non disponible';

      el('ml-trained-at').textContent =
        formatUtc(data.last_training);

      el('ml-threshold').textContent =
        data.threshold ?? 'Non disponible';

      el('ml-last-detection').textContent =
        formatUtc(data.last_detection_at);

      el('ml-worker').textContent =
        data.worker_active ? 'Active' : 'Inactive';

      el('ml-anomalies').textContent =
        data.anomaly_count ?? 'Non calculé';

      el('ml-message').textContent = data.message || '';

      el('ml-message').classList.remove('error');

    } catch (error) {
      el('ml-message').textContent = error.message;
      el('ml-message').classList.add('error');
    }
  }

  el('alerts-tab-list').addEventListener('click', () => {
    switchTab('list');
  });

  el('alerts-tab-ml').addEventListener('click', () => {
    switchTab('ml');
    loadMl();
  });

  el('alerts-filters').addEventListener('submit', event => {
    event.preventDefault();
    if (!busy) loadAlerts();
  });

  el('alerts-reset').addEventListener('click', () => {
    if (busy) return;

    el('alerts-filters').reset();
    loadAlerts();
  });

  el('alerts-comment').addEventListener(
    'input', updateActions
  );

  el('alerts-add-comment').addEventListener('click', () => {
    performAction('comments');
  });

  el('alerts-acknowledge').addEventListener('click', () => {
    performAction('acknowledge');
  });

  el('alerts-resolve').addEventListener('click', () => {
    performAction('resolve');
  });

  updateActions();
  loadAlerts();
  loadMl();
})();
