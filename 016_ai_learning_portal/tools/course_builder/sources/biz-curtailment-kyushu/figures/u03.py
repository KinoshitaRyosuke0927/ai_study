"""単元3(年度による上下を説明する)の図を作る。共通スタイル適用済みの前提(make-figures.mjs が適用する)。

- u03_years.png : 2023〜2025年度の出力制御率・接続量1kWあたりの発電可能量・総需要
- u03_peak.png  : 4〜5月の制御日の、最大余剰の時刻の需給の平均(2023年度と2024年度。演習で 2025年度を使うため載せない)
"""
import numpy as np
import pandas as pd

# ---------- 年度の比較 ----------
annual = pd.read_csv("annual.csv").set_index("fiscal_year")
cap = pd.read_csv("capacity.csv").set_index("fiscal_year")["capacity"]
years = [2023, 2024, 2025]
rate = [annual.loc[y, "curtail_rate"] for y in years]
# 止めなければ発電できた量(億kWh)÷ 年度初めの接続量(万kW)× 10,000 = 1kW あたりの時間
hours = [annual.loc[y, "curtail_kwh"] / (annual.loc[y, "curtail_rate"] / 100) / cap[y - 1] * 10000 for y in years]
demand = [annual.loc[y, "demand_kwh"] for y in years]
fig, axes = plt.subplots(1, 3, figsize=(12, 3.6))
panels = [
    (axes[0], rate, "curtailment rate (%)", (0, 10), "{:.1f}%", ACCENT, "curtailment rate"),
    (axes[1], hours, "hours (potential kWh per kW)", (1000, 1350), "{:.0f}", PRIMARY, "potential output per kW"),
    (axes[2], demand, "100 million kWh", (800, 900), "{:.0f}", CATEGORY_COLORS[1], "annual demand"),
]
x = np.arange(len(years))
for ax, vals, ylabel, ylim, fmt, color, title in panels:
    ax.bar(x, vals, color=color, width=0.6)
    ax.set_xticks(x)
    ax.set_xticklabels([f"FY{y}" for y in years])
    ax.set_ylim(*ylim)
    ax.set_ylabel(ylabel)
    span = ylim[1] - ylim[0]
    for xi, v in zip(x, vals):
        ax.text(xi, v + span * 0.02, fmt.format(v), ha="center", fontsize=9)
    ax.set_title(title)
fig.tight_layout()
fig.savefig("u03_years.png")
plt.close(fig)

# ---------- 4〜5月の制御日の需給の平均(2023年度と2024年度) ----------
daily = pd.read_csv("kyushu_daily.csv", parse_dates=["date"])
d = daily[(daily["actual_curtail"] > 0) & (daily["date"].dt.month.isin([4, 5])) & (daily["fy"].isin([2023, 2024]))]
g = d.groupby("fy")[["actual_supply", "actual_re", "actual_demand", "actual_pump", "actual_export"]].mean().round(0)
fig, ax = plt.subplots(figsize=(10, 4.2))
pos = {2023: 0, 2024: 1}
for fy, row in g.iterrows():
    base = pos[fy] * 3
    other = row["actual_supply"] - row["actual_re"]
    curtail = row["actual_supply"] - row["actual_demand"] - row["actual_pump"] - row["actual_export"]
    # 左の柱: 供給(再エネ以外 + 再エネ(制御前))
    ax.bar(base, other, color=CATEGORY_COLORS[1], width=0.8, label="other supply" if fy == 2023 else None)
    ax.bar(base, row["actual_re"], bottom=other, color="#e3b448", width=0.8,
           label="solar + wind (before curtailment)" if fy == 2023 else None)
    ax.text(base, other / 2, f"{other:.0f}", ha="center", va="center", fontsize=9, color="white")
    ax.text(base, other + row["actual_re"] / 2, f"{row['actual_re']:.0f}", ha="center", va="center", fontsize=9)
    # 右の柱: 行き先(需要 + 揚水 + 域外送電 + 出力制御)
    bottom = 0
    for key, label, color, tc in [("actual_demand", "demand", "#5b5b5b", "white"),
                                  ("actual_pump", "pumping", "#7a6fa8", "white"),
                                  ("actual_export", "export", "#9aa9d6", "#333333")]:
        ax.bar(base + 1, row[key], bottom=bottom, color=color, width=0.8, label=label if fy == 2023 else None)
        ax.text(base + 1, bottom + row[key] / 2, f"{row[key]:.0f}", ha="center", va="center", fontsize=9, color=tc)
        bottom += row[key]
    ax.bar(base + 1, curtail, bottom=bottom, color=ACCENT, width=0.8, label="curtailment" if fy == 2023 else None)
    ax.text(base + 1, bottom + curtail / 2, f"{curtail:.0f}", ha="center", va="center", fontsize=9, color="white")
ax.set_xticks([0, 1, 3, 4])
ax.set_xticklabels(["FY2023\nsupply", "FY2023\nwhere it went", "FY2024\nsupply", "FY2024\nwhere it went"])
ax.set_ylabel("average power (10,000 kW)")
ax.set_ylim(0, 1700)
ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=9, frameon=False)
ax.set_title("curtailment days in April-May: average at the time of maximum surplus")
fig.tight_layout()
fig.savefig("u03_peak.png")
plt.close(fig)
