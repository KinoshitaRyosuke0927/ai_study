"""単元4(施策の効果を見積もる)の解説・演習に使う数値を計算して確かめる。

施策の規模・費用・割引率は、講座用の仮定の値(本文に「仮定」と明記する)。
"""
import pandas as pd

DAYS = 120  # 前年度の制御日数
HOURS = 6  # 制御日の平均的な制御時間(単元1の例の日は 10〜15時の6時間)
VALUE = 10  # 出力制御を1kWh減らしたときの価値(火力の燃料費の節約、円/kWh。仮定)

rows = []


def add(name, upper_10k_kwh, factor, annual_cost_oku, lead):
    """施策を1つ追加する。

    Args:
        name: 施策名
        upper_10k_kwh: 年間効果の上限(万kWh)
        factor: 実際に効果が出る割合(上限からの割引)
        annual_cost_oku: 年あたりの費用(億円)
        lead: 実現までの期間
    """
    upper = upper_10k_kwh / 10000  # 億kWh
    expected = upper * factor
    rows.append(
        {
            "施策": name,
            "上限(億kWh)": round(upper, 3),
            "割引": factor,
            "見込み効果(億kWh)": round(expected, 3),
            "年あたり費用(億円)": annual_cost_oku,
            "円/kWh": round(annual_cost_oku / expected, 1),
            "期間": lead,
        }
    )


# A 系統用蓄電池 20万kW・6時間(120万kWh): 1日1回の充電が上限。制御量が少ない日もあるため9割
# 初期費用 5万円/kWh × 120万kWh = 600億円、耐用15年 → 40億円/年、運用費 2億円/年
battery_kwh = 20 * 6  # 万kWh/日
add("A 系統用蓄電池", battery_kwh * DAYS, 0.9, 600 / 15 + 2, "2〜3年")
print("蓄電池 初期費用(億円)", 5 * battery_kwh / 1, "※ 5万円/kWh × 120万kWh = 600億円")

# B 火力の最低出力の引き下げ(既設の協力で 110万kW → 80万kW、30万kW 減): 制御時間帯にずっと効く。運用の制約で8割
# 費用: 効率の低下による燃料費の増加・設備の改修 10億円/年
add("B 火力の最低出力の引き下げ", 30 * HOURS * DAYS, 0.8, 10, "1〜2年")

# C 連系線の増強(+100万kW): 隣のエリアも同時に出力制御していると送れないため4割
# 費用: 建設費 3,000億円、耐用40年 → 75億円/年
add("C 連系線の増強", 100 * HOURS * DAYS, 0.4, 3000 / 40, "10年程度")

# D オフラインの発電所のオンライン化(残るオフライン 80万kW): 前日の指示で多めに止めていた分が減る。年 0.4億kWh(仮定)
# 費用: 事業者側の機器の改修 計8億円、耐用10年 → 0.8億円/年
add("D オンライン化", 4000, 1.0, 8 / 10, "1〜2年")

# E 昼に需要を増やす料金メニュー(ヒートポンプ給湯機など 15万kW × 3時間): 参加率・天気予報の外れで6割
# 費用: 割引の原資 3億円/年
add("E 昼の料金メニュー(上げDR)", 15 * 3 * DAYS, 0.6, 3, "1年")

df = pd.DataFrame(rows)
print(df.to_string(index=False))
print("見込み効果の単純合計(億kWh)", round(df["見込み効果(億kWh)"].sum(), 2), "前年度の制御量 9.0")
print("価値 10円/kWh を下回る施策", df[df["円/kWh"] < VALUE]["施策"].tolist())
df.to_csv("u04_measures.csv", index=False)

# 解説: 施策の効果は足し算にならない例(ある日の余剰 100万kWh に対し、蓄電池 120万kWh と料金メニュー 45万kWh)
surplus = 100
print("ある日: 余剰", surplus, "蓄電池だけで吸収", min(surplus, 120), "料金メニューの追加効果", max(0, min(45, surplus - 120)))

# 演習1: 蓄電池 10万kW・4時間 の年間効果の上限
print("演習1 上限(億kWh)", 10 * 4 * DAYS / 10000)
# 演習2: 初期費用 150億円・耐用15年・見込み効果 0.4億kWh の円/kWh
print("演習2 円/kWh", 150 / 15 / 0.4)
