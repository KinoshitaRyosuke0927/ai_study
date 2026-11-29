"""単元5(AIとデータ活用の価値を判断する)の解説・演習に使う数値を計算して確かめる。

前日の予測の誤差による「多めの制御」の量、AI の改善率・費用は講座用の仮定の値。
"""

VALUE = 10  # 出力制御を1kWh減らす価値(円/kWh、単元4と同じ仮定)

# 解説: 図の例の日(前日の予測 + 備え)と、実際に必要だった制御量(万kW)
hours = list(range(9, 17))
actual = [0, 150, 300, 380, 340, 220, 60, 0]
forecast = [0, 180, 330, 400, 370, 260, 90, 0]
MARGIN = 40
instructed = [f + MARGIN if f > 0 else 0 for f in forecast]
excess = [i - a for i, a in zip(instructed, actual)]
print("指示", instructed)
print("余分", excess, "1日の余分な制御(万kWh)", sum(excess), "必要だった制御", sum(actual))

# 解説: さくらエリアの前年度、前日の指示で多めに止めた分(単元4の オンライン化 の効果と同じ 0.4億kWh)
EXCESS_YEAR = 0.4  # 億kWh
# AI で前日の予測の誤差を 30% 減らすと、多めに止める分も 30% 減ると仮定
ai_effect = EXCESS_YEAR * 0.3
print("AI の効果(億kWh)", ai_effect, "価値(億円/年)", ai_effect * VALUE)
# AI の費用: 開発 2億円(5年で償却)+ 運用 0.5億円/年
ai_cost = 2 / 5 + 0.5
print("AI の年あたり費用(億円)", ai_cost, "1kWhあたり", round(ai_cost / ai_effect, 1))
# オンライン化(単元4): 0.4億kWh を 0.8億円/年 で減らす
print("オンライン化 1kWhあたり", 0.8 / 0.4)
# オンライン化した後の AI の価値: 前日に指示するオフラインの発電所がなくなれば、この用途での効果は 0
print("オンライン化の後に残る余分な制御", 0)

# 演習: 多めの制御 0.5億kWh、AI で 20% 減らす → 価値
print("演習1 価値(億円/年)", 0.5 * 0.2 * VALUE)
# 演習2: 開発 3億円・運用 0.4億円/年、価値 1億円/年 → 何年で開発費を回収できるか
print("演習2 回収年数", 3 / (1 - 0.4))
