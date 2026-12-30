<div align="center">

🇺🇸 **English** | 🇰🇷 [한국어](README.ko.md) | 🇨🇳 [简体中文](README.zh-CN.md) | 🇭🇰 [繁體中文](README.zh-HK.md) | 🇯🇵 [日本語](README.ja.md)

# LabTwin CoffeeBot

<table>
<tr><td align="center"><video src="https://github.com/user-attachments/assets/22e3b859-a02a-4d41-af4e-e974277ccd9c" controls width="100%"></video></td></tr>
<tr><td align="center">Before training on the left, after training on the right. The numbers show how much coffee is left.<br><sub>3 min 20 s, with sound. No player here? <a href="docs/media/before-after.mp4?raw=true">Get the MP4</a>.</sub></td></tr>
</table>

**A real lab rebuilt in simulation, and a humanoid robot that learned to make coffee there and carry it without spilling.**

![Isaac Sim 6.2](https://img.shields.io/badge/Isaac_Sim-6.2-76B900?logo=nvidia&logoColor=white)
![Isaac Lab 3.0](https://img.shields.io/badge/Isaac_Lab-3.0-76B900?logo=nvidia&logoColor=white)
![Robot: Unitree G1](https://img.shields.io/badge/Robot-Unitree_G1-1f6feb)
![Method: PPO](https://img.shields.io/badge/Method-PPO-8957e5)

</div>

## Overview

This project has two halves.

- **The lab:** a real lab was rebuilt as a digital twin, a virtual copy with a door that opens, a chair
  that rolls, people who walk by and a coffee machine with buttons that press.
- **The robot:** inside that lab, a Unitree G1 learned to rinse the machine, check the beans, brew an
  espresso and walk the paper cup to a desk.

Nothing fixes the cup to the hand. Two fingers hold it by friction alone, so a bump or a sudden stop
can cost the coffee. Everything here happens in simulation. No physical robot was used.

| Brew | Grip | Carry | Set down |
| :---: | :---: | :---: | :---: |
| <img src="docs/media/brew.jpg" width="200" alt="Espresso pouring into a paper cup"> | <img src="docs/media/grip.jpg" width="200" alt="The two finger gripper reaching for the cup"> | <img src="docs/media/carry.jpg" width="200" alt="The robot walking past a person with the cup"> | <img src="docs/media/place.jpg" width="200" alt="The gripper lowering the cup onto a desk"> |

```mermaid
flowchart LR
  subgraph S1["1. Build the lab"]
    direction LR
    A["3D scan, photos, video"] --> B["Camera positions and depth"]
    B --> C["The look: Blender and USD"]
    B --> D["The physics: solid shapes and moving parts"]
  end
  subgraph S2["2. Train the robot"]
    direction LR
    E["Train four policies"] --> F["Pick by validation"] --> G["Test on 1,024 scenes"]
  end
  S1 --> S2
```

## Building the lab

The room is built twice in the same coordinates: once for how it looks, and once for what the robot
can touch. A nicer picture never changes where a door swings or a foot slips.

| Coffee corner | Door and passage | Delivery desk |
| :---: | :---: | :---: |
| <img src="docs/media/twin-coffee.jpg" width="270" alt="The robot at the coffee machine in the virtual lab"> | <img src="docs/media/twin-door.jpg" width="270" alt="A person walking through the open door of the virtual lab"> | <img src="docs/media/twin-desk.jpg" width="270" alt="The robot setting the cup down on the virtual desk"> |

|  | Step | What was done | Code |
|---:|---|---|---|
| 1 | **Start from the room** | An existing 3D scan gave the rough shape. 6 photos and 437 video frames of the room added detail. | [scan](archive/research/studio/scan.py) |
| 2 | **Find the cameras** | COLMAP worked out where each picture was taken. The result was then moved onto the room's own coordinates, in metres. | [cameras](archive/research/V3/src/native.py), [align](archive/research/V3/src/align_native.py) |
| 3 | **Estimate depth** | HY-WorldMirror 2.0, Depth Anything 3 and π³X each estimated depth for 424 views. The three were merged and corrected against the points COLMAP had found. | [depth](archive/research/V3/src/pyramid.py), [fuse](archive/research/V3/src/fuse.py) |
| 4 | **Recreate the view** | Hands, cups and other things that moved were masked out. The rest became about 1.87 million 3D Gaussians, small coloured blobs that can be viewed from any angle. | [mask](archive/research/V3/src/mask_native.py), [fit](archive/research/V3/src/prism.py) |
| 5 | **Model the objects** | The furniture, materials, lights, hinged doors and coffee machine were built to scale in Blender as separate objects and exported to USD for Isaac Sim. | [build](archive/research/EditableBlender/build.py), [export](archive/research/EditableBlender/export_usd.py) |
| 6 | **Make it solid** | The room got 183 collision shapes in Isaac Lab, for the floor, the furniture and more. A door swings, a chair rolls, two people walk by, and up to two patches of floor are wet and slippery. | [room](methods/src/lab.py), [floor](methods/src/tiles.py), [movers](methods/src/scenes.py) |
| 7 | **Make the machine work** | Four spring buttons move 13 mm and count as pressed after 6 mm. The machine rinses with 45 mL of water, and brewing stops if fewer than 20 g of beans are left. | [machine](methods/src/dispenser.py), [bean sensor](methods/src/paper_sensor.py) |
| 8 | **Pour the coffee** | The paper cup is a free 14 g object that gains 1 g per mL. A fast model tracks how the coffee sloshes and what goes over the rim. | [coffee](methods/src/wavecup.py) |

### How close is it to the real room?

| Check on data that was held back | Result |
|---|---:|
| Typical depth error | 0.85% |
| Points with depth error under 5% | 92.4% |
| Colour match on 24 views kept out of colour training (PSNR, higher is better) | 21.05 dB |

The depth check compares against points found in the same footage, not a tape measure, so the true
error in metres is unknown. Plain walls and shiny surfaces are the least certain. The scan, the
footage and the finished 3D scene are not in this repository.

[How the lab was built](docs/twin.md) has the full steps, settings and limits.

## Training the robot

Four small policies were trained with PPO, a reinforcement learning method.

| Policy | What it decides |
|---|---|
| Buttons and grip | where to press, how deep, and how wide to open the fingers |
| Carrying | small corrections to walking speed and turning, every 0.2 s |
| Wrist | wrist angles that keep the cup level |
| Placing | when and where to lower the cup and let go |

The rest is not learned here. Walking comes from NVIDIA's pretrained G1 policy, the arm uses inverse
kinematics, and fixed rules set the button order and stop the robot when beans run low.

## Results

Every policy was tested on the same 1,024 simulated scenes, 64 for each of 16 situations.

| Out of 1,024 deliveries | Before training | After training |
|---|---:|---:|
| **Delivered with nothing spilled** | **132 (12.9%)** | **993 (97.0%)** |
| Bumped into something moving | 891 | 20 |
| Fell over | 721 | 16 |
| Dropped the cup | 749 | 13 |
| Spilled coffee | 855 | 30 |

One delivery can fail in several ways, so the failure rows overlap.

- **What "before" means:** only the carrying policy is untrained. With every policy untrained, the
  robot never turns the machine on and delivers 0 cups.
- **What helped:** practising combined situations. Repeating only the familiar ones ended at 829.
- **What is still hard:** a chair rolling out right after the door. That situation succeeds 42 times
  out of 64 and causes 22 of the 31 remaining failures.
- **What did not matter much:** hiding the surroundings from the trained policy still gave 987 on
  this test.

Spills are estimated by a fast liquid model, not measured. The [report](docs/report.pdf) (Korean,
10 pages) covers its limits and the follow-up tests.

## Check the numbers

This needs Python 3.11 or newer and runs on a CPU in a few seconds.

```sh
python -m pip install numpy
python tools/verify.py
```

It rebuilds the 1,024 test conditions, recounts every result and runs three of the trained policies
against saved outputs.

The full simulation cannot be rerun from this repository alone. The lab scan, the NVIDIA robot
assets and the training checkpoints are not included.

## Repository layout

| Folder | What is inside |
|---|---|
| [`docs/`](docs) | the video, still images, the report and [how the lab was built](docs/twin.md) |
| [`experiments/`](experiments) | test conditions, results and learning curves as CSV |
| [`methods/`](methods) | simulation and training code, plus three trained policies |
| [`paper_cup/`](paper_cup) | small standalone examples of the cup, bean check, reward and PPO step |
| [`tools/`](tools) | the check above |
| [`archive/`](archive) | the first prototype and research scripts |

## Credits

Made by [Jumin Cho](https://github.com/jumincho), December 2026.

- **Simulation:** [Isaac Sim](https://github.com/isaac-sim/IsaacSim) and
  [Isaac Lab](https://github.com/isaac-sim/IsaacLab) by NVIDIA, with their Unitree G1 model and
  walking policy.
- **Sound and type:** [Kenney](https://kenney.nl/assets/impact-sounds) and
  [Joseph Sardin](https://bigsoundbank.com/footsteps-shoe-on-concrete-s0514.html) (CC0), Noto Sans KR
  (SIL OFL 1.1).
- **Cleanup:** the December 2026 cleanup of this repository, including these READMEs, was done by
  Claude in Claude Duet, using the
  [Claude Duet promotional credit (December offer)](https://support.claude.com/en/articles/18709048-claude-duet-promotional-credit-december-offer).
