<div align="center">

🇺🇸 [English](README.md) | 🇰🇷 [한국어](README.ko.md) | 🇨🇳 [简体中文](README.zh-CN.md) | 🇭🇰 **繁體中文** | 🇯🇵 [日本語](README.ja.md)

# LabTwin CoffeeBot

<table>
<tr><td align="center"><video src="https://github.com/user-attachments/assets/22e3b859-a02a-4d41-af4e-e974277ccd9c" controls width="100%"></video></td></tr>
<tr><td align="center">左邊是訓練前，右邊是訓練後，數字是杯中剩餘的咖啡量。<br><sub>3 分 20 秒，有聲音。看不到播放器時，請<a href="docs/media/before-after.mp4?raw=true">下載 MP4</a>。</sub></td></tr>
</table>

**把一間真實的實驗室搬進模擬世界，讓人形機械人在裏面學會沖咖啡、端咖啡而不倒瀉。**

![Isaac Sim 6.2](https://img.shields.io/badge/Isaac_Sim-6.2-76B900?logo=nvidia&logoColor=white)
![Isaac Lab 3.0](https://img.shields.io/badge/Isaac_Lab-3.0-76B900?logo=nvidia&logoColor=white)
![Robot: Unitree G1](https://img.shields.io/badge/Robot-Unitree_G1-1f6feb)
![Method: PPO](https://img.shields.io/badge/Method-PPO-8957e5)

</div>

## 簡介

這個項目分為兩部分。

- **實驗室：** 把一間真實的實驗室重建成數碼分身，也就是它的虛擬副本。裏面的門會打開，椅子會滑動，
  有人走過，咖啡機的按鍵可以按下。
- **機械人：** Unitree G1 在這間實驗室裏學會沖洗咖啡機、檢查咖啡豆、萃取特濃咖啡，並把紙杯端到桌上。

杯子沒有固定在手上，只靠兩隻手指的摩擦力夾住，所以一次碰撞或急停就可能倒瀉咖啡。
這裏的一切都在模擬中進行，沒有使用真實機械人。

| 萃取 | 抓取 | 搬運 | 放下 |
| :---: | :---: | :---: | :---: |
| <img src="docs/media/brew.jpg" width="200" alt="特濃咖啡流入紙杯"> | <img src="docs/media/grip.jpg" width="200" alt="兩指夾爪伸向紙杯"> | <img src="docs/media/carry.jpg" width="200" alt="機械人端着杯子從人旁邊走過"> | <img src="docs/media/place.jpg" width="200" alt="夾爪把杯子放到桌上"> |

```mermaid
flowchart LR
  subgraph S1["1. 搭建實驗室"]
    direction LR
    A["3D 掃描、相片、影片"] --> B["相機位置與深度"]
    B --> C["外觀：Blender 與 USD"]
    B --> D["物理：碰撞形狀與活動物件"]
  end
  subgraph S2["2. 訓練機械人"]
    direction LR
    E["訓練四個策略"] --> F["用驗證結果選策略"] --> G["在 1,024 個場景中測試"]
  end
  S1 --> S2
```

## 搭建實驗室

同一個房間在同一座標系裏建了兩次：一次是看到的樣子，一次是機械人能碰到的物理空間。
因此，畫面怎樣改變，門的開合範圍和腳下打滑的位置都不會變。

| 咖啡機旁 | 門與通道 | 送達的桌子 |
| :---: | :---: | :---: |
| <img src="docs/media/twin-coffee.jpg" width="270" alt="虛擬實驗室裏站在咖啡機前的機械人"> | <img src="docs/media/twin-door.jpg" width="270" alt="從虛擬實驗室打開的門走進來的人"> | <img src="docs/media/twin-desk.jpg" width="270" alt="把杯子放到虛擬桌面上的機械人"> |

|  | 步驟 | 做了甚麼 | 程式碼 |
|---:|---|---|---|
| 1 | **收集房間資料** | 用現有的 3D 掃描確定大致形狀，再用 6 張相片和 437 格房間影片補充細節。 | [scan](archive/research/studio/scan.py) |
| 2 | **求出相機位置** | 用 COLMAP 計算每張影像的拍攝位置，再把結果對齊到以米為單位的房間座標。 | [cameras](archive/research/V3/src/native.py), [align](archive/research/V3/src/align_native.py) |
| 3 | **估計深度** | 用 HY-WorldMirror 2.0、Depth Anything 3 和 π³X 分別估計 424 個視角的深度，合併後再按 COLMAP 找到的點校正。 | [depth](archive/research/V3/src/pyramid.py), [fuse](archive/research/V3/src/fuse.py) |
| 4 | **還原外觀** | 去掉手、杯子等移動過的部分，其餘用約 187 萬個 3D 高斯表示，也就是可以從任何角度觀看的彩色小顆粒。 | [mask](archive/research/V3/src/mask_native.py), [fit](archive/research/V3/src/prism.py) |
| 5 | **製作物件模型** | 在 Blender 中按實際尺寸分別製作傢俬、材質、燈光、有鉸鏈的門和咖啡機，再匯出為 USD 供 Isaac Sim 使用。 | [build](archive/research/EditableBlender/build.py), [export](archive/research/EditableBlender/export_usd.py) |
| 6 | **變成可碰撞的空間** | 在 Isaac Lab 中為地面和傢俬等放置 183 個碰撞形狀。門會打開，椅子會滑動，有兩個人走動，地面最多有兩處濕滑。 | [room](methods/src/lab.py), [floor](methods/src/tiles.py), [movers](methods/src/scenes.py) |
| 7 | **讓咖啡機運作** | 四個彈簧按鍵最多按下 13 mm，超過 6 mm 才算按下。沖洗用水 45 mL，咖啡豆少於 20 g 時不會萃取。 | [machine](methods/src/dispenser.py), [bean sensor](methods/src/paper_sensor.py) |
| 8 | **倒入咖啡** | 紙杯是沒有任何固定的 14 g 物件，每增加 1 mL 咖啡就重 1 g。咖啡的晃動和溢出量由快速模型計算。 | [coffee](methods/src/wavecup.py) |

### 與真實房間有多接近

| 用預留數據檢查的項目 | 結果 |
|---|---:|
| 深度誤差中位數 | 0.85% |
| 深度誤差小於 5% 的點 | 92.4% |
| 24 個未參與顏色訓練的視角的顏色吻合度（PSNR，愈高愈好） | 21.05 dB |

深度是與同一批素材中找到的點比較，不是用拉尺量度的，因此實際相差多少厘米無從得知。沒有花紋的牆和反光表面最不確定。
掃描、拍攝素材和完成的 3D 場景都不在本儲存庫中。

完整步驟、設定和局限見[實驗室是怎樣搭建的](docs/twin.md)（英文）。

## 訓練機械人

四個小型策略用強化學習方法 PPO 訓練。

| 策略 | 決定甚麼 |
|---|---|
| 按鍵與抓取 | 按哪裏、按多深、手指張開多闊 |
| 搬運 | 每 0.2 秒微調步行速度和轉向 |
| 手腕 | 讓杯子保持水平的手腕角度 |
| 放置 | 何時何地放下杯子並鬆手 |

其餘部分不是在這裏學習的。步行使用 NVIDIA 預先訓練的 G1 策略，手臂使用逆運動學，按鍵次序和咖啡豆不足時停止的條件由固定規則決定。

## 結果

所有策略都在相同的 1,024 個模擬場景中測試，16 種情況各 64 個。

| 1,024 次運送中 | 訓練前 | 訓練後 |
|---|---:|---:|
| **一滴未瀉並送達** | **132 (12.9%)** | **993 (97.0%)** |
| 碰到移動的人或物 | 891 | 20 |
| 跌倒 | 721 | 16 |
| 跌落杯子 | 749 | 13 |
| 倒瀉咖啡 | 855 | 30 |

一次運送可能同時出現多種失敗，因此各失敗項目有重疊。

- **「訓練前」的意思：** 只有搬運策略未經訓練。如果所有策略都未訓練，機械人連咖啡機都開不到，成功次數為 0。
- **有效的做法：** 用多種情況疊加的場景訓練。只重複熟悉的情況時，成功次數停在 829。
- **仍然困難的情況：** 剛過門口椅子就滑出來。這種情況 64 次中成功 42 次，剩餘 31 次失敗中有 22 次出自這裏。
- **影響不大的因素：** 在這項測試中，即使遮住訓練後策略對周圍環境的觀測，仍成功 987 次。

倒瀉量由快速液體模型估算，並非實測。模型的局限和後續測試見[報告](docs/report.pdf)（韓文，10 頁）。

## 核對數字

需要 Python 3.11 或更新版本，在 CPU 上幾秒即可完成。

```sh
python -m pip install numpy
python tools/verify.py
```

它會重建 1,024 個測試條件，重新統計所有結果，並將三個訓練好的策略與已儲存的輸出比較。

單靠本儲存庫無法重新執行完整模擬。實驗室掃描、NVIDIA 機械人資產和訓練檢查點並未包含在內。

## 儲存庫結構

| 資料夾 | 內容 |
|---|---|
| [`docs/`](docs) | 影片、場景圖片、報告和[實驗室搭建說明](docs/twin.md) |
| [`experiments/`](experiments) | 測試條件、結果和學習曲線（CSV） |
| [`methods/`](methods) | 模擬與訓練程式碼，以及三個訓練好的策略 |
| [`paper_cup/`](paper_cup) | 紙杯、咖啡豆檢查、獎勵和 PPO 更新的獨立小範例 |
| [`tools/`](tools) | 上面的核對工具 |
| [`archive/`](archive) | 第一個原型和研究腳本 |

## 鳴謝

由 [Jumin Cho](https://github.com/jumincho) 於 2026 年 12 月製作。

- **模擬：** NVIDIA 的 [Isaac Sim](https://github.com/isaac-sim/IsaacSim) 和
  [Isaac Lab](https://github.com/isaac-sim/IsaacLab)，以及其中的 Unitree G1 模型和步行策略。
- **聲音與字型：** [Kenney](https://kenney.nl/assets/impact-sounds) 和
  [Joseph Sardin](https://bigsoundbank.com/footsteps-shoe-on-concrete-s0514.html)（CC0），Noto Sans KR（SIL OFL 1.1）。
- **整理：** 本儲存庫 2026 年 12 月的整理（包括這些 README）由 Claude 在 Claude Duet 中完成，使用了 [Claude Duet promotional credit (December offer)](https://support.claude.com/en/articles/18709048-claude-duet-promotional-credit-december-offer)。
