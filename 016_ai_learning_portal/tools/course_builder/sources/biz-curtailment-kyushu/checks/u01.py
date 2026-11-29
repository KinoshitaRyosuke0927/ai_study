"""単元1(九州エリアで何が起きてきたか)の解説・演習に使う数値を計算して確かめる。"""
import pandas as pd

annual = pd.read_csv("annual.csv")
cap = pd.read_csv("capacity.csv")
minday = pd.read_csv("minday_2026.csv").set_index("item")["value"]
daily = pd.read_csv("kyushu_daily.csv", parse_dates=["date"])

# 解説: 接続量の伸び(2012年度末 → 2025年度末)
c = cap.set_index("fiscal_year")["capacity"]
print("接続量 2012末", c[2012], "2018末", c[2018], "2025末", c[2025], "倍率", round(c[2025] / c[2012], 1))
print("至近の年あたりの増加", (c.diff()).loc[2021:2025].tolist())

# 解説: 年度別の制御率・制御量と、制御しなければ発電できた量(= 制御量 ÷ 制御率)
annual["potential"] = annual["curtail_kwh"] / (annual["curtail_rate"] / 100)
print(annual.round(1).to_string(index=False))

# 解説: 最初の出力制御の日
first = daily.iloc[0]
print("最初の日", first["date"].date(), "前日指示", first["prev_curtail_up"], "実績", first["actual_curtail"])
# 解説: 公表データで1日の制御量(実績)が最大の日
mx = daily.loc[daily["actual_curtail"].idxmax()]
print("最大の日", mx["date"].date(), mx["actual_curtail"])

# 解説の図: 年度 × 月の制御日数(実績 > 0 の日を数える。公表データからの集計)
done = daily[daily["actual_curtail"] > 0].copy()
done["month"] = done["date"].dt.month
tab = done.pivot_table(index="fy", columns="month", values="actual_curtail", aggfunc="count", fill_value=0)
tab = tab.reindex(columns=[4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3], fill_value=0)
print(tab.to_string())
print("年度計", tab.sum(axis=1).tolist())
# 季節別(春 3〜5月・夏 6〜9月・秋 10〜11月・冬 12〜2月)
season = {"spring": [3, 4, 5], "summer": [6, 7, 8, 9], "autumn": [10, 11], "winter": [12, 1, 2]}
for name, ms in season.items():
    print(name, tab[ms].sum(axis=1).to_dict())
# 3月の変化
print("3月", tab[3].to_dict())

# 解説: 2026年5月4日12時の需給
gen = minday[["nuclear_hydro_geo", "thermal", "biomass", "solar", "wind", "other"]].sum()
absorb = minday[["pumping", "battery", "interconnector", "curtailment"]].sum()
demand = gen + absorb
print("発電計", gen, "吸収計", absorb, "需要", demand)
vre = minday["solar"] + minday["wind"]
print("需要に占める変動再エネの割合", round(vre / demand * 100, 1), "%")
# 演習: 太陽光・風力の発電可能量のうち、制御した割合
print("演習 制御した割合", round(-minday["curtailment"] / vre * 100, 1), "%")
print("揚水と域外送電で吸収した量", -(minday["pumping"] + minday["interconnector"]))
