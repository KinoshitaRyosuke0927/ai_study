"""単元4(打ち手を評価する)の解説・演習に使う数値を計算して確かめる。

モデル(ほしまち電力、億円・億kWh・円/kWh):
- 平常の年の利益 13、高騰した年の利益 −77(単元1)
- スポット市場からの調達 6億kWh。調達単価は平常の年 12.0、高騰した年 27.0(単元3)
- 新たに価格を固定する分は、需要の形に合わせた固定価格の商品で 15.0円(1日中同じ量の商品 14円より高い)
"""
SPOT, NORMAL, SPIKE, FIXED = 6.0, 12.0, 27.0, 15.0
BASE_N, BASE_S = 13.0, -77.0
LIMIT = -15.0  # 守る線: 高騰した年の損失を自己資本(30億円)の半分以内


def hedge_only(h: float) -> tuple[float, float]:
    """スポット市場の分のうち割合 h の価格を固定したときの、平常の年と高騰した年の利益。"""
    return BASE_N - SPOT * h * (FIXED - NORMAL), BASE_S + SPOT * h * (SPIKE - FIXED)


# 解説: ヘッジ比率ごとの利益
for h in [0, 0.25, 0.5, 0.75, 1.0]:
    n, s = hedge_only(h)
    print(f"ヘッジ比率 {h:.0%}: 平常 {n:.1f} / 高騰 {s:.1f}")
h_need = (LIMIT - BASE_S) / (SPOT * (SPIKE - FIXED))
print("守る線に必要なヘッジ比率", round(h_need, 3), "平常の利益", round(hedge_only(h_need)[0], 1))
print("1円の固定で守れる高騰の損失 / 平常の費用:", SPIKE - FIXED, "/", FIXED - NORMAL)

# 解説: ほかの打ち手(単独の効果)
# 市場連動プラン: 法人の 2億kWh を、調達単価 + 託送料金など + 1.0円 の料金に切り替える
LINK = 2.0
link_n = LINK * (1.0 - (24 - 10 - NORMAL))  # 平常: 1kWhあたり 2.0円 → 1.0円
link_s = LINK * (1.0 - (24 - 10 - SPIKE))  # 高騰: −13.0円 → +1.0円
print("市場連動 平常", link_n, "高騰", link_s)
# DR: 高騰した年に、価格の高い時間帯の調達を 0.2億kWh 減らす(その時間帯の価格 60円、協力への報酬 20円)。仕組みの費用 年0.5億円
dr_n, dr_s = -0.5, 0.2 * (60 - 20) - 0.5
print("DR 平常", dr_n, "高騰", dr_s)

# 解説: 組み合わせ(市場連動 + DR + 残りのスポット 4億kWh にヘッジ)
rest = SPOT - LINK


def combo(h: float) -> tuple[float, float]:
    return (BASE_N + link_n + dr_n - rest * h * (FIXED - NORMAL),
            BASE_S + link_s + dr_s + rest * h * (SPIKE - FIXED))


for h in [0, 0.5, 0.6]:
    n, s = combo(h)
    print(f"組み合わせ ヘッジ {h:.0%}: 平常 {n:.1f} / 高騰 {s:.1f}")
hc = (LIMIT - (BASE_S + link_s + dr_s)) / (rest * (SPIKE - FIXED))
print("組み合わせで守る線に必要なヘッジ比率", round(hc, 3), "平常の利益", round(combo(hc)[0], 1))

# 演習: ヘッジ比率 60% の高騰した年の損失と、平常の年の利益の減少
n, s = hedge_only(0.6)
print("演習 60%: 高騰", round(s, 1), "/ 平常の利益の減少", round(BASE_N - n, 1))
