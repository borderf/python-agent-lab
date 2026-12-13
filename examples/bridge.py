"""Serve the learner's HTML and the events feed together without a database."""
import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI()
web = Path(__file__).with_name("web")


@app.get("/events.json")
@app.get("/api/events")
def events():
    rows = json.loads((web / "events.json").read_text(encoding="utf-8"))
    return [row for row in rows if row["minutes"] <= 90]


app.mount("/", StaticFiles(directory=web, html=True))
