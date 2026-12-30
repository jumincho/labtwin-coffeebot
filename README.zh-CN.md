<div align="center">

🇺🇸 [English](README.md) | 🇰🇷 [한국어](README.ko.md) | 🇨🇳 **简体中文** | 🇭🇰 [繁體中文](README.zh-HK.md) | 🇯🇵 [日本語](README.ja.md)

# LabTwin CoffeeBot

<table>
<tr><td align="center"><video src="https://github.com/user-attachments/assets/22e3b859-a02a-4d41-af4e-e974277ccd9c" controls width="100%"></video></td></tr>
<tr><td align="center">左边是训练前，右边是训练后，数字是杯中剩余的咖啡量。<br><sub>3 分 20 秒，有声音。看不到播放器时，请<a href="docs/media/before-after.mp4?raw=true">下载 MP4</a>。</sub></td></tr>
</table>

**把一间真实的实验室搬进仿真，并让人形机器人在里面学会冲咖啡、端咖啡而不洒出来。**

![Isaac Sim 6.2](https://img.shields.io/badge/Isaac_Sim-6.2-76B900?logo=nvidia&logoColor=white)
![Isaac Lab 3.0](https://img.shields.io/badge/Isaac_Lab-3.0-76B900?logo=nvidia&logoColor=white)
![Robot: Unitree G1](https://img.shields.io/badge/Robot-Unitree_G1-1f6feb)
![Method: PPO](https://img.shields.io/badge/Method-PPO-8957e5)

</div>

## 简介

这个项目分为两部分。

- **实验室：** 把一间真实的实验室重建成数字孪生，也就是它的虚拟副本。里面的门会打开，椅子会滑动，
  有人走过，咖啡机的按键可以按下。
- **机器人：** Unitree G1 在这间实验室里学会冲洗咖啡机、检查咖啡豆、萃取浓缩咖啡，并把纸杯端到桌子上。

杯子没有固定在手上，只靠两根手指的摩擦力夹住，所以一次碰撞或急停就可能把咖啡洒掉。
这里的一切都发生在仿真中，没有使用真实机器人。

| 萃取 | 抓取 | 搬运 | 放下 |
| :---: | :---: | :---: | :---: |
| <img src="docs/media/brew.jpg" width="200" alt="浓缩咖啡流入纸杯"> | <img src="docs/media/grip.jpg" width="200" alt="两指夹爪伸向纸杯"> | <img src="docs/media/carry.jpg" width="200" alt="机器人端着杯子从人旁边走过"> | <img src="docs/media/place.jpg" width="200" alt="夹爪把杯子放到桌上"> |

```mermaid
flowchart LR
  subgraph S1["1. 搭建实验室"]
    direction LR
    A["3D 扫描、照片、视频"] --> B["相机位置与深度"]
    B --> C["外观：Blender 与 USD"]
    B --> D["物理：碰撞形状与活动物体"]
  end
  subgraph S2["2. 训练机器人"]
    direction LR
    E["训练四个策略"] --> F["用验证结果选策略"] --> G["在 1,024 个场景中测试"]
  end
  S1 --> S2
```

## 搭建实验室

同一个房间在同一坐标系里建了两遍：一遍是看到的样子，一遍是机器人能碰到的物理空间。
因此，画面再怎么变，门的开合范围和脚下打滑的位置都不会变。

| 咖啡机旁 | 门与通道 | 送达的桌子 |
| :---: | :---: | :---: |
| <img src="docs/media/twin-coffee.jpg" width="270" alt="虚拟实验室里站在咖啡机前的机器人"> | <img src="docs/media/twin-door.jpg" width="270" alt="从虚拟实验室打开的门走进来的人"> | <img src="docs/media/twin-desk.jpg" width="270" alt="把杯子放到虚拟桌面上的机器人"> |

|  | 步骤 | 做了什么 | 代码 |
|---:|---|---|---|
| 1 | **收集房间资料** | 用已有的 3D 扫描确定大致形状，再用 6 张照片和 437 帧房间视频补充细节。 | [scan](archive/research/studio/scan.py) |
| 2 | **求出相机位置** | 用 COLMAP 计算每张图像的拍摄位置，再把结果对齐到以米为单位的房间坐标。 | [cameras](archive/research/V3/src/native.py), [align](archive/research/V3/src/align_native.py) |
| 3 | **估计深度** | 用 HY-WorldMirror 2.0、Depth Anything 3 和 π³X 分别估计 424 个视角的深度，合并后再按 COLMAP 找到的点校正。 | [depth](archive/research/V3/src/pyramid.py), [fuse](archive/research/V3/src/fuse.py) |
| 4 | **还原外观** | 去掉手、杯子等移动过的部分，其余用约 187 万个 3D 高斯表示，也就是可以从任意角度观看的彩色小颗粒。 | [mask](archive/research/V3/src/mask_native.py), [fit](archive/research/V3/src/prism.py) |
| 5 | **制作物体模型** | 在 Blender 中按实际尺寸分别制作家具、材质、灯光、带铰链的门和咖啡机，再导出为 USD 供 Isaac Sim 使用。 | [build](archive/research/EditableBlender/build.py), [export](archive/research/EditableBlender/export_usd.py) |
| 6 | **变成可碰撞的空间** | 在 Isaac Lab 中为地面和家具等放置 183 个碰撞形状。门会打开，椅子会滑动，有两个人走动，地面最多有两处湿滑。 | [room](methods/src/lab.py), [floor](methods/src/tiles.py), [movers](methods/src/scenes.py) |
| 7 | **让咖啡机工作** | 四个弹簧按键最多按下 13 mm，超过 6 mm 才算按下。冲洗用水 45 mL，咖啡豆少于 20 g 时不会萃取。 | [machine](methods/src/dispenser.py), [bean sensor](methods/src/paper_sensor.py) |
| 8 | **倒入咖啡** | 纸杯是没有任何固定的 14 g 物体，每增加 1 mL 咖啡就重 1 g。咖啡的晃动和溢出量由快速模型计算。 | [coffee](methods/src/wavecup.py) |

### 与真实房间有多接近

| 用预留数据检查的项目 | 结果 |
|---|---:|
| 深度误差中位数 | 0.85% |
| 深度误差小于 5% 的点 | 92.4% |
| 24 个未参与颜色训练的视角的颜色吻合度（PSNR，越高越好） | 21.05 dB |

深度是与同一批素材中找到的点比较，不是用卷尺测量的，因此实际相差多少厘米无从得知。没有花纹的墙和反光表面最不确定。
扫描、拍摄素材和完成的 3D 场景都不在本仓库中。

完整步骤、设置和局限见[实验室是怎样搭建的](docs/twin.md)（英文）。

## 训练机器人

四个小型策略用强化学习方法 PPO 训练。

| 策略 | 决定什么 |
|---|---|
| 按键与抓取 | 按哪里、按多深、手指张开多宽 |
| 搬运 | 每 0.2 秒微调行走速度和转向 |
| 手腕 | 让杯子保持水平的手腕角度 |
| 放置 | 何时何地放下杯子并松手 |

其余部分不是在这里学习的。行走使用 NVIDIA 预训练的 G1 策略，手臂使用逆运动学，按键顺序和咖啡豆不足时停止的条件由固定规则决定。

## 结果

所有策略都在相同的 1,024 个仿真场景中测试，16 种情况各 64 个。

| 1,024 次配送中 | 训练前 | 训练后 |
|---|---:|---:|
| **一滴未洒并送达** | **132 (12.9%)** | **993 (97.0%)** |
| 碰到移动的人或物 | 891 | 20 |
| 摔倒 | 721 | 16 |
| 掉落杯子 | 749 | 13 |
| 洒出咖啡 | 855 | 30 |

一次配送可能同时出现多种失败，因此各失败项有重叠。

- **“训练前”的含义：** 只有搬运策略未经训练。如果所有策略都未训练，机器人连咖啡机都打不开，成功次数为 0。
- **有效的做法：** 用多种情况叠加的场景训练。只重复熟悉的情况时，成功次数停在 829。
- **仍然困难的情况：** 刚过门口椅子就滑出来。这种情况 64 次中成功 42 次，剩余 31 次失败中有 22 次出自这里。
- **影响不大的因素：** 在这项测试中，即使遮住训练后策略对周围环境的观测，仍成功 987 次。

洒出量由快速液体模型估算，并非实测。模型的局限和后续测试见[报告](docs/report.pdf)（韩文，10 页）。

## 核对数字

需要 Python 3.11 或更高版本，在 CPU 上几秒即可完成。

```sh
python -m pip install numpy
python tools/verify.py
```

它会重建 1,024 个测试条件，重新统计所有结果，并将三个训练好的策略与保存的输出对比。

仅凭本仓库无法重新运行完整仿真。实验室扫描、NVIDIA 机器人资产和训练检查点未包含在内。

## 仓库结构

| 文件夹 | 内容 |
|---|---|
| [`docs/`](docs) | 视频、场景图片、报告和[实验室搭建说明](docs/twin.md) |
| [`experiments/`](experiments) | 测试条件、结果和学习曲线（CSV） |
| [`methods/`](methods) | 仿真与训练代码，以及三个训练好的策略 |
| [`paper_cup/`](paper_cup) | 纸杯、咖啡豆检查、奖励和 PPO 更新的独立小示例 |
| [`tools/`](tools) | 上面的核对工具 |
| [`archive/`](archive) | 第一个原型和研究脚本 |

## 致谢

由 [Jumin Cho](https://github.com/jumincho) 于 2026 年 12 月制作。

- **仿真：** NVIDIA 的 [Isaac Sim](https://github.com/isaac-sim/IsaacSim) 和
  [Isaac Lab](https://github.com/isaac-sim/IsaacLab)，以及其中的 Unitree G1 模型和行走策略。
- **声音与字体：** [Kenney](https://kenney.nl/assets/impact-sounds) 和
  [Joseph Sardin](https://bigsoundbank.com/footsteps-shoe-on-concrete-s0514.html)（CC0），Noto Sans KR（SIL OFL 1.1）。
- **整理：** 本仓库 2026 年 12 月的整理（包括这些 README）由 Claude 在 Claude Duet 中完成，使用了 [Claude Duet promotional credit (December offer)](https://support.claude.com/en/articles/18709048-claude-duet-promotional-credit-december-offer)。
