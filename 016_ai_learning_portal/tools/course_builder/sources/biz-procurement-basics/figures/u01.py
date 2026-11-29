"""単元1(電気の小売と卸電力市場の仕組み)の図を作る。共通スタイル適用済みの前提(make-figures.mjs が適用する)。

- u01_bid_curve.png : スポット市場の価格の決まり方(売り入札と買い入札の曲線。架空の値のイメージ)
- u01_jepx.png      : スポット市場のシステムプライスの推移(JEPX の公表データの集計)
"""
import numpy as np
import pandas as pd

# ---------- 価格の決まり方(イメージ) ----------
# 売り入札: 安い電源から順に並べた曲線。供給の余裕がなくなる右端で急に高くなる(架空の値)
q = np.linspace(0, 100, 401)


def sell_curve(capacity: float) -> np.ndarray:
    """売り入札の曲線(capacity は売り入札の総量)。右端に近づくと価格が急に上がる。"""
    x = np.clip(q / capacity, 0, 0.999)
    return 4 + 8 * x + 0.6 / (1 - x) ** 2 - 0.6


def buy_curve(level: float) -> np.ndarray:
    """買い入札の曲線(level は買いたい量の目安)。必ず買いたい量までは高い価格でも買う。"""
    return np.where(q < level, 200 - (q / level) * 60, 140 - (q - level) * 25)


cases = [
    ("normal day", 100, 58),
    ("cold wave + fuel shortage", 80, 68),
]
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
for ax, (title, cap, level) in zip(axes, cases):
    s = sell_curve(cap)
    b = buy_curve(level)
    s_plot = np.where(q < cap, s, np.nan)
    ax.plot(q, s_plot, color=PRIMARY, linewidth=2.2, label="sell bids")
    ax.plot(q, np.clip(b, 0, None), color=ACCENT, linewidth=2.2, label="buy bids")
    # 交わる点 = 約定価格と約定量
    i = int(np.nanargmin(np.abs(np.where(q < cap, s, np.inf) - b)))
    ax.scatter([q[i]], [s[i]], s=60, color="#333333", zorder=5)
    ax.annotate(f"price {s[i]:.0f}", (q[i], s[i]), xytext=(q[i] - 40, s[i] + 30),
                fontsize=10, arrowprops=dict(arrowstyle="->", color="#333333"))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 160)
    ax.set_xlabel("volume")
    ax.set_title(title)
axes[0].set_ylabel("price (yen/kWh)")
axes[0].legend(loc="upper left", frameon=False)
fig.tight_layout()
fig.savefig("u01_bid_curve.png")
plt.close(fig)

# ---------- スポット市場の価格の推移(JEPX の公表データ) ----------
m = pd.read_csv("jepx_monthly.csv")
w = pd.read_csv("jepx_winter2020.csv", parse_dates=["date"])
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"width_ratios": [1.6, 1]})
x = np.arange(len(m))
axes[0].bar(x, m["avg"], color=PRIMARY, width=0.8)
ticks = [i for i, s in enumerate(m["month"]) if s.endswith("-04")]
axes[0].set_xticks(ticks)
axes[0].set_xticklabels([f"FY{m['fy'][i]}" for i in ticks])
axes[0].set_ylabel("yen/kWh")
axes[0].set_title("system price: monthly average (FY2020-2025)")
axes[1].plot(w["date"], w["avg"], color=ACCENT, linewidth=2)
axes[1].set_ylabel("yen/kWh")
axes[1].set_title("daily average (Dec 2020 - Jan 2021)")
axes[1].set_xticks(pd.to_datetime(["2020-12-01", "2020-12-15", "2021-01-01", "2021-01-15", "2021-01-31"]))
axes[1].set_xticklabels(["12/1", "12/15", "1/1", "1/15", "1/31"])
fig.tight_layout()
fig.savefig("u01_jepx.png")
plt.close(fig)
