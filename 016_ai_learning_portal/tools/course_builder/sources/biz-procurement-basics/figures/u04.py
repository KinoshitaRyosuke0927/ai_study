"""単元4(打ち手を評価する)の図を作る。共通スタイル適用済みの前提(make-figures.mjs が適用する)。

- u04_hedge.png : ヘッジ比率ごとの、平常の年の利益と高騰した年の利益(ヘッジだけの場合と、ほかの打ち手と組み合わせた場合)
数値のモデルは checks/u04.py と同じ。
"""
import numpy as np

SPOT, NORMAL, SPIKE, FIXED = 6.0, 12.0, 27.0, 15.0
BASE_N, BASE_S, LIMIT = 13.0, -77.0, -15.0
# 市場連動プラン(2億kWh)と DR を組み合わせた場合の、ヘッジ前の利益と、残りのスポット市場の調達量
COMBO_N, COMBO_S, REST = BASE_N - 2.0 - 0.5, BASE_S + 28.0 + 7.5, SPOT - 2.0

h = np.linspace(0, 1, 101)
fig, axes = plt.subplots(1, 2, figsize=(12, 4.4), sharey=True)
cases = [
    ("hedge only", BASE_N, BASE_S, SPOT),
    ("hedge + market-linked plan + DR", COMBO_N, COMBO_S, REST),
]
for ax, (title, n0, s0, vol) in zip(axes, cases):
    normal = n0 - vol * h * (FIXED - NORMAL)
    spike = s0 + vol * h * (SPIKE - FIXED)
    ax.plot(h * 100, normal, color=PRIMARY, linewidth=2.2, label="normal year")
    ax.plot(h * 100, spike, color=ACCENT, linewidth=2.2, label="high-price year")
    ax.axhline(LIMIT, color="#333333", linestyle="--", linewidth=1.2, label="limit: half of equity (-15)")
    ax.axhline(0, color="#999999", linewidth=0.8)
    # 守る線を満たす最小のヘッジ比率
    need = (LIMIT - s0) / (vol * (SPIKE - FIXED))
    n_at = n0 - vol * need * (FIXED - NORMAL)
    ax.axvline(need * 100, color="#999999", linestyle=":", linewidth=1.2)
    ax.annotate(f"hedge {need:.0%}\nnormal year {n_at:+.1f}", (need * 100, n_at),
                xytext=(need * 100 - 45, n_at + 18), fontsize=9,
                arrowprops=dict(arrowstyle="->", color="#333333"))
    ax.set_xlim(0, 100)
    ax.set_ylim(-80, 40)
    ax.set_xlabel("hedge ratio of spot purchase (%)")
    ax.set_title(title)
axes[0].set_ylabel("annual profit (100 million yen)")
axes[0].legend(loc="lower right", fontsize=9, frameon=False)
fig.tight_layout()
fig.savefig("u04_hedge.png")
plt.close(fig)
