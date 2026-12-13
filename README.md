# 3D Bowling

A single-player arcade bowling game for **CSE423: Computer Graphics**, BRAC University, Fall 2026, Section 08, Group 03.

## Overview

Aim, adjust shot power, and roll a bowling ball down a 3D lane to knock down ten pins. Each of the five rounds allows up to two throws. The maximum arcade score is 50.

## Project status

In development. Ball positioning, aiming, power, rolling, gutters and ball-pin hits work. The alley models, cameras, pin falling animation, chain reaction, scoring and HUD are still to come. Lane, pin and ball drawings are placeholders until the alley models are added.

## Running the game

```
python bowling.py
```

The course's bundled `OpenGL` package must be importable (for example, on `PYTHONPATH`).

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
| Q / E | Hook spin left / right |
| Spacebar | Start the power meter; press again to throw |
| C | Switch camera |
| R | Restart game |

## Coordinates and sizes

- z is up, the lane runs along +y and x is left/right.
- The foul line is at y = 0, the head pin at y = 850 and the pit at y = 1000.
- Sizes are scaled from a real lane (about 2.86 units per inch): lane half-width 60, ball radius 12, pin spacing 34. The lane is shorter than a real one so it fits inside the camera's far plane.

## Technology

- Python
- PyOpenGL (OpenGL, GLU and GLUT)
- Course-provided 3D Lab Assignment Template

Only OpenGL functions included in the course template may be used. The project will use simple geometry, transformations, time-based animation and distance-based collision checks rather than an external physics engine.

## Project documentation

- [Project proposal](PROPOSAL.md)
- [Original Google Docs proposal](https://docs.google.com/document/d/1sRLz_S72IatQ2541GeGpesOn1pXVG8Qu88mKb4ARf7w/edit) (subject to Google Drive permissions)
