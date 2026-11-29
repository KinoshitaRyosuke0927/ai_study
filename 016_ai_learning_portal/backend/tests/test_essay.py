"""自由記述(AI 採点)のテスト。AI は偽のクライアントに差し替え、Azure のモデルは呼ばない。"""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import nbformat
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.ai.client import AIUnavailableError, set_ai_client
from app.common.constants import AnswerFormat, CellType, ProblemKind
from app.infra import db
from app.models import Cell, Course, Problem, Submission, Unit, User
from app.services.essay_grading import EssayGradingError, parse_response
from app.services.essay_limit import JST, today_start_in_db_clock
from app.services.notebook_import import NotebookFormatError, parse_notebook, parse_quiz

RUBRIC = [
    {"points": 40, "criterion": "目的が書かれている"},
    {"points": 30, "criterion": "指標が書かれている"},
    {"points": 30, "criterion": "制約に触れている"},
]

_ESSAY_CELL = """<!-- @question
type: essay
title: 問いを立てる
max_chars: 200
pass_score: 70
rubric: 40 目的が書かれている
rubric: 30 指標が書かれている
rubric: 30 制約に触れている
hint: 4つの要素を入れます。
explanation: 模範解答の例です。
-->
依頼を問いに言い換えてください。
"""


class FakeAI:
    """到達度を決め打ちで返す偽の AI クライアント(呼び出しを記録する)。"""

    def __init__(self, levels=("full", "full", "full"), responses=None, error=False):
        self.levels = levels
        self.responses = list(responses or [])
        self.error = error
        self.calls: list[tuple[str, str, str]] = []

    def complete_json(self, system_prompt: str, user_prompt: str, model: str) -> str:
        self.calls.append((system_prompt, user_prompt, model))
        if self.error:
            raise AIUnavailableError("接続できません")
        if self.responses:
            return self.responses.pop(0)
        return json.dumps(
            {
                "criteria": [{"no": i, "level": lv, "comment": f"観点{i}のコメント"} for i, lv in enumerate(self.levels, 1)],
                "overall": "総評です",
            },
            ensure_ascii=False,
        )


def _login(name: str, password: str) -> TestClient:
    """ログイン済みのクライアントを返す。"""
    from app.main import app

    c = TestClient(app)
    assert c.post("/api/auth/login", json={"login_name": name, "password": password}).status_code == 200
    return c


@pytest.fixture()
def essay(seeded):
    """サンプル講座の単元1の末尾に自由記述の演習を追加し、(単元 ID, 問題 ID) を返す。"""
    with db.new_session() as session:
        course = session.scalar(select(Course).where(Course.slug == "statistics-basics"))
        unit = session.scalar(select(Unit).where(Unit.course_id == course.id, Unit.position == 1))
        problem = Problem(
            course_id=course.id,
            unit_id=unit.id,
            kind=ProblemKind.EXERCISE,
            position=99,
            answer_format=AnswerFormat.ESSAY,
            title="問いを立てる",
            prompt="依頼を問いに言い換えてください。",
            rubric=RUBRIC,
            pass_score=70,
            max_chars=50,
            explanation="模範解答の例です。",
            verify_status="verified",
        )
        session.add(problem)
        session.flush()
        session.add(Cell(unit_id=unit.id, position=999, cell_type=CellType.EXERCISE, source="", problem_id=problem.id))
        session.commit()
        return unit.id, problem.id


# ---------- 取り込み ----------
def _write_nb(tmp_path: Path, sources: list[str], name: str = "unit.ipynb") -> Path:
    """Markdown セルだけのノートブックを書き出す。"""
    nb = nbformat.v4.new_notebook()
    nb.cells = [nbformat.v4.new_markdown_cell(s) for s in sources]
    path = tmp_path / name
    nbformat.write(nb, str(path))
    return path


def test_parse_essay_question(tmp_path):
    unit = parse_notebook(_write_nb(tmp_path, ["# 単元\n概要", _ESSAY_CELL]))
    q = [c for t, _, c in unit.cells if t == CellType.EXERCISE][0]
    assert q.answer_format == AnswerFormat.ESSAY
    assert q.rubric == RUBRIC
    assert (q.pass_score, q.max_chars, q.title, q.hint) == (70, 200, "問いを立てる", "4つの要素を入れます。")
    assert q.prompt == "依頼を問いに言い換えてください。"


@pytest.mark.parametrize(
    "old,new,message",
    [
        ("rubric: 30 制約に触れている\n", "", "合計を 100"),
        ("rubric: 40 目的が書かれている", "rubric: 目的が書かれている", "配点 観点"),
        ("pass_score: 70", "pass_score: 0", "pass_score"),
        ("max_chars: 200", "max_chars: 3000", "max_chars"),
        ("explanation: 模範解答の例です。\n", "", "explanation"),
    ],
)
def test_parse_essay_errors(tmp_path, old, new, message):
    source = _ESSAY_CELL.replace(old, new)
    with pytest.raises(NotebookFormatError, match=message):
        parse_notebook(_write_nb(tmp_path, ["# 単元\n概要", source]))


def test_essay_not_allowed_in_quiz(tmp_path):
    with pytest.raises(NotebookFormatError, match="小テストでは使えません"):
        parse_quiz(_write_nb(tmp_path, ["# 小テスト", _ESSAY_CELL.replace("title: 問いを立てる\n", "unit: 1\n")], "quiz.ipynb"))


# ---------- 応答の読み取りと点数の計算 ----------
def _problem() -> Problem:
    return Problem(answer_format=AnswerFormat.ESSAY, rubric=RUBRIC, pass_score=70, max_chars=200)


def test_parse_response_scores_on_server():
    text = json.dumps(
        {
            "criteria": [
                {"no": 1, "level": "full", "comment": "a"},
                {"no": 2, "level": "half", "comment": "b"},
                {"no": 3, "level": "none", "comment": "c"},
            ],
            "overall": "x",
            "total": 100,  # AI が答えた合計は使わない
        }
    )
    r = parse_response(_problem(), text)
    # 40 + 30 // 2 + 0 = 55 点で不合格
    assert (r.score, r.passed) == (55, False)
    assert [c["points"] for c in r.feedback["criteria"]] == [40, 15, 0]
    assert r.feedback["criteria"][1]["criterion"] == "指標が書かれている"


@pytest.mark.parametrize(
    "text",
    [
        "not json",
        json.dumps({"criteria": [{"no": 1, "level": "full"}]}),  # 観点の数が合わない
        json.dumps({"criteria": [{"no": i, "level": "great"} for i in (1, 2, 3)]}),  # 到達度が不正
    ],
)
def test_parse_response_rejects_broken(text):
    with pytest.raises(EssayGradingError):
        parse_response(_problem(), text)


# ---------- 提出 API ----------
def test_submit_essay_pass_and_unit_view(essay):
    unit_id, pid = essay
    fake = FakeAI(levels=("full", "full", "half"))
    set_ai_client(fake)
    c = _login("learner", "pw-learner")
    res = c.post(f"/api/problems/{pid}/submit-essay", json={"answer": "目的と指標と制約を書いた回答"}).json()
    # 40 + 30 + 15 = 85 点で合格。合格したので模範解答を返す
    assert (res["graded"], res["passed"], res["score"], res["pass_score"]) == (True, True, 85, 70)
    assert res["model_answer"] == "模範解答の例です。"
    assert res["remaining_today"] == 2
    assert res["feedback"]["overall"] == "総評です"
    # 回答は区切りで囲んで AI に渡す
    assert "<answer>\n目的と指標と制約を書いた回答\n</answer>" in fake.calls[0][1]
    # 単元を開くと、前回の結果・残り回数・模範解答が付く
    unit = c.get(f"/api/units/{unit_id}").json()
    ex = [cell["exercise"] for cell in unit["cells"] if cell["exercise"] and cell["exercise"]["problem_id"] == pid][0]
    assert (ex["passed"], ex["last_score"], ex["remaining_today"], ex["max_chars"]) == (True, 85, 2, 50)
    assert ex["model_answer"] == "模範解答の例です。"


def test_submit_essay_fail_hides_model_answer(essay):
    unit_id, pid = essay
    set_ai_client(FakeAI(levels=("full", "none", "none")))
    c = _login("learner", "pw-learner")
    res = c.post(f"/api/problems/{pid}/submit-essay", json={"answer": "目的だけ"}).json()
    assert (res["graded"], res["passed"], res["score"], res["model_answer"]) == (True, False, 40, None)
    unit = c.get(f"/api/units/{unit_id}").json()
    ex = [cell["exercise"] for cell in unit["cells"] if cell["exercise"] and cell["exercise"]["problem_id"] == pid][0]
    assert (ex["passed"], ex["model_answer"], ex["last_feedback"]["criteria"][0]["points"]) == (False, None, 40)


def test_daily_limit_for_learner_not_admin(essay):
    _, pid = essay
    fake = FakeAI(levels=("none", "none", "none"))
    set_ai_client(fake)
    c = _login("learner", "pw-learner")
    for expected in (2, 1, 0):
        assert c.post(f"/api/problems/{pid}/submit-essay", json={"answer": "回答"}).json()["remaining_today"] == expected
    # 4回目は記録せず、AI も呼ばない
    res = c.post(f"/api/problems/{pid}/submit-essay", json={"answer": "回答"}).json()
    assert (res["graded"], res["remaining_today"]) == (False, 0) and "上限" in res["message"]
    assert len(fake.calls) == 3
    # 管理者は上限なし(残り回数は None)
    a = _login("admin", "pw-admin")
    for _ in range(4):
        res = a.post(f"/api/problems/{pid}/submit-essay", json={"answer": "回答"}).json()
        assert (res["graded"], res["remaining_today"]) == (True, None)


def test_yesterday_submissions_do_not_count(essay):
    _, pid = essay
    set_ai_client(FakeAI())
    c = _login("learner", "pw-learner")
    # 日本時間の今日0時より前の提出を3件入れておく
    with db.new_session() as session:
        start = today_start_in_db_clock(session)
        learner = session.scalar(select(User).where(User.login_name == "learner"))
        for _ in range(3):
            session.add(Submission(user_id=learner.id, problem_id=pid, answer="昨日", created_at=start - timedelta(minutes=1)))
        session.commit()
    res = c.post(f"/api/problems/{pid}/submit-essay", json={"answer": "今日の回答"}).json()
    assert (res["graded"], res["remaining_today"]) == (True, 2)


def test_not_graded_cases_do_not_count(essay):
    _, pid = essay
    c = _login("learner", "pw-learner")
    # 空欄・文字数の超過は AI を呼ばずに返す
    fake = FakeAI()
    set_ai_client(fake)
    assert c.post(f"/api/problems/{pid}/submit-essay", json={"answer": "  "}).json()["graded"] is False
    res = c.post(f"/api/problems/{pid}/submit-essay", json={"answer": "あ" * 51}).json()
    assert res["graded"] is False and "50 字以内" in res["message"]
    assert fake.calls == []
    # AI の呼び出しの失敗は回数に数えない
    set_ai_client(FakeAI(error=True))
    res = c.post(f"/api/problems/{pid}/submit-essay", json={"answer": "回答"}).json()
    assert (res["graded"], res["remaining_today"]) == (False, 3) and "採点できませんでした" in res["message"]
    # 応答が2回とも壊れていれば失敗(1回目だけなら、やり直して採点する)
    broken = FakeAI(responses=["broken", "broken"])
    set_ai_client(broken)
    assert c.post(f"/api/problems/{pid}/submit-essay", json={"answer": "回答"}).json()["graded"] is False
    assert len(broken.calls) == 2
    retry = FakeAI(responses=["broken"])
    set_ai_client(retry)
    res = c.post(f"/api/problems/{pid}/submit-essay", json={"answer": "回答"}).json()
    assert (res["graded"], res["remaining_today"], len(retry.calls)) == (True, 2, 2)
    with db.new_session() as session:
        assert session.scalar(select(Submission).where(Submission.problem_id == pid).order_by(Submission.id.desc())).score == 100


def test_essay_completes_unit_only_when_passed(essay):
    unit_id, pid = essay
    c = _login("learner", "pw-learner")
    # 単元の他の演習を先に済ませた状態にするため、他の演習を正解扱いで記録する
    with db.new_session() as session:
        learner = session.scalar(select(User).where(User.login_name == "learner"))
        others = session.scalars(
            select(Problem).where(Problem.unit_id == unit_id, Problem.kind == ProblemKind.EXERCISE, Problem.id != pid)
        ).all()
        for p in others:
            session.add(Submission(user_id=learner.id, problem_id=p.id, answer="x", passed=True))
        session.commit()
    set_ai_client(FakeAI(levels=("full", "none", "none")))
    assert c.post(f"/api/problems/{pid}/submit-essay", json={"answer": "回答"}).json()["unit_completed"] is False
    set_ai_client(FakeAI())
    res = c.post(f"/api/problems/{pid}/submit-essay", json={"answer": "回答"}).json()
    assert (res["unit_completed"], res["unit_newly_completed"]) == (True, True)


def test_today_start_is_jst_midnight(engine):
    # SQLite の時計は UTC。日本時間の今日0時は、UTC では前日の15時
    with db.new_session() as session:
        start = today_start_in_db_clock(session)
    jst_now = datetime.now(timezone.utc).astimezone(JST)
    expected = jst_now.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc).replace(tzinfo=None)
    assert start == expected


def test_admin_editor_keeps_essay_read_only(essay):
    unit_id, pid = essay
    a = _login("admin", "pw-admin")
    course_id = None
    with db.new_session() as session:
        course_id = session.get(Unit, unit_id).course_id
    editor = a.get(f"/api/authoring/courses/{course_id}").json()
    unit = [u for u in editor["units"] if u["id"] == unit_id][0]
    cells = unit["cells"]
    essay_cell = [c for c in cells if c["problem"] and c["problem"]["id"] == pid][0]
    assert essay_cell["problem"]["rubric"] == RUBRIC and essay_cell["problem"]["pass_score"] == 70
    # 画面から問題文や合格点を書き換えて保存しても、自由記述の問題は変わらない
    essay_cell["problem"]["prompt"] = "書き換え"
    essay_cell["problem"]["pass_score"] = 10
    body = {
        "title": unit["title"],
        "summary": unit["summary"],
        "goals": unit["goals"],
        "estimated_minutes": unit["estimated_minutes"],
        "cells": [{"id": c["id"], "cell_type": c["cell_type"], "source": c["source"], "problem": c["problem"]} for c in cells],
    }
    assert a.put(f"/api/authoring/units/{unit_id}", json=body).status_code == 200
    with db.new_session() as session:
        p = session.get(Problem, pid)
        assert (p.prompt, p.pass_score) == ("依頼を問いに言い換えてください。", 70)
    # 新しく自由記述の問題を作ることはできない
    body["cells"].append(
        {"cell_type": "exercise", "source": "", "problem": {"answer_format": "essay", "prompt": "新しい問題"}}
    )
    assert a.put(f"/api/authoring/units/{unit_id}", json=body).status_code == 400
