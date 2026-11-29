"""自由記述の AI 採点を、回答例で試して、点数の分かれ方とぶれを確かめる(採点の調整用)。

講座フォルダの単元ノートブックから自由記述の問題を読み、回答例ファイル(問題のタイトルごとに
label・expect・answer を並べた JSON)の回答を、それぞれ指定回数ずつ AI に採点させる。
**Azure OpenAI のモデルを呼び出す**(回数 = 回答例の数 × 繰り返し回数)。DB には書き込まない。

接続先・モデルは backend の設定(環境変数 AZURE_OPENAI_ENDPOINT / AZURE_OPENAI_KEY / AI_MODEL_GRADING)を使う。

使い方(016_ai_learning_portal/ で実行):
    backend/.venv/Scripts/python.exe tools/course_builder/calibrate_essay.py \
        content/<講座> tools/course_builder/sources/<講座>/essay_samples.json [--repeat 3]
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.common.constants import AnswerFormat, CellType  # noqa: E402
from app.config.settings import get_settings  # noqa: E402
from app.models import Problem  # noqa: E402
from app.services.essay_grading import EssayGradingError, grade_essay  # noqa: E402
from app.services.notebook_import import parse_notebook  # noqa: E402


def load_essays(course_dir: Path) -> dict[str, Problem]:
    """
    講座フォルダの単元から自由記述の問題を読み、タイトルで引ける形にする

    Args
    -----------------
    - course_dir: Path,                 講座フォルダ

    Returns
    -----------------
    - essays: dict[str, Problem],       タイトル → 問題(DB には登録しない)

    """
    meta = json.loads((course_dir / "course.json").read_text(encoding="utf-8"))
    essays: dict[str, Problem] = {}
    # 単元を順に解析し、自由記述の演習を Problem に移す
    for entry in meta["units"]:
        unit = parse_notebook(course_dir / entry["file"])
        for kind, _, q in unit.cells:
            if kind == CellType.EXERCISE and getattr(q, "answer_format", "") == AnswerFormat.ESSAY:
                essays[q.title] = Problem(
                    answer_format=AnswerFormat.ESSAY,
                    title=q.title,
                    prompt=q.prompt,
                    rubric=q.rubric,
                    pass_score=q.pass_score,
                    max_chars=q.max_chars,
                    explanation=q.explanation,
                )
    return essays


def main() -> None:
    """回答例を採点させ、点数・合否・ぶれを表示する。"""
    parser = argparse.ArgumentParser(description="自由記述の AI 採点を回答例で試す(Azure OpenAI を呼び出す)")
    parser.add_argument("course_dir", type=Path)
    parser.add_argument("samples", type=Path)
    parser.add_argument("--repeat", type=int, default=3, help="1つの回答例を採点させる回数")
    args = parser.parse_args()

    # 接続設定がなければ止める
    settings = get_settings()
    if not settings.ai_enabled:
        sys.exit("AI の接続情報(AZURE_OPENAI_ENDPOINT / AZURE_OPENAI_KEY)が設定されていません")
    essays = load_essays(args.course_dir)
    samples = json.loads(args.samples.read_text(encoding="utf-8"))
    total_calls = sum(len(v) for k, v in samples.items() if not k.startswith("_")) * args.repeat
    print(f"モデル: {settings.ai_model_grading} / 呼び出し回数(最大): {total_calls}(応答が壊れた場合の再試行を除く)\n")

    mismatches = 0
    # 問題ごとに、回答例を指定回数ずつ採点する
    for title, items in samples.items():
        if title.startswith("_"):
            continue
        problem = essays.get(title)
        if problem is None:
            print(f"[skip] 講座に「{title}」の自由記述がありません")
            continue
        print(f"## {title}(合格点 {problem.pass_score})")
        for item in items:
            scores: list[int] = []
            levels: list[str] = []
            for _ in range(args.repeat):
                try:
                    r = grade_essay(problem, item["answer"])
                except EssayGradingError as e:
                    print(f"   {item['label']}: 採点に失敗しました: {e}")
                    continue
                scores.append(r.score)
                levels.append("".join({"full": "◎", "half": "○", "none": "×"}[c["level"]] for c in r.feedback["criteria"]))
            if not scores:
                continue
            # 意図した評価(合格・不合格)と合っているかを、すべての回で確かめる
            verdicts = {"pass" if s >= problem.pass_score else "fail" for s in scores}
            ok = verdicts == {item["expect"]}
            mismatches += 0 if ok else 1
            spread = max(scores) - min(scores)
            print(
                f"   {'OK ' if ok else 'NG '} {item['label']}(想定 {item['expect']}): 点数 {scores} "
                f"平均 {statistics.mean(scores):.1f} ぶれ {spread} / 観点 {' '.join(levels)}"
            )
        print()
    print(f"想定と合わなかった回答例: {mismatches} 件")


if __name__ == "__main__":
    main()
