"""単元5(AIとデータ活用の価値を判断する)の図を作る。共通スタイル適用済みの前提(make-figures.mjs が適用する)。

- u05_dayahead.png : 前日の予測に備えを上乗せして指示した制御量と、実際に必要だった制御量(イメージ。数値は checks/u05.py と同じ)
"""
import numpy as np

hours = np.arange(9, 17)
actual = np.array([0, 150, 300, 380, 340, 220, 60, 0])
forecast = np.array([0, 180, 330, 400, 370, 260, 90, 0])
instructed = np.where(forecast > 0, forecast + 40, 0)

fig, ax = plt.subplots(figsize=(9, 4))
ax.fill_between(hours, actual, instructed, color=ACCENT, alpha=0.25, label="excess curtailment")
ax.plot(hours, instructed, color=ACCENT, linewidth=2, marker="o", label="instructed the day before (forecast + margin)")
ax.plot(hours, forecast, color="#333333", linestyle="--", linewidth=1.5, label="day-ahead forecast")
ax.plot(hours, actual, color=PRIMARY, linewidth=2.5, marker="o", label="actually needed")
ax.set_xticks(hours)
ax.set_xlabel("hour")
ax.set_ylabel("curtailment (10,000 kW)")
ax.set_ylim(0, 500)
ax.legend(loc="upper right", fontsize=9)
ax.set_title("day-ahead instruction vs. actual need (illustration)")
fig.tight_layout()
fig.savefig("u05_dayahead.png")
plt.close(fig)
