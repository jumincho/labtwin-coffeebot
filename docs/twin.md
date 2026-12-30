# How the lab was built

🇺🇸 **English** | 🇰🇷 [한국어](twin.ko.md)

This page explains how a real lab became the virtual room that the robot trains in. The
[front page](../README.md#building-the-lab) has the short version.

## The idea: one room, two layers

The look and the physics share the same coordinates but are separate models.

| Layer | What it is for | What it is made of |
|---|---|---|
| Look | pictures, video, comparison with the real footage | 3D Gaussians fitted to the footage, and an editable Blender model exported to USD |
| Physics | everything the robot can touch | invisible collision shapes, friction, joints and moving objects in Isaac Lab |

The controller reads joint angles, object positions and the state of the cup. It does not look at
camera images, so a better picture does not by itself make the robot better. That link was not tested.

The room is about 8.0 m wide, 11.6 m long and 2.68 m high. These sizes are estimates from the scan and
the footage. X runs from the door side to the windows, Y runs towards the coffee machine and Z is up.

## 1. From footage to camera positions

- **Starting shape:** an existing textured 3D scan, converted to a USD stage in metres
  ([scan.py](../archive/research/studio/scan.py)).
- **Detail:** 6 photos of the room and 437 frames picked from a video of the coffee task.
- **Camera positions:** COLMAP matched features between the pictures and solved where each one was
  taken. Photos and video each got their own lens model. 5 more frames were left out and only located
  afterwards, so that they could serve as a test
  ([native.py](../archive/research/V3/src/native.py), [localize.py](../archive/research/V3/src/localize.py)).
- **Room coordinates:** a rotation, a shift and one scale factor moved the COLMAP result onto the room.
  RANSAC ignored cameras that did not fit
  ([align_native.py](../archive/research/V3/src/align_native.py)).

## 2. Depth

Three networks estimated depth for the same 424 views: HY-WorldMirror 2.0, Depth Anything 3 Large and
π³X ([pyramid.py](../archive/research/V3/src/pyramid.py)).

They do not agree everywhere, so [fuse.py](../archive/research/V3/src/fuse.py) merges them. It gives less
weight to a prediction that is far from the middle one, then applies a smooth local correction based on
COLMAP points. 70% of the points were used for the correction and the other 30% only for checking.

| Check on the held back points | Median error | 90th percentile | Points under 5% |
|---|---:|---:|---:|
| After merging | 1.44% | 5.11% | 89.5% |
| After local correction | 0.85% | 4.06% | 92.4% |

Each number is the median over the 424 views.

## 3. The look

**Fitted to the footage.** DINOv2 and SAM 2.1 found things that moved, such as hands, sleeves and cups,
so they could be left out ([segment.py](../archive/research/V3/src/segment.py),
[mask_native.py](../archive/research/V3/src/mask_native.py)). gsplat then fitted about 1.87 million 3D
Gaussians to the rest ([prism.py](../archive/research/V3/src/prism.py)).

24 views were kept out of colour training to test the result. PSNR measures how close the colours are,
and higher is better.

| Views kept out of colour training | Count | First fit | With nearby colours blended in |
|---|---:|---:|---:|
| Used for camera positions | 19 | 20.85 dB | 21.23 dB |
| Not used for camera positions either | 5 | 20.48 dB | 20.36 dB |
| All | 24 | 20.77 dB | 21.05 dB |

Blending helped on average but not on the 5 fully unseen frames, so one good view does not promise the
same quality everywhere.

**Built by hand in Blender.** [build.py](../archive/research/EditableBlender/build.py) creates the room in
Blender 4.5 at real scale. Furniture, chairs, both door leaves, the machine, its four buttons and the cup
are separate objects with their own pivot points. The script also sets materials, ceiling lights and
daylight, and places cameras at the solved photo positions.
[export_usd.py](../archive/research/EditableBlender/export_usd.py) writes the USD file, and
[check_usd.py](../archive/research/EditableBlender/check_usd.py) checks that object positions match to
within 0.01 mm of the Blender file. This model is the one in the renders and the video.

| Coffee corner | Door and passage | Delivery desk |
| :---: | :---: | :---: |
| <img src="media/twin-coffee.jpg" width="270" alt="The robot at the coffee machine in the virtual lab"> | <img src="media/twin-door.jpg" width="270" alt="A person walking through the open door of the virtual lab"> | <img src="media/twin-desk.jpg" width="270" alt="The robot setting the cup down on the virtual desk"> |

These three pictures are Isaac Sim renders that replay recorded physics. The video uses the same kind of
recording, rendered in Blender Cycles.

## 4. The physics

The simulation runs at 200 Hz and the controller at 50 Hz ([lab.py](../methods/src/lab.py)).

| Part | How it behaves | Code |
|---|---|---|
| Room | 183 collision shapes for the floor, furniture and more | [lab.py](../methods/src/lab.py) |
| Door | one leaf, 0.86 m by 2.03 m, swings open to about 88° and closes again | [scenes.py](../methods/src/scenes.py) |
| Chair | rolls backwards into the passage, then returns | [scenes.py](../methods/src/scenes.py) |
| People | two walkers who can stop or turn back. They follow a path chosen in advance and never make way for the robot | [scenes.py](../methods/src/scenes.py) |
| Floor | six 0.72 m tiles in the passage. Up to two can be wet, with a static friction of 0.10 or 0.16 instead of 0.95 | [tiles.py](../methods/src/tiles.py) |

In the physics the walkers are simple capsules. The people in the pictures were added for rendering. The
door, the chair and the walkers push the robot, but the robot cannot push them.

## 5. The coffee machine

The machine only reacts to what the simulation measures. Being near a button is not enough
([dispenser.py](../methods/src/dispenser.py)).

1. **Power:** each of the four buttons sits on a spring, travels up to 13 mm and counts as pressed after
   6 mm.
2. **Rinse:** the machine pours 45 mL of water, which has to land in a separate cup.
3. **Beans:** the robot slides the hopper cover open. Nine simulated range beams on a finger measure how
   high the beans are ([paper_sensor.py](../methods/src/paper_sensor.py)).
4. **Stop or go:** an espresso needs 18 g and 2 g is kept in reserve, so below 20 g the robot stops.
5. **Brew:** with a clean cup in place, the robot presses double, aroma and espresso, in that order.

The order of these steps is a fixed rule. The learned part is where and how deep to press.

## 6. The cup and the coffee

The paper cup is 82 mm tall, weighs 14 g empty and is attached to nothing. Each mL of coffee adds 1 g.

Coffee is not simulated drop by drop during training, because that would be too slow. A fast model turns
the cup's acceleration and tilt into a sloshing surface, and adds up what passes 24 points around the rim
([wavecup.py](../methods/src/wavecup.py)). A slower particle simulation later checked the test runs. Of the
993 runs counted as spill free, 3 spilled in all three particle settings, so the fast model can miss some
spills during hard shaking.

## What is not known

- Depth was compared with points from the same footage, not with a tape measure. The error in
  centimetres is unknown.
- Plain walls and shiny surfaces gave few points and are the least certain.
- Paper getting soft or crushed, bean grinding and real brewing pressure are not modelled.
- The result was never tried on a physical robot.

## What is not in this repository

The scan, the photos and video of the room, the fitted Gaussians, the finished Blender and USD scenes and
the NVIDIA assets are not included, so these scripts show the method but cannot be rerun from here. The
depth, PSNR and Gaussian figures come from the project's own records. Their raw result files are not
included either.
