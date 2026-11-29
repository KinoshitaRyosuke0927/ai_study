"""単元5(前日の指示と当日の実績を比べる)の解説・演習に使う数値を計算して確かめる。"""
import pandas as pd

d = pd.read_csv("kyushu_daily.csv", parse_dates=["date"])
da = pd.read_csv("kyushu_dayahead.csv", parse_dates=["date"])

# 解説・演習: 年度ごとの、前日に指示した日・制御した日・取りやめた日
for fy in range(2019, 2026):
    x = d[d["fy"] == fy]
    done = x[x["actual_curtail"] > 0]
    print(fy, "指示", len(x), "制御", len(done), "取りやめ", len(x) - len(done),
          "取りやめの割合", round((len(x) - len(done)) / len(x) * 100, 1), "%")

# 解説: 2025年度の制御日の、前日指示の上限と実績
x = d[(d["fy"] == 2025) & (d["actual_curtail"] > 0)]
print("2025 制御日", len(x), "上限の平均", round(x["prev_curtail_up"].mean()), "実績の平均", round(x["actual_curtail"].mean()),
      "実績÷上限の平均", round((x["actual_curtail"] / x["prev_curtail_up"]).mean(), 2),
      "差の中央値", (x["prev_curtail_up"] - x["actual_curtail"]).median(),
      "実績が上限を超えた日", int((x["actual_curtail"] > x["prev_curtail_up"]).sum()))
c = d[(d["fy"] == 2025) & (d["actual_curtail"] == 0)]
print("2025 取りやめた日の上限の平均", round(c["prev_curtail_up"].mean()))

# 解説: 前日計画で見込む想定誤差量(制御日の平均)
da["fy"] = da["date"].dt.year.where(da["date"].dt.month >= 4, da["date"].dt.year - 1)
print(da.groupby("fy")["forecast_error"].agg(["size", "mean", "median"]).round(0))

# 解説・演習: 前日に確定させたオフラインの量(指示の下限)と、それが当日の実績を上回った日
rows = []
for fy in range(2019, 2026):
    x = d[d["fy"] == fy]
    pos = x[x["prev_curtail_low"] > 0]
    over = pos[pos["prev_curtail_low"] > pos["actual_curtail"]]
    rows.append({"fy": fy, "low_days": len(pos), "low_mean": round(pos["prev_curtail_low"].mean()),
                 "over_days": len(over)})
print(pd.DataFrame(rows).to_string(index=False))

# 解説: 東京エリアの 2026年3月1日(東京電力パワーグリッドの資料、万kW)
print("需要 前日 2,755 → 実績 2,543:", 2543 - 2755, " 太陽光・風力 前日 1,421 → 実績 1,573:", 1573 - 1421)
print("前日の余力 60.8 → 当日朝の必要量 115.2 → 実績 180.7")
