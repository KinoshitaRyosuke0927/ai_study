"""講座「ビジネス分析(基礎編)卸電力価格の高騰と調達リスクに備える」の図・数値の材料を作る(架空のほしまち電力のデータ)。

Pyodide で実行し、CSV を出力する(run-py.mjs --save-csv で原稿フォルダの data/ に保存)。
実在の市場(JEPX)の集計は extract_jepx.py で別に作る。ここで作るのは講座用の架空の値。
"""

import numpy as np
import pandas as pd

# ---------- u03_monthly.csv: 高騰した年の、月ごとのエリアの市場価格と、ほしまち電力のスポット市場からの調達 ----------
# 月の並び(4月始まり)
MONTHS = ["Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar"]
# さくらエリアの市場価格の月平均(30分ごとの価格の単純平均、円/kWh)。12か月の平均は 22.0
PRICE = [17, 15, 19, 24, 27, 23, 19, 20, 27, 34, 22, 17]
# ほしまち電力のスポット市場からの調達量(億kWh)。冬と夏に多い。合計 6.0
VOLUME = [0.44, 0.40, 0.44, 0.52, 0.60, 0.50, 0.42, 0.45, 0.56, 0.67, 0.56, 0.44]
# 1日の中で価格の高い時間帯(朝・夕方)に多く買うことによる上乗せの重み。暖房・冷房の需要が多い月ほど大きい
INTRADAY_WEIGHT = [0.6, 0.5, 0.7, 1.1, 1.3, 0.9, 0.6, 0.8, 1.3, 1.6, 1.2, 0.7]
# 年間のスポット市場の調達単価(調達量で重み付けした平均)を 27.0円にする
TARGET_UNIT = 27.0

price = np.array(PRICE, dtype=float)
volume = np.array(VOLUME)
weight = np.array(INTRADAY_WEIGHT)
# 1. 月ごとの調達単価 = 月平均の価格 × (1 + 上乗せ率)。上乗せ率は重みに比例させ、年間の調達単価が目標になるように決める
k = (TARGET_UNIT * volume.sum() - (volume * price).sum()) / (volume * price * weight).sum()
unit = np.round(price * (1 + k * weight), 1)
# 2. 丸めの誤差を、調達量が最も多い月で調整する
diff = TARGET_UNIT * volume.sum() - (volume * unit).sum()
j = int(np.argmax(volume))
unit[j] = round(unit[j] + diff / volume[j], 1)
pd.DataFrame({"month": MONTHS, "area_price": price, "volume": volume, "unit_price": unit}).to_csv(
    "u03_monthly.csv", index=False)

# ---------- u03_day.csv: 高騰した年の、寒い1月の平日の、30分ごとの市場価格と、ほしまち電力の調達量 ----------
slot = np.arange(48)
hour = slot / 2
# 市場価格(円/kWh): 深夜は低く、朝(8〜10時)と夕方(17〜20時)に高い。昼は太陽光で少し下がる
day_price = (22
             + 22 * np.exp(-((hour - 9.0) / 1.3) ** 2)
             + 55 * np.exp(-((hour - 18.5) / 1.6) ** 2)
             - 4 * np.exp(-((hour - 13.0) / 2.0) ** 2))
# ほしまち電力のスポット市場からの調達量(万kWh/30分): 深夜は少なく、朝と夕方に多い。
# 1日中同じ量を受け取る相対契約で深夜の需要の多くをまかなうため、スポット市場からは需要の山の分を買う
day_volume = (3.0
              + 5.0 * np.exp(-((hour - 9.0) / 1.8) ** 2)
              + 2.0 * np.exp(-((hour - 13.0) / 3.0) ** 2)
              + 12.0 * np.exp(-((hour - 18.5) / 2.0) ** 2))
pd.DataFrame({"slot": slot, "hour": hour, "price": np.round(day_price, 1),
              "volume": np.round(day_volume, 1)}).to_csv("u03_day.csv", index=False)
