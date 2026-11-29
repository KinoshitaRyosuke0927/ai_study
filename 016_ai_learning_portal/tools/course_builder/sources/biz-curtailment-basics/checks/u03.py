"""単元3(仮説を立てて、データで確かめる)の解説・演習に使う数値を計算して確かめる。"""
import pandas as pd

# 解説: 前年度の月別の出力制御量
m = pd.read_csv("u03_monthly.csv")
print("年間の制御量", round(m["curtail"].sum(), 2), "億kWh 制御日数", m["days"].sum())
spring = m[m["month"].isin([3, 4, 5])]
print("春(3〜5月)の制御量", round(spring["curtail"].sum(), 2), "割合", round(spring["curtail"].sum() / m["curtail"].sum() * 100, 1), "%")
summer = m[m["month"].isin([7, 8, 9])]
print("夏(7〜9月)の制御量", round(summer["curtail"].sum(), 2))

# 解説: 年度別の制御率と要因の候補の関係(相関係数)
y = pd.read_csv("u03_yearly.csv")
print(y.to_string(index=False))
for col in ["capacity", "clear_days", "holiday_demand", "tie_line_use"]:
    print(f"制御率と {col} の相関係数", round(y["curtail_rate"].corr(y[col]), 2))
print("前年比の増減", y["curtail_rate"].diff().tolist())

# 演習: 4月の晴れた日曜日13時の需給(万kW)
supply = 300 + 110 + 40 + 880 + 20
absorb = 700 + 170 + 10 + 100
print("演習 発電", supply, "吸収", absorb, "出力制御", supply - absorb)
