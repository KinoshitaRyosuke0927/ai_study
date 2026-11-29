"""九州電力送配電の公表データ(Excel)から、日ごとの表を作る。

- data/kyushu_daily.csv    : 前日指示と当日実績(2018〜2025年度)
- data/kyushu_dayahead.csv : 出力制御を行った日の、前日計画の電源別の内訳(2023〜2025年度)

元データ(docs/appendix/ に置く。講座には含めない):
- 九州電力送配電「過去の出力制御実績_九州本土」
- 九州電力送配電「日別の需要想定・需給状況・再エネ出力抑制の必要性(2023年度、2024年度、2025年度)」
Pyodide ではなく、ローカルの Python(標準ライブラリのみ)で実行する。

使い方(016_ai_learning_portal/ で実行):
    python -I tools/course_builder/sources/biz-curtailment-kyushu/extract_kyushu.py

出力する列:
    fy               年度(4月始まり)
    date             制御の対象日
    prev_curtail_low 前日指示の制御量の下限(オフラインで前日に確定させる量。万kW)
    prev_curtail_up  前日指示の制御量の上限(最大の誤差を見込んだ量。万kW)
    actual_curtail   当日の実績(速報)の制御量(万kW)。制御しなかった日は 0
    prev_* / actual_* 最大余剰の時刻の需要・揚水と蓄電池・域外送電・供給力・再エネ出力(万kW)
"""

import csv
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
APPENDIX = HERE.parents[3] / "docs" / "appendix"
SRC = APPENDIX / "過去の出力制御実績＿九州本土.xlsx"
DEST = HERE / "data" / "kyushu_daily.csv"
SRC_DAYAHEAD = APPENDIX / "日別の需要想定・需給状況・再エネ出力抑制の必要性（2023年度、2024年度、2025年度）.xlsx"
DEST_DAYAHEAD = HERE / "data" / "kyushu_dayahead.csv"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
# 行を見つけるための見出し(改行を除いて含むかで判定する)
LABELS = {
    "period": "出力制御期間",
    "curtail": "再エネ出力制御量",
    "demand": "エリア需要",
    "pump": "大容量蓄電池",
    "export": "域外送電",
    "supply": "供給力",
    "re": "(再掲)再エネ出力",
}
ZEN = str.maketrans("０１２３４５６７８９", "0123456789")


def read_sheets(path: Path) -> list[tuple[str, list[list[str]]]]:
    """xlsx の全シートを、文字列の2次元リストとして読む。

    Args:
        path: xlsx ファイル
    Returns:
        (シート名, 行のリスト) のリスト
    """
    z = zipfile.ZipFile(path)
    # 共有文字列を読む
    shared = []
    for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
        shared.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))
    # シート名とファイルの対応を読む
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = {r.get("Id"): r.get("Target") for r in rels}
    sheets = []
    for sh in wb.find("m:sheets", NS):
        root = ET.fromstring(z.read("xl/" + target[sh.get(f"{{{NS['r']}}}id")].replace("xl/", "").lstrip("/")))
        rows = []
        # 行ごとにセルの値を取り出す(列の位置を保つ)
        for row in root.iter(f"{{{NS['m']}}}row"):
            vals = {}
            for c in row.findall("m:c", NS):
                v = c.find("m:v", NS)
                if c.get("t") == "s" and v is not None:
                    val = shared[int(v.text)]
                elif c.get("t") == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter(f"{{{NS['m']}}}t"))
                else:
                    val = v.text if v is not None else ""
                letters = re.match(r"[A-Z]+", c.get("r")).group(0)
                col = 0
                for ch in letters:
                    col = col * 26 + ord(ch) - 64
                vals[col - 1] = (val or "").strip()
            rows.append([vals.get(k, "") for k in range(max(vals) + 1)] if vals else [])
        sheets.append((sh.get("name"), rows))
    return sheets


def to_float(v: str) -> float | None:
    """数値に変換する。「244※2」のように注記記号が付いた値は、先頭の数値を使う。数値でなければ None。"""
    try:
        return float(v)
    except (TypeError, ValueError):
        m = re.match(r"\s*(-?\d+(?:\.\d+)?)\s*※", v or "")
        return float(m.group(1)) if m else None


def to_date(v: str, fy: int) -> date | None:
    """Excel のシリアル値か「10/13（土）」形式の文字列を日付にする。

    Args:
        v: セルの文字列
        fy: 年度
    Returns:
        日付または None
    """
    f = to_float(v)
    if f is not None and f > 30000:
        return date(1899, 12, 30) + timedelta(days=int(f))
    m = re.match(r"\s*([0-9０-９１]+)\s*/\s*([0-9０-９]+)", v or "")
    if m:
        mo, dd = int(m.group(1).translate(ZEN)), int(m.group(2).translate(ZEN))
        return date(fy if mo >= 4 else fy + 1, mo, dd)
    return None


def parse_sheet(rows: list[list[str]], fy: int) -> list[dict]:
    """1年度分のシートを、日ごとの辞書のリストにする。

    Args:
        rows: シートの全行
        fy: 年度
    Returns:
        日ごとの辞書のリスト
    """
    # 見出しの行(「前日指示」がある行)と、各項目の行を探す
    head_r = next(i for i, r in enumerate(rows) if any(c.startswith("（前日指示）") for c in r))
    rr = {}
    for i, row in enumerate(rows):
        for key, label in LABELS.items():
            if key not in rr and any(label in c.replace("\n", "") and len(c) < 80 for c in row[:8]):
                rr[key] = i

    def cell(key: str, c: int) -> str:
        """項目の行の c 列の値(範囲外は空文字)。"""
        r = rows[rr[key]]
        return r[c] if c < len(r) else ""

    header = rows[head_r]
    cols = [i for i, c in enumerate(header) if c.startswith("（前日指示）")]
    out = []
    # 前日指示の列ごとに、次の「速報」(2018年度は「当日見直し」)の列を組にする
    for k, c in enumerate(cols):
        nxt = cols[k + 1] if k + 1 < len(cols) else len(header)
        s = next((j for j in range(c + 1, nxt) if header[j].startswith(("（速報）", "（当日見直し）"))), None)
        if s is None:
            continue
        # 前日指示の制御量は「下限 ※ ～ 上限」の形のことがある
        lo = to_float(cell("curtail", c))
        up = to_float(cell("curtail", c + 3)) if cell("curtail", c + 2) == "～" else lo
        # 実績が空欄・「出力制御なし」の日は、制御しなかった日として 0 にする
        act = to_float(cell("curtail", s))
        rec = {
            "fy": fy,
            "date": to_date(cell("period", c), fy).isoformat(),
            "prev_curtail_low": lo or 0.0,
            "prev_curtail_up": up,
            "actual_curtail": act if act is not None else 0.0,
        }
        for key in ("demand", "pump", "export", "supply", "re"):
            rec[f"prev_{key}"] = to_float(cell(key, c))
            rec[f"actual_{key}"] = to_float(cell(key, s))
        out.append(rec)
    return out


def parse_dayahead(path: Path) -> list[dict]:
    """「日別の需要想定・需給状況・再エネ出力抑制の必要性」の「必要性」シートから、前日計画の電源別の内訳を取り出す。

    Args:
        path: xlsx ファイル
    Returns:
        日ごとの辞書のリスト(出力制御を行った日。値は下げ調整力が最小の時刻の前日計画、万kW)
    """
    labels = {"(F)": "thermal_adjustable", "(G)": "thermal_other", "(L)": "nuclear", "(J)": "hydro",
              "(K)": "geothermal", "(H)": "biomass_dedicated", "(I)": "biomass_local", "(E-1)": "solar",
              "(E-2)": "forecast_error", "(A)": "demand", "(C-1)": "pumping", "(C-2)": "battery",
              "(B-1)": "export"}
    out = {}
    for name, rows in read_sheets(path):
        # 「必要性YYYYMM(n)」のシートだけを使う
        if not name.startswith("必要性"):
            continue
        dr = next((i for i, r in enumerate(rows) if any("下げ調整力最小時刻" in c for c in r)), None)
        if dr is None:
            continue
        # 記号(F)(L)などから各項目の行を探す。風力は太陽光(E-1)の次の行
        rr = {}
        for i, r in enumerate(rows):
            for c in r[:5]:
                key = labels.get(c.split("　")[0].strip())
                if key and key not in rr:
                    rr[key] = i
        if "solar" in rr:
            rr["wind"] = rr["solar"] + 1
        # 日付のある列ごとに値を読む
        for j, v in enumerate(rows[dr]):
            f = to_float(v)
            if f is None or f < 40000:
                continue
            rec = {"date": (date(1899, 12, 30) + timedelta(days=int(f))).isoformat()}
            for key, i in rr.items():
                val = to_float(rows[i][j]) if j < len(rows[i]) else None
                # 揚水・蓄電池・域外送電は資料ではマイナスで書かれているため、吸収量としてプラスにする
                rec[key] = abs(val) if (val is not None and key in ("pumping", "battery", "export")) else val
            out[rec["date"]] = rec
    return [out[k] for k in sorted(out)]


def write_csv(dest: Path, records: list[dict]) -> None:
    """辞書のリストを CSV に書き出す。"""
    dest.parent.mkdir(exist_ok=True)
    fields = list(dict.fromkeys(k for r in records for k in r))
    with dest.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(records)
    print("保存:", dest, len(records), "行")


def main() -> None:
    """全年度のシートを読み、日付順に CSV へ書き出す。"""
    sys.stdout.reconfigure(encoding="utf-8")
    # 前日計画の電源別の内訳(2023〜2025年度)
    write_csv(DEST_DAYAHEAD, parse_dayahead(SRC_DAYAHEAD))
    records = []
    for name, rows in read_sheets(SRC):
        # シート名は「2025年度」の形
        fy = int(re.match(r"(\d{4})", name).group(1))
        recs = parse_sheet(rows, fy)
        records.extend(recs)
        print(fy, "前日指示", len(recs), "日 / 実施", sum(1 for r in recs if r["actual_curtail"] > 0), "日")
    records.sort(key=lambda r: r["date"])
    write_csv(DEST, records)


if __name__ == "__main__":
    main()
