# 3D Bowling

A single-player arcade bowling game for **CSE423: Computer Graphics**, BRAC University, Fall 2026, Section 08, Group 03.

## Overview

Aim, adjust shot power, and roll a bowling ball down a 3D lane to knock down ten pins. Each of the five rounds allows up to two throws. The maximum arcade score is 50.

## Project status

All nine planned features are playable: ball positioning and aiming, power and rolling, collisions and gutters, the 3D alley and models, two camera views, pin knockdown animation, chain reaction, scoring and rounds, and the HUD with game over and restart.

On top of the plan, the game now has:

- **Moving pins.** Hit pins slide, tip over at a speed set by how hard they were hit, bump into other pins and the walls, and drop into the gutters and pit. The chain reaction comes from these pin-to-pin hits.
- **Hook spin.** Q/E add side spin; the ball runs straight on the front of the lane, then curves near the pins. A marker shows where it will arrive.
- **Wobbling pins.** A light touch rocks a pin without knocking it down.
- **Pinsetter.** After each throw the standing pins lift, a bar sweeps the knocked pins into the pit, and the pins (or a fresh rack) lower back down.
- **Optional timed power meter.** Press M to switch it on: Space starts the meter, power swings from 0 to 100% and back, and a second Space throws at the power showing.

A throw is scored once every pin has stopped moving.

## Running the game

The course's bundled `OpenGL` folder must be importable. If it sits in the folder above this project, run from this folder:

```powershell
$env:PYTHONPATH = ".."; python bowling.py
```

## Screenshots

The five camera views (top: Overview, Behind ball, Side; bottom: Pin deck, From the pit), as the ball reaches the pins:

![Camera views at impact](screenshots/cameras-impact.png)

The same views a moment later, as the pins scatter:

![Camera views during the pin scatter](screenshots/cameras-scatter.png)

## Team and planned features

| Team member | Features |
| --- | --- |
| N M Saif Kabir | Ball positioning and aiming; power control and rolling; collision detection and gutters |
| Shabab Hussain Siam | 3D alley and object modelling; multiple camera views; pin knockdown animation |
| Md Morshedul Islam Muhib | Pin chain reaction; score and round management; HUD, game over and restart |

## Controls

| Key | Action |
| --- | --- |
| A / D | Move ball left / right |
| Left / Right arrows | Adjust aiming direction (up to 4 degrees) |
| W / S | Raise / lower shot power |
| Q / E | Hook spin left / right |
| Spacebar | Throw ball (with the timed meter on: start the meter, then throw) |
| M | Timed power meter on / off |
| C | Cycle camera: Behind ball (start), Side, Pin deck, From the pit, Overview |
| R | Restart game |

## Coordinates and sizes

- z is up, the lane runs along +y and x is left/right.
- The foul line is at y = 0, the head pin at y = 850 and the pit at y = 1000.
- Sizes are scaled from a real lane (about 2.86 units per inch): lane half-width 60, ball radius 12, pin spacing 34. The lane is shorter than a real one so it fits inside the camera's far plane.
- Physics tuning values (ball and pin weights, friction, hook strength, wobble, pinsetter timing) are named constants at the top of `bowling.py`.

## Technology

- Python
- PyOpenGL (OpenGL, GLU and GLUT)
- Course-provided 3D Lab Assignment Template

Only OpenGL functions included in the course template may be used. The game uses simple geometry, transformations, time-based animation and distance-based collision checks rather than an external physics engine.

## Project documentation

- [Project proposal](PROPOSAL.md)
- [Original Google Docs proposal](https://docs.google.com/document/d/1sRLz_S72IatQ2541GeGpesOn1pXVG8Qu88mKb4ARf7w/edit) (subject to Google Drive permissions)
