"""単元4(施策の効果を見積もる)の図を作る。共通スタイル適用済みの前提(make-figures.mjs が適用する)。

- u04_measures.png : 施策ごとの見込み効果(横軸)と、出力制御を1kWh減らすための費用(縦軸)
  数値は checks/u04.py で計算した値(講座用の仮定)
"""
measures = [
    # (ラベル, 見込み効果 億kWh, 円/kWh, 実現までの期間)
    ("A battery storage", 1.296, 32.4, "2-3 yrs"),
    ("B lower thermal min.", 1.728, 5.8, "1-2 yrs"),
    ("C interconnection", 2.880, 26.0, "~10 yrs"),
    ("D online control", 0.400, 2.0, "1-2 yrs"),
    ("E daytime tariff", 0.324, 9.3, "1 yr"),
]

fig, ax = plt.subplots(figsize=(9, 4.4))
for label, effect, cost, lead in measures:
    color = ACCENT if cost > 10 else PRIMARY
    ax.scatter(effect, cost, s=140, color=color, zorder=3)
    ax.annotate(f"{label}\n({lead})", (effect, cost), textcoords="offset points", xytext=(10, -4), fontsize=9)
ax.axhline(10, color="#333333", linestyle="--", linewidth=1.5)
ax.text(3.45, 10.8, "value of avoided curtailment: 10 yen/kWh (assumed)", ha="right", fontsize=9, color="#333333")
ax.set_xlim(0, 3.5)
ax.set_ylim(0, 40)
ax.set_xlabel("expected reduction (100 million kWh / year)")
ax.set_ylabel("cost per kWh reduced (yen)")
ax.set_title("expected effect and cost of each measure (assumed values)")
fig.tight_layout()
fig.savefig("u04_measures.png")
plt.close(fig)
