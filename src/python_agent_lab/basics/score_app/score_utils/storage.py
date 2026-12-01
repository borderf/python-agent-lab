import json
from pathlib import Path

PATH = Path("scores.json")

def load():
    if not PATH.exists():
        return []

    return json.loads(PATH.read_text(encoding="utf-8"))

def save(data):
    PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")