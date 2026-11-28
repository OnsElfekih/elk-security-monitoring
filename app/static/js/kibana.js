// KAN-73 — Dashboard intégré, recherche KQL et rechargement après sauvegarde dans Kibana.
async function checkKibanaStatus() {
    const element = document.getElementById('kibana-status');
    if (!element) return;
    try {
        const response = await fetch('/api/kibana/status', {cache:'no-store'});
        if (!response.ok) throw new Error('Statut HTTP ' + response.status);
        const data = await response.json();
        element.textContent = data.available ? 'Disponible' : 'Indisponible';
    } catch (_) {
        element.textContent = 'Indisponible';
    }
}

function configureKibanaFrame() {
    const frame = document.getElementById('kibana-dashboard-frame');
    const refresh = document.getElementById('kibana-reload');
    const message = document.getElementById('kibana-frame-message');
    if (!frame || !refresh) return;
    refresh.addEventListener('click', () => {
        // Recharger le dashboard enregistré : mises à jour des visualisations visibles.
        // Le rechargement remet à zéro les filtres saisis dans l'iframe.
        if (message) message.textContent = 'Rechargement du tableau de bord Kibana…';
        frame.src = frame.src;
    });
    frame.addEventListener('load', () => {
        if (message) message.textContent = 'Tableau de bord chargé. Utilisez la barre KQL et les filtres dans Kibana.';
    });
}

checkKibanaStatus();
configureKibanaFrame();
setInterval(() => { if (!document.hidden) checkKibanaStatus(); }, 30000);
