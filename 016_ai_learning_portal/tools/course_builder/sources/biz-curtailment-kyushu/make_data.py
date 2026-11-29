"""講座「ビジネス分析(実践編)九州エリアの出力制御を読み解く」の図・数値の材料のうち、公表資料の数値を CSV にする。

Pyodide で実行し、CSV を出力する(run-py.mjs --save-csv で原稿フォルダの data/ に保存)。
日ごとの前日指示と当日実績(data/kyushu_daily.csv)は、extract_kyushu.py で九州電力送配電の Excel から作る。

出典:
- 年度別の実績: 資源エネルギー庁「再生可能エネルギー出力制御の長期見通し等について」2026年8月6日(次世代電力系統WG 第12回 資料1-1)
- 接続量: 九州電力送配電「2025年度出力制御見通しについて」2025年9月24日、「2026年度出力制御見通しについて」2025年12月24日、
  資源エネルギー庁 2026年8月6日 資料1-1(2026年3月末)
- 最小需要日の需給: 資源エネルギー庁 2026年8月6日 資料1-1(九州 2026年5月4日 12時)
- 月別の制御日数: 電力広域的運営推進機関「九州エリアの…公平性の検証結果(2025年度実施分)」2026年11月11日
"""

import pandas as pd

# ---------- annual.csv: 年度別の出力制御率・制御量・総需要(九州エリア) ----------
annual = pd.DataFrame(
    {
        "fiscal_year": [2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025],
        "curtail_rate": [0.9, 4.0, 2.9, 3.9, 3.0, 8.3, 4.8, 5.8],  # 出力制御率(%)
        "curtail_kwh": [1.0, 4.6, 4.0, 5.3, 4.5, 12.9, 7.5, 9.8],  # 年間の制御量(億kWh)
        "demand_kwh": [864, 844, 837, 853, 845, 849, 880, 869],  # 年間の総需要(億kWh)
    }
)
print(annual.to_csv(index=False))
annual.to_csv("annual.csv", index=False)

# ---------- capacity.csv: 太陽光・風力の接続量(各年度末、万kW) ----------
capacity = pd.DataFrame(
    {
        "fiscal_year": list(range(2012, 2026)),
        "capacity": [154, 314, 517, 663, 746, 835, 904, 1002, 1088, 1154, 1216, 1274, 1308, 1347],
    }
)
print(capacity.to_csv(index=False))
capacity.to_csv("capacity.csv", index=False)

# ---------- minday_2026.csv: 最小需要日(2026年5月4日 12時)の需給(万kW。発電はプラス、吸収はマイナス) ----------
minday = pd.DataFrame(
    {
        "item": ["nuclear_hydro_geo", "thermal", "biomass", "solar", "wind", "other",
                 "pumping", "battery", "interconnector", "curtailment"],
        "value": [478, 83, 60, 890, 48, 31, -136, 0, -175, -591],
    }
)
print(minday.to_csv(index=False))
minday.to_csv("minday_2026.csv", index=False)

# ---------- days_fy2025.csv: 2025年度の月別の制御日数(広域機関の公表値、合計129日) ----------
days = pd.DataFrame(
    {
        "month": [4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3],
        "days": [22, 20, 8, 2, 0, 1, 5, 17, 4, 12, 14, 24],
    }
)
print(days.to_csv(index=False))
days.to_csv("days_fy2025.csv", index=False)
