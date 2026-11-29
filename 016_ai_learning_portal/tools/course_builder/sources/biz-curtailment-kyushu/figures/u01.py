"""単元1(九州エリアで何が起きてきたか)の図を作る。共通スタイル適用済みの前提(make-figures.mjs が適用する)。

- u01_trend.png  : 太陽光・風力の接続量(棒)と出力制御率(折れ線)の推移
- u01_season.png : 年度 × 月の出力制御の日数(公表データからの集計)
- u01_minday.png : 2026年5月4日12時の需給(発電と、その行き先)
"""
import numpy as np
import pandas as pd

# ---------- 接続量と出力制御率の推移 ----------
cap = pd.read_csv("capacity.csv")
annual = pd.read_csv("annual.csv")
fig, ax = plt.subplots(figsize=(10, 4))
x = cap["fiscal_year"].to_numpy()
ax.bar(x, cap["capacity"], color=CATEGORY_COLORS[2], label="solar + wind capacity (end of FY)")
ax.set_ylabel("capacity (10,000 kW)")
ax.set_ylim(0, 1600)
ax.set_xticks(x)
ax.set_xticklabels([str(v) for v in x], rotation=0, fontsize=9)
ax.set_xlabel("fiscal year")
ax2 = ax.twinx()
ax2.plot(annual["fiscal_year"], annual["curtail_rate"], color=ACCENT, marker="o", linewidth=2,
         label="curtailment rate", zorder=3)
for fy, r in zip(annual["fiscal_year"], annual["curtail_rate"]):
    ax2.text(fy, r + 0.45, f"{r:.1f}%", ha="center", fontsize=9, color=ACCENT)
ax2.set_ylim(0, 10)
ax2.set_ylabel("curtailment rate (%)")
ax2.grid(False)
# 2つの軸の凡例をまとめる
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=9, frameon=False)
ax.set_title("Kyushu: capacity of solar + wind and curtailment rate")
fig.tight_layout()
fig.savefig("u01_trend.png")
plt.close(fig)

# ---------- 年度 × 月の出力制御の日数 ----------
daily = pd.read_csv("kyushu_daily.csv", parse_dates=["date"])
done = daily[daily["actual_curtail"] > 0].copy()
done["month"] = done["date"].dt.month
months = [4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3]
tab = done.pivot_table(index="fy", columns="month", values="actual_curtail", aggfunc="count", fill_value=0)
tab = tab.reindex(columns=months, fill_value=0)
fig, ax = plt.subplots(figsize=(10, 4))
cmap = matplotlib.colors.LinearSegmentedColormap.from_list("teal", ["#ffffff", PRIMARY])
im = ax.imshow(tab.to_numpy(), cmap=cmap, vmin=0, vmax=31, aspect="auto")
ax.set_xticks(range(len(months)))
ax.set_xticklabels([str(m) for m in months])
ax.set_yticks(range(len(tab.index)))
ax.set_yticklabels([str(v) for v in tab.index])
ax.set_xlabel("month (fiscal year starts in April)")
ax.set_ylabel("fiscal year")
ax.grid(False)
# マスに日数を書く(0 は空欄)
for i in range(tab.shape[0]):
    for j in range(tab.shape[1]):
        v = tab.iat[i, j]
        if v > 0:
            ax.text(j, i, str(v), ha="center", va="center", fontsize=9,
                    color="white" if v >= 16 else "#333333")
fig.colorbar(im, ax=ax, label="days with curtailment")
ax.set_title("days with curtailment by month (FY2018 started in October)")
fig.tight_layout()
fig.savefig("u01_season.png")
plt.close(fig)

# ---------- 2026年5月4日12時の需給 ----------
m = pd.read_csv("minday_2026.csv").set_index("item")["value"]
supply = [
    ("nuclear / hydro / geothermal", m["nuclear_hydro_geo"], CATEGORY_COLORS[0]),
    ("thermal", m["thermal"], CATEGORY_COLORS[1]),
    ("biomass / other", m["biomass"] + m["other"], CATEGORY_COLORS[2]),
    ("wind", m["wind"], "#a9c98a"),
    ("solar (before curtailment)", m["solar"], "#e3b448"),
]
demand = m.sum()
use = [
    ("demand", demand, "#5b5b5b"),
    ("pumping", -m["pumping"], "#7a6fa8"),
    ("export to other areas", -m["interconnector"], "#9aa9d6"),
    ("curtailment", -m["curtailment"], ACCENT),
]
fig, ax = plt.subplots(figsize=(10, 4))
for col, parts in [(0, supply), (1, use)]:
    left = 0
    for label, v, color in parts:
        ax.barh(col, v, left=left, color=color, edgecolor="white", label=label, height=0.6)
        ax.text(left + v / 2, col, f"{v:.0f}", ha="center", va="center", fontsize=9,
                color="white" if color in (CATEGORY_COLORS[0], "#5b5b5b", ACCENT, "#7a6fa8") else "#333333")
        left += v
ax.set_yticks([0, 1])
ax.set_yticklabels(["generation", "where it went"])
ax.invert_yaxis()
ax.set_xlabel("power (10,000 kW)")
ax.set_xlim(0, 1700)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), fontsize=9, ncol=5, frameon=False)
ax.set_title("Kyushu, May 4, 2026, 12:00 (minimum-demand day)")
fig.tight_layout()
fig.savefig("u01_minday.png")
plt.close(fig)
