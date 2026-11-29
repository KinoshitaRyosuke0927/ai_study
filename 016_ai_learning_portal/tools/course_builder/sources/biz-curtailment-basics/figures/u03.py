"""単元3(仮説を立てて、データで確かめる)の図を作る。共通スタイル適用済みの前提(make-figures.mjs が適用する)。

- u03_monthly.png : 前年度の月別の出力制御量と制御日数
- u03_yearly.png  : 過去5年度の出力制御率を、接続量・春の快晴日数と並べた図
"""
import numpy as np
import pandas as pd

# ---------- 月別の出力制御量と制御日数 ----------
m = pd.read_csv("u03_monthly.csv")
labels = [f"{mo}" for mo in m["month"]]
x = np.arange(len(m))
fig, ax = plt.subplots(figsize=(10, 3.8))
bars = ax.bar(x, m["curtail"], color=PRIMARY, label="curtailed energy")
ax.set_xticks(x)
ax.set_xticklabels(labels)
ax.set_xlabel("month (fiscal year starts in April)")
ax.set_ylabel("curtailed (100 million kWh)")
ax.set_ylim(0, 2.8)
for xi, d in zip(x, m["days"]):
    ax.text(xi, m["curtail"].iloc[xi] + 0.06, f"{d} d", ha="center", fontsize=9, color="#333333")
ax.set_title("curtailed energy by month (labels: days with curtailment)")
fig.tight_layout()
fig.savefig("u03_monthly.png")
plt.close(fig)

# ---------- 年度別の制御率と、接続量・快晴日数 ----------
y = pd.read_csv("u03_yearly.csv")
years = y["fiscal_year"].astype(str)
xs = np.arange(len(y))
fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
panels = [
    (axes[0], "capacity", "solar + wind capacity (10,000 kW)", (0, 1400), "capacity vs curtailment rate"),
    (axes[1], "clear_days", "clear days in spring (Mar-May)", (0, 40), "clear days vs curtailment rate"),
]
for ax, col, ylabel, ylim, title in panels:
    ax.bar(xs, y[col], color=CATEGORY_COLORS[2], label=ylabel)
    ax.set_ylim(*ylim)
    ax.set_ylabel(ylabel)
    ax.set_xticks(xs)
    ax.set_xticklabels(years)
    ax.set_xlabel("fiscal year")
    ax2 = ax.twinx()
    ax2.plot(xs, y["curtail_rate"], color=ACCENT, marker="o", linewidth=2, label="curtailment rate")
    for xi, r in zip(xs, y["curtail_rate"]):
        ax2.text(xi, r + 0.35, f"{r:.1f}%", ha="center", fontsize=9, color=ACCENT)
    ax2.set_ylim(0, 10)
    ax2.set_ylabel("curtailment rate (%)")
    ax2.grid(False)
    ax.set_title(title)
fig.tight_layout()
fig.savefig("u03_yearly.png")
plt.close(fig)
