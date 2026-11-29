"""単元2(課題を定義する)の解説・演習に使う数値を計算して確かめる。"""

# 解説: 指標の選び方で結論が変わる例(億kWh)
# 現状: 発電可能量 150、出力制御量 9.0
cases = {
    "現状": (150, 9.0),
    "案A 新規接続を止める": (150, 9.0),
    "案B 接続が10%増える": (165, 12.0),
}
for name, (potential, curtail) in cases.items():
    used = potential - curtail
    print(f"{name}: 発電可能量 {potential} 制御量 {curtail} 使えた再エネ {used} 制御率 {curtail / potential * 100:.2f}%")

# 演習: 案C 接続が20%増え、蓄電池も増やした場合(発電可能量 180、制御量 12.6)
potential, curtail = 180, 12.6
print(f"演習 案C: 使えた再エネ {potential - curtail:.1f} 制御率 {curtail / potential * 100:.2f}%")
print("案C と現状の、使えた再エネの差", round((potential - curtail) - (150 - 9.0), 1))
