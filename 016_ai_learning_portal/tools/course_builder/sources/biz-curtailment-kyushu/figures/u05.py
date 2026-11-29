"""単元5(前日の指示と当日の実績を比べる)の図を作る。共通スタイル適用済みの前提(make-figures.mjs が適用する)。

- u05_scatter.png : 2025年度の前日指示の上限と当日の実績(取りやめた日を含む)
- u05_offline.png : 年度ごとの、前日に確定させたオフラインの量と、それが当日の実績を上回った日数
"""
import numpy as np
import pandas as pd

d = pd.read_csv("kyushu_daily.csv", parse_dates=["date"])

# ---------- 2025年度の前日指示の上限と実績 ----------
x = d[d["fy"] == 2025]
done = x[x["actual_curtail"] > 0]
cancel = x[x["actual_curtail"] == 0]
fig, ax = plt.subplots(figsize=(10, 4.4))
ax.scatter(cancel["prev_curtail_up"], cancel["actual_curtail"], s=18, color="#9a9a9a", alpha=0.7,
           label=f"cancelled ({len(cancel)} days)")
ax.scatter(done["prev_curtail_up"], done["actual_curtail"], s=18, color=PRIMARY, alpha=0.8,
           label=f"curtailed ({len(done)} days)")
lim = 650
ax.plot([0, lim], [0, lim], color=ACCENT, linestyle="--", linewidth=1.5, label="actual = day-ahead upper")
ax.set_xlim(0, lim)
ax.set_ylim(-20, lim)
ax.set_xlabel("day-ahead instruction: upper amount (10,000 kW)")
ax.set_ylabel("actual curtailment (10,000 kW)")
ax.legend(loc="upper left", fontsize=9, frameon=False)
ax.set_title("FY2025: day-ahead instruction vs actual curtailment (at the peak time)")
fig.tight_layout()
fig.savefig("u05_scatter.png")
plt.close(fig)

# ---------- 前日に確定させたオフラインの量と、それが実績を上回った日数 ----------
years = list(range(2019, 2026))
low_mean, over_days = [], []
for fy in years:
    y = d[(d["fy"] == fy) & (d["prev_curtail_low"] > 0)]
    low_mean.append(y["prev_curtail_low"].mean())
    over_days.append(int((y["prev_curtail_low"] > y["actual_curtail"]).sum()))
fig, axes = plt.subplots(1, 2, figsize=(12, 3.6))
xs = np.arange(len(years))
axes[0].bar(xs, low_mean, color=PRIMARY, width=0.6)
for xi, v in zip(xs, low_mean):
    axes[0].text(xi, v + 2, f"{v:.0f}", ha="center", fontsize=9)
axes[0].set_ylabel("10,000 kW")
axes[0].set_ylim(0, 130)
axes[0].set_title("offline amount fixed on the day before (average)")
axes[1].bar(xs, over_days, color=ACCENT, width=0.6)
for xi, v in zip(xs, over_days):
    axes[1].text(xi, v + 0.5, f"{v}", ha="center", fontsize=9)
axes[1].set_ylabel("days")
axes[1].set_ylim(0, 34)
axes[1].set_title("days when the fixed amount exceeded the actual")
for ax in axes:
    ax.set_xticks(xs)
    ax.set_xticklabels([str(y) for y in years])
    ax.set_xlabel("fiscal year")
fig.tight_layout()
fig.savefig("u05_offline.png")
plt.close(fig)
