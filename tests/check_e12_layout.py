"""Mesure des débordements et captures Chrome. Aucun GET /api/events sur la pile principale."""
import json
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from urllib.request import urlopen

from check_e12_ingestion import APP, check_lab

REFERENCE = "--reference" in sys.argv
BASE = "http://127.0.0.1:5800" if REFERENCE else APP
VIEWS = ("dashboard", "imports", "recherche", "alertes", "kibana")
PAGE = """
<!doctype html><style>body{margin:0}iframe{border:0;display:block}</style>
<iframe src="/%s" width="%d" height="1000"></iframe>
<script>
const frame = document.querySelector("iframe");
frame.addEventListener("load", () => {
  function measure() {
    const doc = frame.contentDocument;
    const root = doc.documentElement;
    const over = [...doc.querySelectorAll(".panel, .search-form, .topbar, main, .filters")]
      .filter(el => el.getBoundingClientRect().right > root.clientWidth + 1)
      .map(el => el.className);
    const error = doc.querySelector(".message.error, .alerts-message.error");
    const ok = doc.querySelector("main") && root.scrollWidth <= root.clientWidth + 1
      && !over.length && !error;
    document.title = [ok ? "PASS" : "FAIL",root.clientWidth, root.scrollWidth,
      over.join(","),error?.textContent || ""].join(" ");
  }
  measure();
  setInterval(measure, 500);
});
</script>
"""


class LayoutServer(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        if path.startswith("/screen/"):
            _, _, view, width = path.split("/")
            if view not in VIEWS:
                return self.send_error(404)
            body = (PAGE % (view, int(width))).encode()
            mime = "text/html; charset=utf-8"
        elif REFERENCE and path == "/api/events":
            # Les recherches Flask écrivent normalement dans l'historique.
            with urlopen("http://127.0.0.1:19200/security-auth-txt/_search?size=50", timeout=10) as res:
                hits = json.load(res)["hits"]
            events = [dict(id=h["_id"], index=h["_index"], data=h["_source"]) for h in hits["hits"]]
            body = json.dumps(dict(events=events, total=len(events), pagination=dict(
                page=1, total_pages=1, size=50, window_limit=10000))).encode()
            mime = "application/json"
        elif path.strip("/") in VIEWS or path.startswith(("/static/", "/api/")):
            url = BASE + self.path
            if REFERENCE and path == "/api/dashboard/summary":
                url = BASE + path + "?cache=0"
            with urlopen(url, timeout=15) as res:
                body = res.read()
                mime = res.headers["Content-Type"]
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    if not REFERENCE:
        check_lab()
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True)
    failed = []
    with TemporaryDirectory() as profile, ThreadingHTTPServer(("127.0.0.1", 0), LayoutServer) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        for view in (("kibana",) if "--kibana" in sys.argv else VIEWS):
            for width in [390, 1440]:
                name = f"{view}-{width}"
                result = subprocess.run([
                    "google-chrome", "--headless", "--disable-background-networking", "--disable-sync",
                    "--no-first-run", "--user-data-dir=" + profile, "--hide-scrollbars",
                    "--virtual-time-budget=" + ("35000" if view == "kibana" else "6000"),
                    f"--window-size={max(width, 500)},1000", "--dump-dom",
                    f"--screenshot={out / (name + '.png')}",
                    f"http://localhost:{server.server_port}/screen/{view}/{width}"
                ], capture_output=True, text=True, timeout=75, check=True)
                title = result.stdout.partition("<title>")[2].partition("</title>")[0]
                print(name, title, flush=True)
                if not title.startswith(f"PASS {width} "):
                    failed.append(name)
        server.shutdown()
    if failed:
        raise SystemExit(str(failed))
