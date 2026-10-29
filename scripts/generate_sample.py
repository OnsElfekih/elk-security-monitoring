from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import json

folder = Path(__file__).resolve().parents[1] / "data" / "inbox"
folder.mkdir(parents=True, exist_ok=True)
event_id = "evt-" + uuid4().hex
event = {
    "event_id": event_id,
    "import_id": "smoke-s1",
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "event_type": "authentication",
    "user_id": "user_01",
    "source_ip": "192.0.2.10",
    "service": "portal",
    "action": "login",
    "outcome": "failure",
    "level": "WARN",
    "message": "Invalid credentials"
}
destination = folder / (event_id + ".jsonl")
temporary = destination.with_suffix(".tmp")
temporary.write_text(json.dumps(event) + "\n", encoding="utf-8")
temporary.replace(destination)
print(destination)
print(event_id)
