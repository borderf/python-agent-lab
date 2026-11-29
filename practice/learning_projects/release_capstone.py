"""Run an offline transfer exercise against the existing learner contracts."""

import argparse
from contextlib import closing
import importlib
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


DOCUMENTS = [
    {"tenant_id": "platform", "source_id": "release-policy", "version": "1", "title": "发布回退规范",
     "text": "连续失败达到五次时执行回退。", "valid_from": "2026-01-01", "valid_to": "2026-07-01"},
    {"tenant_id": "platform", "source_id": "release-policy", "version": "2", "title": "发布回退规范",
     "text": "连续失败达到三次时执行回退。", "valid_from": "2026-07-01", "valid_to": None},
    {"tenant_id": "billing", "source_id": "release-policy", "version": "2", "title": "发布回退规范",
     "text": "连续失败达到两次时执行回退。", "valid_from": "2026-07-01", "valid_to": None},
]


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def effect_count(path):
    if not path.is_file():
        return 0
    with closing(sqlite3.connect(path)) as connection:
        table = connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='effects'").fetchone()
        return connection.execute("SELECT count(*) FROM effects").fetchone()[0] if table else 0


def check_knowledge(folder, core, persistence):
    db = folder / "sources.sqlite"
    for document in DOCUMENTS:
        check(persistence.put_document(db, dict(document), core=core), "新资料应成功导入")
    check(not persistence.put_document(db, dict(DOCUMENTS[1]), core=core), "重放应复用现有版本")

    def quote_first(_question, evidence):
        hit = evidence[0]
        return {"answer": hit["text"], "needs_review": True,
                "citations": [{"chunk_id": hit["chunk_id"], "quote": hit["text"]}]}

    observations = []
    for tenant, day, source in [("platform", "2026-06-30", DOCUMENTS[0]),
                                ("platform", "2026-07-01", DOCUMENTS[1]),
                                ("billing", "2026-07-01", DOCUMENTS[2])]:
        kwargs = {"tenant_id": tenant, "as_of": day, "core": core}
        hits = persistence.search(db, "发布回退", **kwargs)
        check(len(hits) == 1 and hits[0]["tenant_id"] == tenant and hits[0]["source_id"] == source["source_id"]
              and hits[0]["version"] == source["version"] and hits[0]["text"] == source["text"],
              f"候选未正确隔离 {tenant} {day}")
        reply = persistence.answer(db, "发布回退", model=quote_first, **kwargs)
        check(len(reply["citations"]) == 1, "应保留一条引用")
        citation = reply["citations"][0]
        check(citation["source_id"] == source["source_id"] and citation["version"] == source["version"]
              and citation["quote"] == source["text"] and citation["start"] == 0
              and citation["end"] == len(source["text"]), f"引用版本、原文或定位不符 {tenant} {day}")
        observations.append({"tenant": tenant, "date": day, "version": citation["version"],
                             "quote": citation["quote"]})

    def unexpected_model(*args):
        raise AssertionError("无证据时不应调用模型")

    empty = persistence.answer(db, "火星天气", tenant_id="platform", as_of="2026-07-01",
                               core=core, model=unexpected_model)
    check(empty["citations"] == [] and empty["needs_review"] is True, "无证据应请求复核")
    return {"observations": observations, "missing_evidence_needs_review": True}


def check_approval(folder, workflow):
    db, effects = folder / "tasks.sqlite", folder / "effects.sqlite"
    identity = {"tenant_id": "platform", "task_id": "release-204"}
    task = workflow.prepare(db, **identity, payload={"report": "release-204", "evidence_version": "1"})
    workflow.approve(db, **identity, expected_version=task["version"], expected_hash=task["payload_hash"])
    changed = workflow.change_payload(db, **identity, expected_version=task["version"],
                                      payload={"report": "release-204", "evidence_version": "2"})
    check(changed["version"] == task["version"] + 1, "载荷变化应递增版本")
    current = dict(identity, expected_version=changed["version"])
    try:
        workflow.resume(db, effects, **current)
    except PermissionError:
        check(effect_count(effects) == 0, "旧批准不得产生效果")
    else:
        raise AssertionError("新版载荷必须重新批准")
    workflow.approve(db, **current, expected_hash=changed["payload_hash"])
    try:
        workflow.resume(db, effects, **current, fail_after_commit=True)
    except RuntimeError as error:
        check("after commit" in str(error), "预期故障发生在效果提交之后")
    else:
        raise AssertionError("预期发生失回执故障")
    check(workflow.load(db, **identity)["status"] == "executing", "失回执后应保留待核对状态")
    receipt = workflow.resume(db, effects, **current)
    check(workflow.resume(db, effects, **current) == receipt, "重放应复用原回执")
    count = effect_count(effects)
    final = workflow.load(db, **identity)
    check(count == 1 and final["status"] == "completed" and final["receipt"] == receipt,
          "任务应与唯一效果及原回执对账")
    return {"stale_approval_rejected": True, "status": final["status"], "effect_count": count}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", default="practice.learning_projects.docpilot_reference")
    parser.add_argument("--persistence", default="practice.learning_projects.persistence_reference")
    parser.add_argument("--workflow", help="Also verify approval and replay, using this module")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="release-capstone-") as directory:
        folder = Path(directory)
        report = {"core": args.core, "persistence": args.persistence,
                  "knowledge": check_knowledge(folder, importlib.import_module(args.core),
                                               importlib.import_module(args.persistence))}
        if args.workflow:
            report["workflow"] = args.workflow
            report["approval"] = check_approval(folder, importlib.import_module(args.workflow))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
