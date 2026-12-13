"""Run from the repository root with python -m uvicorn weekend.main:app."""
import hashlib
import os
import secrets
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from . import store
from .assistant import answer


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    text: str = Field(min_length=1, max_length=200)


def visitor(token):
    return hashlib.sha256(token.encode()).hexdigest()


def create_app(path="weekend.sqlite3", model=""):
    @asynccontextmanager
    async def lifespan(app):
        store.prepare(path)
        yield

    api = FastAPI(title="周末去哪儿", lifespan=lifespan)

    @api.exception_handler(sqlite3.OperationalError)
    async def unavailable(request, error):
        return JSONResponse({"detail": "数据库暂时不可用，请稍后刷新"}, status_code=503)

    @api.get("/api/events")
    def list_events(request: Request, response: Response, budget: int = Query(999, ge=0)):
        token = request.cookies.get("weekend_id")
        if not token:
            token = secrets.token_urlsafe(32)
            response.set_cookie("weekend_id", token, httponly=True, samesite="strict",
                                secure=os.getenv("HTTPS_ONLY") == "1", max_age=604800)
        response.headers["Cache-Control"] = "no-store"
        rows = store.events(path, visitor(token))
        return [row for row in rows if row["price"] <= budget]

    def change(event_id, request, cancel):
        token = request.cookies.get("weekend_id")
        if not token or request.headers.get("X-Weekend") != "1":
            raise HTTPException(403, "请刷新活动页后再操作")
        result = store.reserve(path, event_id, visitor(token), cancel=cancel)
        if result == "missing":
            raise HTTPException(404, "活动不存在")
        if result == "full":
            raise HTTPException(409, "名额已满")
        return {"status": result}

    @api.put("/api/bookings/{event_id}")
    def book(event_id: str, request: Request):
        return change(event_id, request, False)

    @api.delete("/api/bookings/{event_id}")
    def cancel(event_id: str, request: Request):
        return change(event_id, request, True)

    @api.post("/api/ask")
    def ask(question: Question):
        return answer(question.text, store.events(path, ""), model)

    api.mount("/", StaticFiles(directory=Path(__file__).with_name("static"), html=True))
    return api


app = create_app(os.getenv("WEEKEND_DB", "weekend.sqlite3"), os.getenv("WEEKEND_MODEL", ""))
