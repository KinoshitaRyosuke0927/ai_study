"""単元1(出力制御の仕組み)の解説・演習に使う数値を計算して確かめる。"""
import pandas as pd

day = pd.read_csv("u01_day.csv")

# 解説: 12時の需給表(最小需要の断面)
noon = day[day["hour"] == 12].iloc[0]
supply = noon["fixed"] + noon["thermal"] + noon["biomass"] + noon["wind"] + noon["solar_potential"]
print("12時 供給計", supply, "需要", noon["demand"], "余剰", supply - noon["demand"])
print("12時 揚水", noon["pump"], "蓄電池", noon["battery"], "域外送電", noon["export"], "出力制御", noon["curtail"])
print("12時 需要に占める変動再エネの割合", round((noon["solar_potential"] + noon["wind"]) / noon["demand"] * 100, 1), "%")

# 解説: この日に出力制御をした時間帯と、1日の制御量
cur = day[day["curtail"] > 0]
print("制御した時間帯", cur["hour"].tolist(), "時間ごとの制御量", cur["curtail"].tolist())
print("1日の制御量(万kWh)", cur["curtail"].sum())
print("1日の太陽光・風力の発電可能量(万kWh)", day["solar_potential"].sum() + day["wind"].sum())
day_rate = cur["curtail"].sum() / (day["solar_potential"].sum() + day["wind"].sum()) * 100
print("この日の出力制御率", round(day_rate, 1), "%")

# 解説: 前年度の出力制御率(制御量 9.0億kWh、制御後の発電量 141億kWh)
print("前年度の制御率", round(9.0 / (9.0 + 141) * 100, 1), "%")

# 演習: ある月の出力制御率(制御量 2.4億kWh、制御後の発電量 12.6億kWh)
print("演習 制御率", round(2.4 / (2.4 + 12.6) * 100, 1), "%")
# よくある誤り: 発電量だけで割る
print("誤り(発電量で割る)", round(2.4 / 12.6 * 100, 1), "%")
