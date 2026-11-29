"""単元1(出力制御の仕組み)の図を作る。共通スタイル適用済みの前提(make-figures.mjs が適用する)。

- u01_day_balance.png : 最小需要日(5月の連休・晴れ)の時間帯別の需給と、出力制御が必要になる時間帯
"""
import numpy as np
import pandas as pd

day = pd.read_csv("u01_day.csv")
h = day["hour"].to_numpy()

# 発電の積み上げ(下から: 長期固定電源 → 火力 → バイオマス・風力 → 太陽光の発電可能量)
fixed = day["fixed"].to_numpy()
thermal = day["thermal"].to_numpy()
other = (day["biomass"] + day["wind"]).to_numpy()
solar = day["solar_potential"].to_numpy()
layers = [
    ("nuclear / hydro / geothermal", fixed, CATEGORY_COLORS[3]),
    ("thermal", thermal, CATEGORY_COLORS[2]),
    ("biomass / wind", other, CATEGORY_COLORS[1]),
    ("solar (potential)", solar, "#e3b448"),
]
# 吸収できる量: 需要 + 揚水のくみ上げ + 蓄電池の充電 + 域外送電
absorb = (day["demand"] + day["pump"] + day["battery"] + day["export"]).to_numpy()
total = fixed + thermal + other + solar

fig, ax = plt.subplots(figsize=(10, 4.8))
bottom = np.zeros(len(h))
for label, values, color in layers:
    ax.fill_between(h, bottom, bottom + values, step=None, color=color, label=label, linewidth=0)
    bottom = bottom + values
# 吸収しきれない部分 = 再エネの出力制御
ax.fill_between(h, absorb, total, where=total > absorb, interpolate=True, facecolor="none",
                edgecolor=ACCENT, hatch="///", linewidth=0, label="curtailed")
ax.plot(h, day["demand"], color="#333333", linestyle="--", linewidth=2, label="demand")
ax.plot(h, absorb, color=ACCENT, linewidth=2, label="demand + pumping + battery + export")
ax.set_xlim(0, 23)
ax.set_xticks(range(0, 24, 2))
ax.set_xlabel("hour")
ax.set_ylabel("power (10,000 kW)")
ax.set_ylim(0, 1500)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), fontsize=9, ncol=4, frameon=False)
fig.tight_layout()
fig.savefig("u01_day_balance.png")
plt.close(fig)
