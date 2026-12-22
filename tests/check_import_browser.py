"""Test Chrome sans interface. Seule la prévisualisation est transmise à Flask."""
import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

BASE = "http://127.0.0.1:5800"
DATA = (Path(__file__).parent / "datasets_imports/auth_txt_012.txt").read_text()
SCRIPT = """
<script>
window.addEventListener("load", async () => {
  const get = id => document.getElementById("imports-" + id);
  const input = get("input"), confirm = get("confirm"), validate = get("validate");
  const area = document.querySelector(".imports-drop");
  function check(ok, msg) { if (!ok) throw Error(msg); }
  function files(...names) {
    const dt = new DataTransfer();
    for (const name of names) dt.items.add(new File([DATA], name));
    return dt;
  }
  function choose(name) {
    input.files = files(name).files;
    input.dispatchEvent(new Event("change"));
  }
  function drag(type, ...names) {
    const event = new DragEvent(type, {dataTransfer: files(...names), bubbles:true, cancelable:true});
    area.dispatchEvent(event);
    check(event.defaultPrevented, type);
  }
  async function waitForTransfer() {
    for (let i = 0; i < 200 && get("reset").disabled; i++) await new Promise(r => setTimeout(r, 30));
    check(!get("reset").disabled, "délai dépassé");
  }
  try {
    check(!input.multiple, "sélection multiple");
    let clicks = 0;
    input.addEventListener("click", e => { e.preventDefault(); clicks++; });
    area.click();
    for (const key of ["Enter", " "]) area.dispatchEvent(new KeyboardEvent("keydown", {key}));
    check(clicks === 3, "clavier ou clic");
    drag("drop", "a.txt", "b.txt");
    check(validate.disabled && get("message").textContent.includes("un seul"), "dépôt multiple");
    drag("drop", "a.exe");
    check(validate.disabled && get("message").textContent.includes("non autorisé"), "extension déposée");
    drag("dragover", "test.txt");
    check(area.classList.contains("dragging"), "survol");
    drag("drop", "test.txt");
    check(!area.classList.contains("dragging") && !validate.disabled, "dépôt");
    const send = XMLHttpRequest.prototype.send;
    let measured = 0;
    XMLHttpRequest.prototype.send = function(body) {
      this.upload.addEventListener("progress", e => { if (e.isTrusted && e.loaded) measured++; });
      this.upload.dispatchEvent(new ProgressEvent("progress", {lengthComputable:true, loaded:1, total:4}));
      return send.call(this, body);
    };
    validate.click();
    check(confirm.disabled && validate.disabled, "transfert");
    check(!get("transfer").hidden && get("progress").value === 25, "progression");
    drag("drop", "autre.txt");
    check(get("selected").textContent.includes("test.txt"), "remplacement en cours");
    await waitForTransfer();
    check(!confirm.disabled, get("message").textContent);
    check(measured && get("progress").value === 100, "fin du transfert");
    check(get("preview").querySelectorAll("tbody tr").length === 10, "échantillon");
    check(document.getElementById("stat-valid").textContent === "12", "total");
    confirm.click();
    check(get("progress").value === 25 && confirm.disabled, "second transfert");
    await waitForTransfer();
    check(get("message").textContent === "Confirmation simulée" && measured >= 2, "confirmation");
    choose("test.txt");
    validate.click();
    await waitForTransfer();
    check(!confirm.disabled, "validation avant remplacement");
    choose("autre.txt");
    check(confirm.disabled && get("transfer").hidden && !get("preview").querySelector("table"), "aperçu périmé");
    choose("erreur.exe");
    check(confirm.disabled && validate.disabled, "extension");
    choose("annuler.txt");
    get("reset").click();
    check(confirm.disabled && validate.disabled, "annuler");
    document.title = "IMPORT_PASS";
  } catch (e) { document.title = "FAIL " + e.message; }
});
</script>
""".replace("[DATA]", "[" + json.dumps(DATA) + "]")


class PreviewOnly(BaseHTTPRequestHandler):
    def respond(self, body, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] == "/api/imports":
            self.respond(b'{"files":[],"total":0,"pagination":{"page":1,"total_pages":0}}', "application/json")
        elif self.path == "/imports" or self.path.startswith("/static/"):
            with urlopen(BASE + self.path, timeout=10) as res:
                body = res.read()
                if self.path == "/imports":
                    body = body.replace(b"</body>", SCRIPT.encode() + b"</body>")
                self.respond(body, res.headers["Content-Type"])
        else:
            self.send_error(404)

    def do_POST(self):
        from urllib.request import Request
        if self.path == "/api/imports/confirm":
            self.rfile.read(int(self.headers["Content-Length"]))
            self.respond('{"message":"Confirmation simulée"}'.encode(), "application/json")
            return
        if self.path != "/api/imports/preview":
            self.send_error(403)
            return
        body = self.rfile.read(int(self.headers["Content-Length"]))
        request = Request(BASE + self.path, body, {"Content-Type": self.headers["Content-Type"]})
        with urlopen(request, timeout=10) as res:
            self.respond(res.read(), "application/json")


if __name__ == "__main__":
    with TemporaryDirectory() as profile, ThreadingHTTPServer(("127.0.0.1", 0), PreviewOnly) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        result = subprocess.run([
            "google-chrome", "--headless", "--disable-background-networking", "--disable-sync",
            "--no-first-run", "--user-data-dir=" + profile, "--virtual-time-budget=15000",
            "--dump-dom", f"http://127.0.0.1:{server.server_port}/imports"
        ], capture_output=True, text=True, timeout=45, check=True)
        server.shutdown()
        title = result.stdout.split("<title>")[1].split("</title>")[0]
        print(title)
        if title != "IMPORT_PASS":
            raise SystemExit(1)
