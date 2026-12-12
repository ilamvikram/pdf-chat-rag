import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

LIMIT = 20
FILE = Path(__file__).parent / "usage.json"

def _today():
    return str(datetime.now(ZoneInfo("America/Los_Angeles")).date())

def get_usage():
    used = 0
    if FILE.exists():
        data = json.loads(FILE.read_text())
        if data["date"] == _today():
            used = data["used"]
    return {"used": used, "limit": LIMIT, "remaining": max(LIMIT - used, 0)}

def add_usage():
    used = get_usage()["used"] + 1
    FILE.write_text(json.dumps({"date": _today(), "used": used}))