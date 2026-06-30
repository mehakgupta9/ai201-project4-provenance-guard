import json
from datetime import datetime, timezone

LOG_FILE = "audit_log.jsonl"


def write_log(entry):
    entry["timestamp"] = datetime.now(timezone.utc).isoformat()

    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")


def get_log(limit=10):
    entries = []

    try:
        with open(LOG_FILE, "r") as f:
            for line in f:
                entries.append(json.loads(line))
    except FileNotFoundError:
        return []

    return entries[-limit:]