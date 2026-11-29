"""講座「ビジネス分析(基礎編)再エネの出力制御を減らす」の図・数値の材料を作る(架空のさくらエリアのデータ)。

Pyodide で実行し、CSV を出力する(run-py.mjs --save-csv で原稿フォルダの data/ に保存)。
数値は九州エリアの公表値(資源エネルギー庁・九州電力送配電の資料)を参考にした規模感の架空の値。
"""

import pandas as pd

# ---------- u01_day.csv: 最小需要日(5月の連休・晴れ)の時間帯別の需給(万kW) ----------
# 需要: 昼に下がり、夕方に上がる休日の形
demand = [720, 700, 690, 690, 700, 720, 740, 720, 690, 670, 660, 655,
          650, 655, 665, 690, 730, 800, 860, 880, 860, 820, 780, 740]
# 太陽光の発電可能量(制御しなかった場合): 12時に 900
solar = [0, 0, 0, 0, 0, 0, 20, 120, 300, 500, 700, 850,
         900, 860, 740, 560, 340, 140, 30, 0, 0, 0, 0, 0]
FIXED = 300  # 原子力・水力・地熱(長期固定電源)
BIOMASS = 40  # バイオマス
WIND = 10  # 風力
THERMAL_MIN = 110  # 火力を最低出力まで下げたときの出力
PUMP_MAX, BATTERY_MAX, EXPORT_MAX = 170, 10, 130  # 揚水のくみ上げ・蓄電池の充電・連系線での域外送電の上限

rows = []
for hour in range(24):
    must_run = FIXED + BIOMASS + WIND + solar[hour]
    # 火力は需要との差を埋める。ただし最低出力より下げない
    thermal = max(THERMAL_MIN, demand[hour] - must_run)
    surplus = must_run + thermal - demand[hour]
    # 優先給電ルールの順に余剰を吸収する: 揚水 → 蓄電池 → 域外送電 → 残りを再エネの出力制御
    pump = min(surplus, PUMP_MAX)
    battery = min(surplus - pump, BATTERY_MAX)
    export = min(surplus - pump - battery, EXPORT_MAX)
    curtail = surplus - pump - battery - export
    rows.append(
        {
            "hour": hour,
            "demand": demand[hour],
            "fixed": FIXED,
            "thermal": thermal,
            "biomass": BIOMASS,
            "wind": WIND,
            "solar_potential": solar[hour],
            "pump": pump,
            "battery": battery,
            "export": export,
            "curtail": curtail,
        }
    )
day = pd.DataFrame(rows)
print(day.to_csv(index=False))
day.to_csv("u01_day.csv", index=False)

# ---------- u03_monthly.csv: 前年度の月別の出力制御量(億kWh)と制御日数 ----------
# 合計 9.0億kWh・120日。春(3〜5月)に集中し、冷房需要の多い夏はほぼゼロ
monthly = pd.DataFrame(
    {
        "month": [4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3],
        "curtail": [2.30, 2.10, 0.40, 0.05, 0.00, 0.05, 0.30, 0.60, 0.15, 0.40, 0.70, 1.95],
        "days": [21, 19, 7, 2, 0, 1, 5, 15, 4, 11, 13, 22],
    }
)
print(monthly.to_csv(index=False))
monthly.to_csv("u03_monthly.csv", index=False)

# ---------- u03_yearly.csv: 過去5年度の出力制御率と、その要因の候補 ----------
# 接続量は毎年増えるが、制御率は春の快晴日数と連系線の利用率に左右されて上下する(九州エリアの実際の傾向を参考にした架空の値)
yearly = pd.DataFrame(
    {
        "fiscal_year": [2021, 2022, 2023, 2024, 2025],
        "capacity": [1050, 1100, 1150, 1180, 1200],  # 年度末の太陽光・風力の接続量(万kW)
        "curtail_rate": [3.6, 2.9, 7.9, 4.5, 6.0],  # 出力制御率(%)
        "clear_days": [28, 22, 36, 21, 30],  # 春(3〜5月)の快晴日数
        "holiday_demand": [700, 695, 680, 675, 665],  # 春の休日12時の平均需要(万kW)
        "tie_line_use": [85, 85, 70, 90, 95],  # 制御日の連系線の利用率(%)
    }
)
print(yearly.to_csv(index=False))
yearly.to_csv("u03_yearly.csv", index=False)
