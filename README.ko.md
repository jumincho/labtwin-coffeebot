<div align="center">

🇺🇸 [English](README.md) | 🇰🇷 **한국어** | 🇨🇳 [简体中文](README.zh-CN.md) | 🇭🇰 [繁體中文](README.zh-HK.md) | 🇯🇵 [日本語](README.ja.md)

# LabTwin CoffeeBot

<table>
<tr><td align="center"><video src="https://github.com/user-attachments/assets/22e3b859-a02a-4d41-af4e-e974277ccd9c" controls width="100%"></video></td></tr>
<tr><td align="center">왼쪽이 학습 전, 오른쪽이 학습 후이고 숫자는 컵에 남은 커피 양입니다.<br><sub>3분 20초, 소리 있음. 플레이어가 보이지 않으면 <a href="docs/media/before-after.mp4?raw=true">MP4 파일</a>을 받으세요.</sub></td></tr>
</table>

**실제 연구실을 시뮬레이션으로 옮기고, 그 안에서 휴머노이드 로봇이 커피를 뽑아 흘리지 않고 나르는 법을 배웠습니다.**

![Isaac Sim 6.2](https://img.shields.io/badge/Isaac_Sim-6.2-76B900?logo=nvidia&logoColor=white)
![Isaac Lab 3.0](https://img.shields.io/badge/Isaac_Lab-3.0-76B900?logo=nvidia&logoColor=white)
![Robot: Unitree G1](https://img.shields.io/badge/Robot-Unitree_G1-1f6feb)
![Method: PPO](https://img.shields.io/badge/Method-PPO-8957e5)

</div>

## 소개

이 프로젝트는 두 부분으로 이루어져 있습니다.

- **연구실:** 실제 연구실을 디지털 트윈, 곧 가상 복제 공간으로 만들었습니다. 문이 열리고, 의자가 밀리고,
  사람이 지나가고, 커피머신 버튼이 눌립니다.
- **로봇:** 그 안에서 Unitree G1이 커피머신을 헹구고, 원두를 확인하고, 에스프레소를 뽑아 종이컵을 책상까지
  나르는 법을 배웠습니다.

컵은 손에 고정되어 있지 않습니다. 두 손가락의 마찰만으로 잡고 있어서 부딪히거나 급하게 멈추면 커피를
쏟을 수 있습니다. 모든 과정은 시뮬레이션이며 실제 로봇은 사용하지 않았습니다.

| 추출 | 파지 | 운반 | 내려놓기 |
| :---: | :---: | :---: | :---: |
| <img src="docs/media/brew.jpg" width="200" alt="종이컵에 떨어지는 에스프레소"> | <img src="docs/media/grip.jpg" width="200" alt="컵으로 다가가는 두 손가락 그리퍼"> | <img src="docs/media/carry.jpg" width="200" alt="컵을 들고 사람 옆을 지나는 로봇"> | <img src="docs/media/place.jpg" width="200" alt="책상에 컵을 내려놓는 그리퍼"> |

```mermaid
flowchart LR
  subgraph S1["1. 연구실 만들기"]
    direction LR
    A["3D 스캔<br>사진, 영상"] --> B["카메라 위치<br>깊이"]
    B --> C["겉모습<br>Blender, USD"]
    B --> D["물리<br>충돌과 움직임"]
  end
  subgraph S2["2. 로봇 학습"]
    direction LR
    E["정책 네 개 학습"] --> F["검증으로<br>정책 선택"] --> G["1,024개<br>장면 시험"]
  end
  S1 --> S2
```

## 연구실 만들기

같은 좌표 위에 방을 두 번 만들었습니다. 하나는 눈에 보이는 모습이고, 다른 하나는 로봇이 닿는 물리
공간입니다. 그래서 그림이 달라져도 문이 열리는 범위나 발이 미끄러지는 곳은 바뀌지 않습니다.

| 커피머신 자리 | 문과 통로 | 배달할 책상 |
| :---: | :---: | :---: |
| <img src="docs/media/twin-coffee.jpg" width="270" alt="가상 연구실의 커피머신 앞에 선 로봇"> | <img src="docs/media/twin-door.jpg" width="270" alt="가상 연구실의 열린 문으로 들어오는 사람"> | <img src="docs/media/twin-desk.jpg" width="270" alt="가상 책상에 컵을 내려놓는 로봇"> |

|  | 단계 | 한 일 | 코드 |
|---:|---|---|---|
| 1 | **방의 자료 모으기** | 기존 3D 스캔으로 대략적인 형태를 잡고, 방을 찍은 사진 6장과 영상 프레임 437장으로 세부를 채웠습니다. | [scan](archive/research/studio/scan.py) |
| 2 | **카메라 위치 찾기** | COLMAP으로 각 장면을 어디서 찍었는지 계산하고, 결과를 미터 단위의 방 좌표에 맞췄습니다. | [cameras](archive/research/V3/src/native.py), [align](archive/research/V3/src/align_native.py) |
| 3 | **깊이 구하기** | HY-WorldMirror 2.0, Depth Anything 3, π³X로 424개 시점의 깊이를 각각 추정했습니다. 셋을 합친 뒤 COLMAP이 찾은 점에 맞춰 보정했습니다. | [depth](archive/research/V3/src/pyramid.py), [fuse](archive/research/V3/src/fuse.py) |
| 4 | **보이는 모습 되살리기** | 손이나 컵처럼 움직인 부분은 가려서 뺐습니다. 나머지는 어느 방향에서든 볼 수 있는 작은 색 덩어리인 3D 가우시안 약 187만 개로 표현했습니다. | [mask](archive/research/V3/src/mask_native.py), [fit](archive/research/V3/src/prism.py) |
| 5 | **물체 모델링** | 가구, 재질, 조명, 경첩이 달린 문, 커피머신을 Blender에서 실제 크기에 맞춰 따로따로 만들고, Isaac Sim에서 쓰도록 USD로 내보냈습니다. | [build](archive/research/EditableBlender/build.py), [export](archive/research/EditableBlender/export_usd.py) |
| 6 | **부딪히는 공간 만들기** | Isaac Lab에 바닥과 가구 등 충돌 형상 183개를 놓았습니다. 문이 열리고, 의자가 밀리고, 사람 두 명이 걸어 다니고, 바닥은 두 곳까지 젖어서 미끄럽습니다. | [room](methods/src/lab.py), [floor](methods/src/tiles.py), [movers](methods/src/scenes.py) |
| 7 | **커피머신 작동시키기** | 스프링 버튼 네 개는 13 mm까지 들어가고 6 mm를 넘으면 눌린 것으로 봅니다. 세척수는 45 mL이고, 원두가 20 g보다 적으면 추출하지 않습니다. | [machine](methods/src/dispenser.py), [bean sensor](methods/src/paper_sensor.py) |
| 8 | **커피 담기** | 종이컵은 어디에도 고정되지 않은 14 g짜리 물체이고, 커피 1 mL마다 1 g씩 무거워집니다. 커피의 출렁임과 넘친 양은 빠른 모형으로 계산합니다. | [coffee](methods/src/wavecup.py) |

### 실제 방과 얼마나 비슷한가

| 따로 빼 둔 자료로 확인한 항목 | 결과 |
|---|---:|
| 깊이 오차의 중앙값 | 0.85% |
| 깊이 오차가 5% 미만인 점 | 92.4% |
| 색 학습에서 뺀 24개 시점의 색 일치도(PSNR, 높을수록 좋음) | 21.05 dB |

깊이는 줄자로 잰 값이 아니라 같은 촬영 자료에서 찾은 점과 비교했습니다. 그래서 실제로 몇 cm 차이가 나는지는
알 수 없습니다. 무늬 없는 벽과 반짝이는 표면이 특히 불확실합니다. 스캔과 촬영 원본, 완성된 3D 장면은 이
저장소에 없습니다.

자세한 순서와 설정, 한계는 [연구실을 만든 방법](docs/twin.ko.md)에 정리했습니다.

## 로봇 학습

작은 정책 네 개를 강화학습 방법인 PPO로 학습했습니다.

| 정책 | 정하는 것 |
|---|---|
| 버튼과 파지 | 누를 위치와 깊이, 손가락을 벌리는 폭 |
| 운반 | 0.2초마다 걷는 속도와 방향을 조금씩 보정 |
| 손목 | 컵을 수평으로 유지하는 손목 각도 |
| 내려놓기 | 컵을 내리고 놓는 위치와 시점 |

나머지는 여기서 학습하지 않았습니다. 걷기는 NVIDIA가 미리 학습한 G1 정책을, 팔은 역기구학을 씁니다. 버튼을
누르는 순서와 원두가 부족할 때 멈추는 조건은 규칙으로 정했습니다.

## 결과

모든 정책을 똑같은 시뮬레이션 장면 1,024개에서 시험했습니다. 16가지 상황마다 64개씩입니다.

| 배달 1,024회 중 | 학습 전 | 학습 후 |
|---|---:|---:|
| **흘리지 않고 배달 성공** | **132 (12.9%)** | **993 (97.0%)** |
| 움직이는 대상과 부딪힘 | 891 | 20 |
| 넘어짐 | 721 | 16 |
| 컵을 떨어뜨림 | 749 | 13 |
| 커피를 흘림 | 855 | 30 |

한 번의 배달에서 여러 실패가 겹칠 수 있어 실패 항목끼리는 중복됩니다.

- **"학습 전"의 뜻:** 운반 정책만 학습하지 않은 상태입니다. 모든 정책이 학습 전이면 커피머신 전원도 켜지
  못해 성공이 0회입니다.
- **효과가 있었던 것:** 여러 상황이 겹치는 장면으로 훈련한 것입니다. 익숙한 상황만 반복하면 829회에 그쳤습니다.
- **아직 어려운 것:** 문을 지나자마자 의자가 밀려 나오는 상황입니다. 64회 중 42회만 성공했고, 남은 실패 31회
  중 22회가 여기서 나왔습니다.
- **차이가 작았던 것:** 학습한 정책에게 주변 정보를 가려도 이 시험에서는 987회 성공했습니다.

흘린 양은 실측이 아니라 빠른 액체 모형으로 추정한 값입니다. 모형의 한계와 추가 시험은
[보고서](docs/report.pdf)(10쪽)에 있습니다.

## 수치 확인하기

Python 3.11 이상이 필요하고, CPU에서 몇 초면 끝납니다.

```sh
python -m pip install numpy
python tools/verify.py
```

시험 조건 1,024개를 다시 만들고, 모든 결과를 다시 세고, 학습한 정책 세 개의 출력을 저장된 값과 비교합니다.

이 저장소만으로 전체 시뮬레이션을 다시 돌릴 수는 없습니다. 연구실 스캔, NVIDIA 로봇 에셋, 학습 체크포인트는
들어 있지 않습니다.

## 폴더 구조

| 폴더 | 내용 |
|---|---|
| [`docs/`](docs) | 영상, 장면 그림, 보고서, [연구실을 만든 방법](docs/twin.ko.md) |
| [`experiments/`](experiments) | 시험 조건, 결과, 학습 곡선 CSV |
| [`methods/`](methods) | 시뮬레이션과 학습 코드, 학습한 정책 세 개 |
| [`paper_cup/`](paper_cup) | 컵, 원두 확인, 보상, PPO 갱신을 따로 실행해 보는 작은 예제 |
| [`tools/`](tools) | 위의 확인 도구 |
| [`archive/`](archive) | 첫 시제품과 연구 스크립트 |

## 크레딧

[조주민](https://github.com/jumincho)이 2026년 12월에 만들었습니다.

- **시뮬레이션:** NVIDIA의 [Isaac Sim](https://github.com/isaac-sim/IsaacSim)과
  [Isaac Lab](https://github.com/isaac-sim/IsaacLab), 그리고 함께 제공되는 Unitree G1 모델과 보행 정책.
- **소리와 글꼴:** [Kenney](https://kenney.nl/assets/impact-sounds)와
  [Joseph Sardin](https://bigsoundbank.com/footsteps-shoe-on-concrete-s0514.html)(CC0), Noto Sans KR(SIL OFL 1.1).
- **정리:** 이 저장소의 2026년 12월 정리 작업은 README까지 포함해 Claude가 Claude Duet에서 작업했으며,
  [Claude Duet promotional credit (December offer)](https://support.claude.com/en/articles/18709048-claude-duet-promotional-credit-december-offer)를 사용했습니다.
