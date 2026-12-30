<div align="center">

🇺🇸 [English](README.md) | 🇰🇷 [한국어](README.ko.md) | 🇨🇳 [简体中文](README.zh-CN.md) | 🇭🇰 [繁體中文](README.zh-HK.md) | 🇯🇵 **日本語**

# LabTwin CoffeeBot

<table>
<tr><td align="center"><video src="https://github.com/user-attachments/assets/22e3b859-a02a-4d41-af4e-e974277ccd9c" controls width="100%"></video></td></tr>
<tr><td align="center">左が学習前、右が学習後で、数字はカップに残ったコーヒーの量です。<br><sub>3 分 20 秒、音声あり。プレーヤーが表示されない場合は <a href="docs/media/before-after.mp4?raw=true">MP4</a> をダウンロードしてください。</sub></td></tr>
</table>

**実在する研究室をシミュレーションの中に再現し、そこでヒューマノイドロボットがコーヒーを淹れ、こぼさずに運ぶことを学びました。**

![Isaac Sim 6.2](https://img.shields.io/badge/Isaac_Sim-6.2-76B900?logo=nvidia&logoColor=white)
![Isaac Lab 3.0](https://img.shields.io/badge/Isaac_Lab-3.0-76B900?logo=nvidia&logoColor=white)
![Robot: Unitree G1](https://img.shields.io/badge/Robot-Unitree_G1-1f6feb)
![Method: PPO](https://img.shields.io/badge/Method-PPO-8957e5)

</div>

## 概要

このプロジェクトは 2 つの部分からなります。

- **研究室:** 実在する研究室をデジタルツイン、つまり仮想の複製として作りました。ドアが開き、椅子が動き、
  人が通り、コーヒーマシンのボタンが押せます。
- **ロボット:** その中で Unitree G1 が、マシンをすすぎ、豆の残量を確かめ、エスプレッソを抽出し、紙コップを
  机まで運ぶことを学びました。

カップは手に固定されていません。2 本の指の摩擦だけで持っているため、ぶつかったり急に止まったりすると
コーヒーをこぼしかねません。すべてシミュレーションでの結果で、実機は使っていません。

| 抽出 | 把持 | 運搬 | 置く |
| :---: | :---: | :---: | :---: |
| <img src="docs/media/brew.jpg" width="200" alt="紙コップに注がれるエスプレッソ"> | <img src="docs/media/grip.jpg" width="200" alt="カップに近づく 2 本指グリッパー"> | <img src="docs/media/carry.jpg" width="200" alt="カップを持って人の横を通るロボット"> | <img src="docs/media/place.jpg" width="200" alt="机にカップを置くグリッパー"> |

```mermaid
flowchart LR
  subgraph S1["1. 研究室をつくる"]
    direction LR
    A["3D スキャン、写真、動画"] --> B["カメラ位置と奥行き"]
    B --> C["見た目: Blender と USD"]
    B --> D["物理: 衝突形状と動く物"]
  end
  subgraph S2["2. ロボットを学習させる"]
    direction LR
    E["4 つの方策を学習"] --> F["検証で方策を選択"] --> G["1,024 場面で試験"]
  end
  S1 --> S2
```

## 研究室をつくる

同じ座標の上に部屋を 2 回作りました。1 つは目に見える姿、もう 1 つはロボットが触れる物理空間です。
そのため、絵が変わってもドアの動く範囲や足の滑る場所は変わりません。

| コーヒーマシン | ドアと通路 | 届け先の机 |
| :---: | :---: | :---: |
| <img src="docs/media/twin-coffee.jpg" width="270" alt="仮想研究室のコーヒーマシンの前に立つロボット"> | <img src="docs/media/twin-door.jpg" width="270" alt="仮想研究室の開いたドアから入る人"> | <img src="docs/media/twin-desk.jpg" width="270" alt="仮想の机にカップを置くロボット"> |

|  | 手順 | 行ったこと | コード |
|---:|---|---|---|
| 1 | **部屋の資料を集める** | 既存の 3D スキャンで大まかな形を決め、部屋を撮った写真 6 枚と動画の 437 フレームで細部を補いました。 | [scan](archive/research/studio/scan.py) |
| 2 | **カメラ位置を求める** | COLMAP で各画像の撮影位置を計算し、結果をメートル単位の部屋の座標に合わせました。 | [cameras](archive/research/V3/src/native.py), [align](archive/research/V3/src/align_native.py) |
| 3 | **奥行きを求める** | HY-WorldMirror 2.0、Depth Anything 3、π³X で 424 視点の奥行きをそれぞれ推定しました。3 つを統合し、COLMAP が見つけた点に合わせて補正しました。 | [depth](archive/research/V3/src/pyramid.py), [fuse](archive/research/V3/src/fuse.py) |
| 4 | **見た目を再現する** | 手やカップなど動いた部分は除きました。残りは、どの角度からも見られる小さな色の粒、約 187 万個の 3D ガウシアンで表しました。 | [mask](archive/research/V3/src/mask_native.py), [fit](archive/research/V3/src/prism.py) |
| 5 | **物をモデリングする** | 家具、材質、照明、蝶番つきのドア、コーヒーマシンを Blender で実寸に合わせて別々に作り、Isaac Sim 用に USD で書き出しました。 | [build](archive/research/EditableBlender/build.py), [export](archive/research/EditableBlender/export_usd.py) |
| 6 | **触れる空間にする** | Isaac Lab に床や家具などの衝突形状を 183 個置きました。ドアが開き、椅子が動き、2 人が歩き、床は最大 2 か所が濡れて滑りやすくなっています。 | [room](methods/src/lab.py), [floor](methods/src/tiles.py), [movers](methods/src/scenes.py) |
| 7 | **マシンを動かす** | 4 つのばね式ボタンは 13 mm まで沈み、6 mm を超えると押されたと判定します。すすぎは 45 mL で、豆が 20 g 未満なら抽出しません。 | [machine](methods/src/dispenser.py), [bean sensor](methods/src/paper_sensor.py) |
| 8 | **コーヒーを注ぐ** | 紙コップはどこにも固定されない 14 g の物体で、1 mL ごとに 1 g 重くなります。揺れとあふれた量は高速なモデルで計算します。 | [coffee](methods/src/wavecup.py) |

### 実際の部屋にどれだけ近いか

| 取り分けておいたデータでの確認 | 結果 |
|---|---:|
| 奥行き誤差の中央値 | 0.85% |
| 奥行き誤差が 5% 未満の点 | 92.4% |
| 色の学習から外した 24 視点での色の一致度（PSNR、高いほど良い） | 21.05 dB |

奥行きは巻き尺で測った値ではなく、同じ撮影素材から見つけた点と比べています。そのため、実際の誤差が何 cm かは
分かりません。模様のない壁や光る表面は特に不確かです。スキャン、撮影素材、完成した 3D シーンはこのリポジトリに
含まれていません。

詳しい手順、設定、限界は [研究室の作り方](docs/twin.md)（英語）にまとめました。

## ロボットを学習させる

4 つの小さな方策を、強化学習の手法である PPO で学習しました。

| 方策 | 決めること |
|---|---|
| ボタンと把持 | 押す位置と深さ、指を開く幅 |
| 運搬 | 歩く速さと向きを 0.2 秒ごとに微調整 |
| 手首 | カップを水平に保つ手首の角度 |
| 置く動作 | カップを下ろして離す位置とタイミング |

それ以外はここでは学習していません。歩行は NVIDIA の学習済み G1 方策、腕は逆運動学を使います。ボタンの順番と、
豆が足りないときに止まる条件は固定のルールです。

## 結果

どの方策も、同じ 1,024 個のシミュレーション場面で試験しました。16 種類の状況が 64 個ずつあります。

| 配達 1,024 回のうち | 学習前 | 学習後 |
|---|---:|---:|
| **こぼさずに配達** | **132 (12.9%)** | **993 (97.0%)** |
| 動く人や物に接触 | 891 | 20 |
| 転倒 | 721 | 16 |
| カップを落下 | 749 | 13 |
| コーヒーをこぼした | 855 | 30 |

1 回の配達で複数の失敗が重なることがあるため、失敗の行には重複があります。

- **「学習前」の意味:** 運搬の方策だけが未学習の状態です。すべての方策が未学習だと、マシンの電源を入れられず成功は 0 回です。
- **効果があったこと:** 複数の状況が重なる場面での訓練です。慣れた状況だけを繰り返した場合は 829 回にとどまりました。
- **まだ難しいこと:** ドアを過ぎた直後に椅子が動いてくる状況です。64 回中 42 回の成功で、残る失敗 31 回のうち 22 回を占めます。
- **差が小さかったこと:** 学習後の方策から周囲の情報を隠しても、この試験では 987 回成功しました。

こぼれた量は実測ではなく、高速な液体モデルによる推定です。モデルの限界と追加試験は
[レポート](docs/report.pdf)（韓国語、10 ページ）にあります。

## 数値を確かめる

Python 3.11 以上が必要で、CPU で数秒で終わります。

```sh
python -m pip install numpy
python tools/verify.py
```

1,024 個の試験条件を作り直し、すべての結果を数え直し、学習済みの方策 3 つを保存済みの出力と比べます。

このリポジトリだけでシミュレーション全体を再実行することはできません。研究室のスキャン、NVIDIA のロボット
アセット、学習チェックポイントは含まれていません。

## フォルダ構成

| フォルダ | 内容 |
|---|---|
| [`docs/`](docs) | 動画、場面の画像、レポート、[研究室の作り方](docs/twin.md) |
| [`experiments/`](experiments) | 試験条件、結果、学習曲線の CSV |
| [`methods/`](methods) | シミュレーションと学習のコード、学習済みの方策 3 つ |
| [`paper_cup/`](paper_cup) | カップ、豆の確認、報酬、PPO 更新を単体で動かす小さな例 |
| [`tools/`](tools) | 上の確認ツール |
| [`archive/`](archive) | 最初の試作と研究用スクリプト |

## クレジット

[Jumin Cho](https://github.com/jumincho) が 2026 年 12 月に制作しました。

- **シミュレーション:** NVIDIA の [Isaac Sim](https://github.com/isaac-sim/IsaacSim) と
  [Isaac Lab](https://github.com/isaac-sim/IsaacLab)、付属の Unitree G1 モデルと歩行方策。
- **音とフォント:** [Kenney](https://kenney.nl/assets/impact-sounds) と
  [Joseph Sardin](https://bigsoundbank.com/footsteps-shoe-on-concrete-s0514.html)（CC0）、Noto Sans KR（SIL OFL 1.1）。
- **整理:** このリポジトリの 2026 年 12 月の整理（これらの README を含む）は Claude が Claude Duet で行い、[Claude Duet promotional credit (December offer)](https://support.claude.com/en/articles/18709048-claude-duet-promotional-credit-december-offer) を利用しました。
