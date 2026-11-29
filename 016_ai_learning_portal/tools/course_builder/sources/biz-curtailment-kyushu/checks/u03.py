"""単元3(年度による上下を説明する)の解説・演習に使う数値を計算して確かめる。"""
import pandas as pd

annual = pd.read_csv("annual.csv").set_index("fiscal_year")
cap = pd.read_csv("capacity.csv").set_index("fiscal_year")["capacity"]
daily = pd.read_csv("kyushu_daily.csv", parse_dates=["date"])

# 解説: 年度の表(2023〜2025年度)。接続量は年度の初め(前年度末)の値
for fy in [2023, 2024, 2025]:
    a = annual.loc[fy]
    potential = a["curtail_kwh"] / (a["curtail_rate"] / 100)  # 止めなければ発電できた量(億kWh)
    start_cap = cap[fy - 1]
    # 接続量 1kW あたりの発電可能量(時間)= 億kWh ÷ 万kW × 10,000
    hours = potential / start_cap * 10000
    print(fy, "制御率", a["curtail_rate"], "制御量", a["curtail_kwh"], "総需要", a["demand_kwh"],
          "年度初めの接続量", start_cap, "発電可能量", round(potential, 1), "1kWあたり", round(hours), "時間")
print("総需要の変化 2023→2024", annual.loc[2024, "demand_kwh"] - annual.loc[2023, "demand_kwh"],
      "2024→2025", annual.loc[2025, "demand_kwh"] - annual.loc[2024, "demand_kwh"])
print("接続量の増加 2023→2024", cap[2023] - cap[2022], "2024→2025", cap[2024] - cap[2023])

# 解説・演習: 4〜5月の制御日の、最大余剰の時刻の需給(当日の実績・速報)の平均
d = daily[(daily["actual_curtail"] > 0) & (daily["date"].dt.month.isin([4, 5]))]
g = d.groupby("fy").agg(
    days=("actual_curtail", "size"),
    curtail=("actual_curtail", "mean"),
    supply=("actual_supply", "mean"),
    re=("actual_re", "mean"),
    demand=("actual_demand", "mean"),
    pump=("actual_pump", "mean"),
    export=("actual_export", "mean"),
).loc[[2023, 2024, 2025]]
g["other"] = g["supply"] - g["re"]  # 再エネ以外の供給(原子力・火力・水力など)
r = g.round(0).astype(int)
r["other"] = r["supply"] - r["re"]  # 表は丸めた値で整合させる
r["absorb"] = r["demand"] + r["pump"] + r["export"]
r["calc_curtail"] = r["supply"] - r["absorb"]  # 供給 −(需要 + 揚水 + 域外送電)
print(r.to_string())

# 解説の例: 2023 → 2024 の変化
for a, b in [(2023, 2024), (2024, 2025)]:
    diff = r.loc[b] - r.loc[a]
    print(f"{a}→{b}", diff[["curtail", "calc_curtail", "supply", "re", "other", "demand", "pump", "export", "absorb"]].to_dict())

# 解説: 前日計画の電源別の内訳(4〜5月の制御日の平均)。再エネ以外の供給がどこで減ったか
da = pd.read_csv("kyushu_dayahead.csv", parse_dates=["date"])
da = da[da["date"].dt.month.isin([4, 5])].copy()
da["fy"] = da["date"].dt.year
da["biomass"] = da["biomass_dedicated"] + da["biomass_local"]
cols = ["nuclear", "thermal_adjustable", "thermal_other", "hydro", "geothermal", "biomass"]
t = da.groupby("fy").agg(days=("nuclear", "size"), **{c: (c, "mean") for c in cols}).round(0).astype(int)
t["total"] = t[cols].sum(axis=1)
print(t.to_string())
print("2023→2024", (t.loc[2024] - t.loc[2023]).to_dict())
print("2024→2025", (t.loc[2025] - t.loc[2024]).to_dict())
