"""JEPX のスポット市場の取引結果(年度ごとの CSV)から、講座の図に使う集計表を作る。

- data/jepx_monthly.csv : 月ごとのシステムプライスの平均と最高(2020〜2025年度)
- data/jepx_fy.csv      : 年度ごとのシステムプライスの平均と最高
- data/jepx_winter2020.csv : 2020年12月〜2021年1月の、日ごとの平均と最高

元データ(docs/appendix/jepx_spot/ に置く。講座には含めない):
- 日本卸電力取引所(JEPX)「スポット市場 取引結果」spot_summary_YYYY.csv(年度ごと、30分ごと)
  JEPX のウェブサイトの条件(出所を明示して利用する)に従い、講座には出典を書く。
Pyodide ではなく、ローカルの Python(標準ライブラリのみ)で実行する。

使い方(016_ai_learning_portal/ で実行):
    python -I tools/course_builder/sources/biz-procurement-basics/extract_jepx.py

平均は、30分ごとのシステムプライスの単純平均(取引量による重み付けはしない)。
"""

import csv
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC_DIR = HERE.parents[3] / "docs" / "appendix" / "jepx_spot"
DATA = HERE / "data"
YEARS = range(2020, 2026)
# CSV の列の位置(受渡日・システムプライス)
COL_DATE = 0
COL_PRICE = 5


def read_prices(fy: int) -> list[tuple[str, float]]:
    """1年度分の CSV から、(受渡日, システムプライス) の一覧を読む。

    Args:
        fy: 年度(4月始まり)
    Returns:
        (YYYY/MM/DD, 円/kWh) のリスト
    """
    path = SRC_DIR / f"spot_summary_{fy}.csv"
    # JEPX の CSV は Shift_JIS(cp932)で、1行目は見出し
    with path.open(encoding="cp932", newline="") as f:
        rows = list(csv.reader(f))[1:]
    return [(r[COL_DATE], float(r[COL_PRICE])) for r in rows if r]


def write_csv(dest: Path, header: list[str], rows: list[list]) -> None:
    """表を CSV に書き出す。"""
    dest.parent.mkdir(exist_ok=True)
    with dest.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print("保存:", dest.name, len(rows), "行")


def main() -> None:
    """年度ごとの CSV を読み、月ごと・年度ごと・2020年度冬の日ごとの集計を書き出す。"""
    sys.stdout.reconfigure(encoding="utf-8")
    monthly = defaultdict(list)
    yearly = defaultdict(list)
    daily = defaultdict(list)
    # 1. 年度ごとに読み、月・年度・日の単位にまとめる
    for fy in YEARS:
        for d, p in read_prices(fy):
            ym = d[:7].replace("/", "-")
            monthly[(fy, ym)].append(p)
            yearly[fy].append(p)
            if "2020/12/01" <= d <= "2021/01/31":
                daily[d.replace("/", "-")].append(p)
    # 2. 月ごとの平均と最高
    write_csv(DATA / "jepx_monthly.csv", ["fy", "month", "avg", "max"],
              [[fy, ym, round(sum(v) / len(v), 2), max(v)] for (fy, ym), v in sorted(monthly.items())])
    # 3. 年度ごとの平均と最高
    write_csv(DATA / "jepx_fy.csv", ["fy", "avg", "max"],
              [[fy, round(sum(v) / len(v), 2), max(v)] for fy, v in sorted(yearly.items())])
    # 4. 2020年度冬(2020年12月〜2021年1月)の日ごとの平均と最高
    write_csv(DATA / "jepx_winter2020.csv", ["date", "avg", "max"],
              [[d, round(sum(v) / len(v), 2), max(v)] for d, v in sorted(daily.items())])


if __name__ == "__main__":
    main()
