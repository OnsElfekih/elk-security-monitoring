"""Parcours de recherche dans Chrome, uniquement avec le Flask temporaire E12.3."""
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import urlopen

BASE = "http://127.0.0.1:15823"
SCRIPT = """
<script>
window.addEventListener("load", async () => {
  const get = id => document.getElementById("search-" + id);
  const rows = () => get("body").querySelectorAll("tr").length;
  const wait = async (check, name) => {
    for (let i=0; i<500; i++) {
      if (check()) return;
      await new Promise(resolve => setTimeout(resolve,20));
    }
    throw Error(name + " " + get("message").textContent);
  };
  try {
    await wait(() => rows() === 50 && get("service").querySelector('option[value="ssh"]'), "initial");
    get("source").value = "txt";
    get("source").dispatchEvent(new Event("change"));
    get("service").value = "ssh";
    get("level").value = "__missing__";
    get("start").value = "2026-11-01T00:00";
    get("end").value = "2026-12-01T00:00";
    get("full-text").value = '"Failed password"';
    get("full-text").dispatchEvent(new Event("input"));
    await wait(() => get("count").textContent.startsWith("941 ") && rows() === 50, "filtres");
    get("next").click();
    await wait(() => get("page-label").textContent.startsWith("Page 2 ") && rows() === 50, "pagination");
    get("body").querySelector("button").click();
    await wait(() => get("detail-data").textContent.includes("security-auth-txt"), "détail");
    const first = () => get("history-body").querySelector("tr");
    await wait(() => first()?.textContent.includes("service=ssh") && first().textContent.includes("2026-12-01"), "historique");
    get("reset").click();
    await wait(() => get("summary").textContent.includes("10 000") && first().textContent.includes("all"), "reset");
    const saved = [...get("history-body").rows].find(row => row.textContent.includes("2026-12-01"));
    saved.querySelector("button").click();
    await wait(() => get("count").textContent.startsWith("941 ") && get("level").value === "__missing__"
      && get("service").value === "ssh" && get("start").value === "2026-11-01T00:00"
      && get("end").value === "2026-12-01T00:00" && rows() === 50, "rejouer");
    get("end").value = "2026-10-01T00:00";
    get("end").dispatchEvent(new Event("input"));
    await wait(() => get("message").classList.contains("error") && get("export").disabled, "fin invalide");
    document.title = "SEARCH_PASS";
  } catch (error) { document.title = "FAIL " + error.message; }
});
</script>
"""


class TestProxy(BaseHTTPRequestHandler):
    def do_GET(self):
        if not self.path.startswith(("/recherche", "/api/events", "/api/history", "/api/search/options", "/static/")):
            self.send_error(404)
            return
        try:
            response = urlopen(BASE + self.path, timeout=10)
        except HTTPError as exc:
            response = exc
        with response:
            body = response.read()
            if self.path == "/recherche":
                body = body.replace(b"</body>", SCRIPT.encode() + b"</body>")
            self.send_response(response.status)
            self.send_header("Content-Type", response.headers["Content-Type"])
            self.end_headers()
            self.wfile.write(body)


if __name__ == "__main__":
    check = subprocess.check_output(["docker", "exec", "e123-flask", "printenv", "MONGO_URI"], text=True)
    if check.strip() != "mongodb://e123-mongo:27017/e123_test":
        raise RuntimeError("Base de test requise")
    with TemporaryDirectory() as profile, ThreadingHTTPServer(("127.0.0.1", 0), TestProxy) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        result = subprocess.run([
            "google-chrome", "--headless", "--disable-background-networking", "--disable-sync",
            "--no-first-run", "--user-data-dir=" + profile, "--virtual-time-budget=90000",
            "--dump-dom", f"http://127.0.0.1:{server.server_port}/recherche"
        ], capture_output=True, text=True, timeout=45, check=True)
        server.shutdown()
        title = result.stdout.split("<title>")[1].split("</title>")[0]
        print(title)
        if title != "SEARCH_PASS":
            raise SystemExit(1)
