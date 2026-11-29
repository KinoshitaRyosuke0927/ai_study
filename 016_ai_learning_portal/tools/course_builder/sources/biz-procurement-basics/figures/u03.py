"""単元3(仮説を立てて、データで確かめる)の図を作る。共通スタイル適用済みの前提(make-figures.mjs が適用する)。

- u03_monthly.png : 高騰した年の、月ごとのスポット市場からの調達量と、エリアの市場価格・ほしまち電力の調達単価
- u03_day.png     : 高騰した年の寒い1月の平日の、30分ごとの市場価格と調達量
"""
import numpy as np
import pandas as pd

# ---------- 月ごとの調達量と価格 ----------
m = pd.read_csv("u03_monthly.csv")
x = np.arange(len(m))
fig, ax1 = plt.subplots(figsize=(10, 4.4))
ax1.bar(x, m["volume"], color=CATEGORY_COLORS[3], width=0.6, label="spot purchase (left)")
ax1.set_ylabel("spot purchase (100 million kWh)")
ax1.set_ylim(0, 1.0)
ax2 = ax1.twinx()
ax2.plot(x, m["area_price"], color=PRIMARY, marker="o", linewidth=2, label="area price: simple average (right)")
ax2.plot(x, m["unit_price"], color=ACCENT, marker="s", linewidth=2, label="Hoshimachi's purchase price (right)")
ax2.set_ylabel("yen/kWh")
ax2.set_ylim(0, 50)
ax2.grid(False)
ax1.set_xticks(x)
ax1.set_xticklabels(m["month"])
h1, l1 = ax1.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax1.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=9, frameon=False)
ax1.set_title("high-price year: monthly spot purchase and prices")
fig.tight_layout()
fig.savefig("u03_monthly.png")
plt.close(fig)

# ---------- 寒い日の30分ごとの価格と調達量 ----------
d = pd.read_csv("u03_day.csv")
fig, ax1 = plt.subplots(figsize=(10, 4.2))
ax1.bar(d["hour"], d["volume"], width=0.45, align="edge", color=CATEGORY_COLORS[3], label="spot purchase (left)")
ax1.set_ylabel("spot purchase (10,000 kWh / 30 min)")
ax1.set_ylim(0, 25)
ax2 = ax1.twinx()
ax2.plot(d["hour"] + 0.25, d["price"], color=ACCENT, linewidth=2.2, label="market price (right)")
ax2.set_ylabel("yen/kWh")
ax2.set_ylim(0, 100)
ax2.grid(False)
ax1.set_xlim(0, 24)
ax1.set_xticks(range(0, 25, 3))
ax1.set_xlabel("hour")
h1, l1 = ax1.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax1.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=9, frameon=False)
ax1.set_title("a cold weekday in January (high-price year)")
fig.tight_layout()
fig.savefig("u03_day.png")
plt.close(fig)
