"""単元4(打ち手を評価する)の図を作る。共通スタイル適用済みの前提(make-figures.mjs が適用する)。

- u04_longterm.png : 2035年度の長期見通し(九州)。対策ごとの効果と、FIP への移行と順番変更の影響
"""
import numpy as np

fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))

# 左: 対策ごとの効果(それぞれ単独で講じた場合の試算)
ax = axes[0]
labels = ["base case", "demand-side\n(storage)", "supply-side\n(thermal min.)", "grid\n(interconnector)"]
vals = [21, 16, 19, 20]
colors = [CATEGORY_COLORS[2], PRIMARY, PRIMARY, PRIMARY]
x = np.arange(len(vals))
ax.bar(x, vals, color=colors, width=0.6)
ax.axhline(21, color="#333333", linestyle="--", linewidth=1)
for xi, v in zip(x, vals):
    ax.text(xi, v + 0.5, f"{v}%", ha="center", fontsize=9)
ax.set_xticks(x)
ax.set_xticklabels(labels, fontsize=9)
ax.set_ylim(0, 26)
ax.set_ylabel("curtailment rate in FY2035 (%)")
ax.set_title("effect of each measure (each case alone)")

# 右: FIP への移行と順番変更(太陽光)
ax = axes[1]
labels = ["current rule\n(all solar)", "after rule change\nFIT", "after rule change\nFIP (with storage)"]
vals = [24, 31, 2]
colors = [CATEGORY_COLORS[2], ACCENT, PRIMARY]
x = np.arange(len(vals))
ax.bar(x, vals, color=colors, width=0.6)
for xi, v in zip(x, vals):
    ax.text(xi, v + 0.5, f"{v}%", ha="center", fontsize=9)
ax.set_xticks(x)
ax.set_xticklabels(labels, fontsize=9)
ax.set_ylim(0, 36)
ax.set_ylabel("solar curtailment rate in FY2035 (%)")
ax.set_title("FIP shift (25% of solar) and curtailment order")
fig.tight_layout()
fig.savefig("u04_longterm.png")
plt.close(fig)
