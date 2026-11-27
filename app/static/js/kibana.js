async function checkKibanaStatus() {
    const element = document.getElementById(
        "kibana-status"
    );

    try {
        const response = await fetch(
            "/api/kibana/status"
        );

        if (!response.ok) {
            throw new Error("Erreur de vérification");
        }

        const data = await response.json();

        element.textContent = data.available
            ? "Disponible"
            : "Indisponible";

    } catch (error) {
        element.textContent = "Indisponible";
    }
}

checkKibanaStatus();

setInterval(() => {
    if (!document.hidden) {
        checkKibanaStatus();
    }
}, 30000);
