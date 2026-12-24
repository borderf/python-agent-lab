"""Pause and resume across two SQLite connections. Writes a mock receipt only."""
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class Request(TypedDict):
    request_id: str
    category: str
    approved: bool


def review(state):
    choice = interrupt({"operation": "open_ticket", "category": state["category"],
                        "request_id": state["request_id"]})
    return {"approved": choice is True}


def issue(path, state):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS receipt (id TEXT PRIMARY KEY, category TEXT NOT NULL)")
        db.execute("INSERT INTO receipt VALUES (?, ?) ON CONFLICT(id) DO NOTHING",
                   (state["request_id"], state["category"]))
        existing, = db.execute("SELECT category FROM receipt WHERE id=?", (state["request_id"],)).fetchone()
        if existing != state["category"]:
            raise ValueError("同一请求号对应不同工单类别")
        return db.execute("SELECT COUNT(*) FROM receipt").fetchone()[0]


def graph(saver, ledger):
    def open_ticket(state):
        issue(ledger, state)
        return {"approved": True}

    builder = StateGraph(Request)
    builder.add_node("review", review)
    builder.add_node("open_ticket", open_ticket)
    builder.add_edge(START, "review")
    builder.add_conditional_edges("review", lambda s: "open_ticket" if s["approved"] else END)
    builder.add_edge("open_ticket", END)
    return builder.compile(checkpointer=saver)


def demo(folder, decision):
    checkpoint = str(folder / "graph.db")
    ledger = folder / "business.db"
    config = {"configurable": {"thread_id": "demo-1"}}
    request = {"request_id": "R1", "category": "vpn", "approved": False}
    with SqliteSaver.from_conn_string(checkpoint) as saver:
        paused = graph(saver, ledger).invoke(request, config)
        print("等待确认", paused["__interrupt__"][0].value)
    with SqliteSaver.from_conn_string(checkpoint) as saver:
        state = graph(saver, ledger).invoke(Command(resume=decision), config)
        print("审批", state["approved"])
    if state["approved"]:
        print("模拟重复投递后的回执数", issue(ledger, state))
    return ledger


if __name__ == "__main__":
    for choice in (False, True):
        with TemporaryDirectory() as tmp:
            demo(Path(tmp), choice)
