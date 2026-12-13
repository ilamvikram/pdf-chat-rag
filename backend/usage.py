import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

LIMIT = 20
FILE = Path(__file__).parent / "usage.json"

def _today():
    return str(datetime.now(ZoneInfo("America/Los_Angeles")).date())

def _load():
    if FILE.exists():
        data = json.loads(FILE.read_text())
        if data.get("date") == _today():
            return data
    return {"date": _today(), "used": 0, "groq_used": 0, "last": "gemini"}

def get_usage():
    data = _load()
    used = data["used"]
    return {
        "used": used,
        "limit": LIMIT,
        "remaining": max(LIMIT - used, 0),
        "groq_used": data.get("groq_used", 0),
        "provider": data.get("last", "gemini"),
    }

def add_usage(provider):
    data = _load()
    key = "used" if provider == "gemini" else "groq_used"
    data[key] = data.get(key, 0) + 1
    data["last"] = provider
    FILE.write_text(json.dumps(data))