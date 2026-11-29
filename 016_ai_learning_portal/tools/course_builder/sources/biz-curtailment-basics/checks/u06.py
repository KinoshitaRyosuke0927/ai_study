"""単元6(提案をまとめる)の解説・演習に使う数値を計算して確かめる(単元4の見積もりの値を使う)。"""

POTENTIAL = 150  # 前年度の太陽光・風力の発電可能量(億kWh)
CURTAIL = 9.0  # 前年度の出力制御量(億kWh)

# 短期の3施策(単元4): 見込み効果(億kWh)と年あたり費用(億円)
short = {"D オンライン化": (0.400, 0.8), "B 火力の最低出力の引き下げ": (1.728, 10), "E 昼の料金メニュー": (0.324, 3)}
effect = sum(e for e, _ in short.values())
cost = sum(c for _, c in short.values())
print("短期3施策 効果の単純合計(億kWh)", round(effect, 3), "年あたり費用(億円)", cost)
print("価値(10円/kWh)", round(effect * 10, 1), "億円/年")
after = CURTAIL - effect
print("実施後の制御量(上限の見込み)", round(after, 3), "制御率", round(after / POTENTIAL * 100, 2), "%")
print("使えた再エネの増加(億kWh)", round(effect, 2))

# 天候の影響: 過去5年度の制御率の幅(単元3)
rates = [3.6, 2.9, 7.9, 4.5, 6.0]
print("過去5年度の制御率の幅", min(rates), "〜", max(rates))

# 演習: 天候をそろえた比較(快晴の日1日あたりの制御量)
# 前年度: 快晴の日 30日で制御量 6.0億kWh、今年度: 快晴の日 20日で制御量 4.6億kWh
print("前年度 快晴1日あたり", 6.0 / 30, "今年度 快晴1日あたり", 4.6 / 20)
