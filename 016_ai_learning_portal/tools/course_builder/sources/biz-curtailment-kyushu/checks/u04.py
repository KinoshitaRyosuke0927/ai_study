"""単元4(打ち手を評価する)の解説・演習に使う数値を計算して確かめる。

数値は公表資料の値:
- オンライン化・ルール別の見通し・再エネ電制・連系線: 九州電力送配電 2025年9月24日、2025年12月24日の資料
- 長期見通し・FIP: 資源エネルギー庁 2026年8月6日 資料1-1
- 系統用蓄電池: 資源エネルギー庁 2026年8月6日 資料2
"""

# 解説: オンライン化の状況(太陽光、万kW)
for when, new_online, old_offline, old_online in [("2025年3月末", 370.6, 74.5, 341.6), ("2025年9月末", 387.6, 73.8, 341.4)]:
    ratio = (new_online + old_online) / (new_online + old_offline + old_online) * 100
    switch = old_online / (old_offline + old_online) * 100
    print(when, "オンライン比率", round(ratio, 1), "%", "旧ルールの切替率", round(switch, 1), "%", "残るオフライン", old_offline)

# 演習: 2026年度の見通し。現状と、エリア全体がオンライン化した場合(参考)の全設備の制御量
print("全設備 現状 12.2億kWh / 全オンライン化 12.2億kWh → 差", round(12.2 - 12.2, 1))
print("旧ルール オフライン 13.0% → 全オンライン化の旧ルール 8.8%")

# 演習: 再エネ電制。「対策前の制御量の1割程度を削減」して 12.2億kWh になったとすると
after = 12.2
before = after / 0.9
print("対策前", round(before, 2), "効果", round(before - after, 2), "億kWh")
print("誤り(対策後の1割)", round(after * 0.1, 2))

# 解説: 連系線の活用率
print("関門連系線の活用率 想定 2025年度 80% → 実績(4〜6月) 95% → 2026年度の想定 85%")

# 解説・演習: 2035年度の長期見通し(九州、無制限・無補償ルール、%)
base = 21
measures = {"需要対策": 16, "供給対策": 19, "系統対策": 20}
for k, v in measures.items():
    print(k, v, "差", v - base)
print("差の単純合計", sum(v - base for v in measures.values()), "→ 単純に足すと", base + sum(v - base for v in measures.values()))
prev = {"対策前": 22, "需要対策": 17, "供給対策": 19, "系統対策": 20}
print("前年の試算", prev)

# 解説: FIP への移行(九州、2035年度、FIP 比率 25% の場合)
print("太陽光 従来ルール 24% / 順番変更後 FIT 31%(+7)/ FIP 2%")
# A社の発電所(止めなければ発電できる量 6,000万kWh)に当てはめた例
p = 6000
for name, rate in [("従来ルール", 24), ("FITのまま(順番変更後)", 31), ("FIPに移行", 2)]:
    print(name, rate, "% →", p * rate / 100, "万kWh")
print("FIT のまま と FIP の差", p * (31 - 2) / 100, "万kWh")
# 併設蓄電池の想定: 太陽光 1kW あたり 3kWh(5万kW なら)
print("A社 5万kW に 3kWh/kW の蓄電池", 5 * 3, "万kWh")

# 解説: 系統用蓄電池(全国、2026年3月末)
print("連系済み 84万kW / 契約申込み 約3,500万kW / 接続検討 約19,100万kW → 契約申込みは連系済みの",
      round(3500 / 84), "倍")
