"""Parcours Chrome automatisé contre les données de check_e9.py, sans suppression."""
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import urlopen

from check_e12_ingestion import APP, check_lab

SCRIPT = """
<script>
window.addEventListener("load", async () => {
  const get = id => document.getElementById(id);
  const form = get("history-filters");
  const rows = get("imports-history-body");
  const result = get("history-result");
  async function wait(condition, message) {
    for (let i=0; i<250; i++) {
      if (condition()) return;
      await new Promise(r => setTimeout(r, 30));
    }
    throw Error(message + " " + result.textContent);
  }
  function check(ok, text) { if (!ok) throw Error(text); }
  try {
    await wait(() => rows.rows.length === 10, "chargement");
    check([...form.elements].every(e => e.type==="submit" || e.type==="reset" || e.labels.length), "libellés");
    check(result.getAttribute("role")==="status", "annonce");
    rows.querySelector("input").click();
    get("history-next").click();
    await wait(() => get("history-page").textContent.startsWith("Page 2 "), "page suivante");
    check(!rows.querySelector("input:checked") && document.querySelector(".imports-history-tools button").disabled,
      "sélection périmée");
    get("history-prev").click();
    await wait(() => get("history-page").textContent.startsWith("Page 1 "), "page précédente");
    form.elements.filename.value = "aucun-match";
    form.requestSubmit();
    await wait(() => result.textContent.includes("Aucun import"), "vide");
    form.elements.filename.value = "";
    form.elements.expected_min.value = 20;
    form.elements.expected_max.value = 10;
    form.requestSubmit();
    await wait(() => result.classList.contains("imports-error"), "erreur");
    form.reset();
    await wait(() => rows.rows.length === 10, "réinitialisation");
    form.elements.format.value = "txt";
    form.elements.status.value = "indexed";
    form.requestSubmit();
    await wait(() => rows.querySelector("a") && rows.rows.length === 1, "filtre");
    const row = rows.rows[0];
    row.querySelector("button.imports-secondary").click();
    await wait(() => get("imports-events").querySelectorAll("tbody tr").length === 12, "aperçu");
    check(document.activeElement === get("imports-events"), "focus");
    const frame = document.createElement("iframe");
    frame.name = "logs";
    document.body.append(frame);
    const link = row.querySelector("a");
    link.target = frame.name;
    link.click();
    await wait(() => frame.contentDocument?.querySelectorAll("#search-body tr").length === 12, "logs");
    check(frame.contentDocument.getElementById("search-import").value === row.dataset.importId, "identifiant");
    document.title = "E9_PASS";
  } catch (error) { document.title = "FAIL " + error.message; }
});
</script>
"""


class Proxy(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        try:
            response = urlopen(APP + self.path, timeout=10)
        except HTTPError as exc:
            response = exc
        with response:
            body = response.read()
            if self.path == "/imports":
                body = body.replace(b"</body>", SCRIPT.encode() + b"</body>")
            self.send_response(response.status)
            self.send_header("Content-Type", response.headers["Content-Type"])
            self.end_headers()
            self.wfile.write(body)


if __name__ == "__main__":
    check_lab()
    with TemporaryDirectory() as profile, ThreadingHTTPServer(("127.0.0.1", 0), Proxy) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        result = subprocess.run([
            "google-chrome", "--headless", "--disable-background-networking", "--disable-sync",
            "--no-first-run", "--user-data-dir=" + profile, "--virtual-time-budget=80000",
            "--dump-dom", f"http://127.0.0.1:{server.server_port}/imports"
        ], capture_output=True, text=True, timeout=50, check=True)
        server.shutdown()
        title = result.stdout.partition("<title>")[2].partition("</title>")[0]
        print(title)
        assert title == "E9_PASS"
