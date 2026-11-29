"""単元1(電気の小売と卸電力市場の仕組み)の解説・演習に使う数値を計算して確かめる。"""
import pandas as pd

# 解説: ほしまち電力の平常の年の収支(販売 10億kWh、販売単価 24円、託送料金など 10円)
SALES = 10  # 億kWh
spot, bilateral, other = 0.6 * SALES, 0.3 * SALES, 0.1 * SALES
cost_normal = spot * 12 + bilateral * 14 + other * 13  # スポット 12円・相対 14円・その他 13円(億円)
print("平常 調達費", cost_normal, "億円 / 調達単価", round(cost_normal / SALES, 1), "円")
profit_normal = SALES * 24 - SALES * 10 - cost_normal
print("平常 利益", profit_normal, "億円 / 1kWhあたり", round(profit_normal / SALES, 1), "円 / 利益率",
      round(profit_normal / (SALES * 24) * 100, 1), "%")

# 解説: 高騰した年(スポットの調達単価 27円)
cost_spike = spot * 27 + bilateral * 14 + other * 13
profit_spike = SALES * 24 - SALES * 10 - cost_spike
print("高騰 調達費", cost_spike, "億円 / 調達単価", round(cost_spike / SALES, 1), "円 / 利益", profit_spike,
      "億円 / 1kWhあたり", round(profit_spike / SALES, 1), "円")

# 演習: 1kWh あたりの利益(販売 26.0、託送など 11.0、調達 13.5)
print("演習 利益", round(26.0 - 11.0 - 13.5, 2), "円 / 利益率", round((26.0 - 11.0 - 13.5) / 26.0 * 100, 1), "%")

# 解説: JEPX のスポット価格(年度の平均、2020年度冬の最高)
fy = pd.read_csv("jepx_fy.csv")
print(fy.to_string(index=False))
w = pd.read_csv("jepx_winter2020.csv")
print("1日平均の最高", w.loc[w["avg"].idxmax()].to_dict())
print("30分の最高", w.loc[w["max"].idxmax()].to_dict())
