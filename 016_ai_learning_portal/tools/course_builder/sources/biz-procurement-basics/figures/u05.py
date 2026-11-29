"""単元5(AIとデータ活用の価値を判断する)の図を作る。共通スタイル適用済みの前提(make-figures.mjs が適用する)。

- u05_forecast.png : ある1日の、前日の需要の予測と実績(差がインバランスになる。架空の値のイメージ)
"""
import numpy as np

hour = np.arange(48) / 2
# 実績の需要(万kW): 朝と夕方に山がある冬の平日
actual = (180
          + 50 * np.exp(-((hour - 9.0) / 2.0) ** 2)
          + 90 * np.exp(-((hour - 18.5) / 2.2) ** 2)
          + 20 * np.exp(-((hour - 13.0) / 3.0) ** 2))
# 前日の予測: 夕方の冷え込みを小さく見込み、昼の需要を多めに見込んだ
forecast = (180
            + 48 * np.exp(-((hour - 9.0) / 2.0) ** 2)
            + 65 * np.exp(-((hour - 18.0) / 2.2) ** 2)
            + 32 * np.exp(-((hour - 13.0) / 3.0) ** 2))

fig, ax = plt.subplots(figsize=(10, 4.2))
ax.plot(hour, actual, color=PRIMARY, linewidth=2.2, label="actual demand")
ax.plot(hour, forecast, color=ACCENT, linewidth=2.2, linestyle="--", label="day-ahead forecast")
ax.fill_between(hour, forecast, actual, where=actual > forecast, interpolate=True, color=ACCENT, alpha=0.25,
                label="shortage (bought at imbalance price)")
ax.fill_between(hour, forecast, actual, where=actual <= forecast, interpolate=True, color=PRIMARY, alpha=0.2,
                label="surplus (sold at imbalance price)")
ax.set_xlim(0, 23.5)
ax.set_xticks(range(0, 25, 3))
ax.set_ylim(100, 320)
ax.set_xlabel("hour")
ax.set_ylabel("demand (10,000 kW)")
ax.legend(loc="upper left", fontsize=9, frameon=False)
ax.set_title("day-ahead demand forecast and actual (image)")
fig.tight_layout()
fig.savefig("u05_forecast.png")
plt.close(fig)
