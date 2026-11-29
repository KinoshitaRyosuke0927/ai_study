"""単元3(仮説を立てて、データで確かめる)の解説・演習に使う数値を計算して確かめる。"""
import pandas as pd

m = pd.read_csv("u03_monthly.csv")
d = pd.read_csv("u03_day.csv")

# 解説: 高騰した年の、市場価格の単純平均と、ほしまち電力の調達単価(調達量で重み付けした平均)
simple = m["area_price"].mean()
vol = m["volume"].sum()
w_month = (m["volume"] * m["area_price"]).sum() / vol  # 月の調達量だけで重み付けした価格
unit = (m["volume"] * m["unit_price"]).sum() / vol
print("市場価格の単純平均", round(simple, 2), "/ 月の調達量で重み付け", round(w_month, 2), "/ 調達単価", round(unit, 2))
print("上乗せ: 月の違い", round(w_month - simple, 2), "/ 1日の中の時間帯", round(unit - w_month, 2), "/ 合計", round(unit - simple, 2))
print("1月 市場", m.loc[m.month == "Jan", "area_price"].item(), "調達単価", m.loc[m.month == "Jan", "unit_price"].item())

# 解説: 寒い1月の平日の、単純平均と重み付け平均
print("1日 単純平均", round(d["price"].mean(), 1), "/ 調達量で重み付け", round((d["price"] * d["volume"]).sum() / d["volume"].sum(), 1),
      "/ 最高", d["price"].max(), "/ 調達量の最小・最大", d["volume"].min(), d["volume"].max())
eve = d[(d.hour >= 17) & (d.hour < 21)]
print("17〜21時の調達量の割合", round(eve["volume"].sum() / d["volume"].sum() * 100, 1), "%")

# 解説: 平常の年(市場の単純平均 11.5円、調達単価 12.0円)から高騰した年への、スポット市場の調達費の増加の分解(調達量 6.0億kWh)
SPOT = 6.0
total = SPOT * (27.0 - 12.0)
level = SPOT * (22.0 - 11.5)
pattern = SPOT * ((27.0 - 22.0) - (12.0 - 11.5))
print("調達費の増加", total, "億円 = 市場価格の水準", level, "+ 買い方", pattern, "/ 買い方の割合", round(pattern / total * 100), "%")

# 演習: 4つの時間帯の価格と調達量から、単純平均と重み付け平均
p = [15, 20, 60, 25]
v = [10, 30, 40, 20]
print("演習 単純平均", sum(p) / 4, "/ 重み付け", sum(a * b for a, b in zip(p, v)) / sum(v))

# 演習: 買い方の要因(調達量 4億kWh、平常 10.0 / 10.5円、高騰 20.0 / 24.0円)
print("演習 増加", 4 * (24.0 - 10.5), "/ 水準", 4 * (20.0 - 10.0), "/ 買い方", 4 * ((24.0 - 20.0) - (10.5 - 10.0)))
