# Project Proposal: 3D Bowling

Group : 3

Members :

N M Saif Kabir

Shabab Hussain Siam

Md Morshedul Islam Muhib

## Abstract

This is a single-player 3D arcade bowling game where the player aims and rolls a ball down a lane to knock down ten pins. The player can adjust the starting position, aiming direction and shot power. Each round allows up to two throws. The goal is to knock down as many pins as possible over five rounds. The game will be developed in Python using only the OpenGL functions provided in the 3D Lab Assignment Template.

## Feature Details

### Feature 1: Ball positioning and directional aiming

The player can move the ball left or right along the starting line using A and D. The left and right arrow keys adjust the aiming angle. A visible aiming indicator shows the direction in which the ball will travel.

### Feature 2: Power control and ball rolling

Pressing W or S increases or decreases shot power. Pressing Space releases the ball, which moves along the selected direction at a speed determined by the power. The ball rotates while travelling and gradually slows down. The player cannot change its direction after release.

### Feature 3: Collision detection and gutters

Ball-to-pin collisions are detected using distance checks on the horizontal plane. A hit pin begins falling. If the ball crosses the lane boundary, it enters the gutter and can no longer hit pins. A throw ends when the ball stops or leaves the lane.

### Feature 4: 3D bowling alley and object modelling

The game will render a bowling lane, side gutters, foul line, lane markings, a bowling ball and ten pins arranged in a triangular formation. All objects will be constructed using simple geometric primitives, colors and transformations available in the lab template.

### Feature 5: Multiple camera views

Pressing C switches between a behind-the-ball view and an elevated overview. The first camera helps the player aim along the lane, while the second gives a clear view of the lane and remaining pins.

### Feature 6: Pin knockdown animation

When a pin is hit, it gradually rotates toward the floor to show a falling animation. Fallen pins are no longer standing targets and are cleared before the next throw.

### Feature 7: Pin chain reaction

A falling pin can knock down nearby standing pins within a limited distance in its fall direction. Each pin can be knocked down only once per round. The chain reaction uses distance checks and timed animations instead of a full physics engine.

### Feature 8: Score and round management

Each fallen pin adds one point. The player gets up to two throws per round, keeping the remaining standing pins for the second throw. Knocking down all ten pins on the first throw is a strike, while clearing the remaining pins on the second is a spare. The pins reset after each round. The game ends after five rounds with a maximum arcade score of 50.

### Feature 9: HUD, game over and restart

The display shows the current score, round, remaining throws and selected shot power. Strike, spare and gutter messages appear when relevant. After the final round, the game displays the final score. Pressing R resets the game.

## Controls at a glance

| Feature | Key |
| --- | --- |
| 1 | A, D; Left / Right arrows |
| 2 | W, S; Space |
| 3 | N/A |
| 4 | N/A |
| 5 | C |
| 6 | N/A |
| 7 | N/A |
| 8 | N/A |
| 9 | R |

## Work Distribution

| Member | Features |
| --- | --- |
| N M Saif Kabir | 1, 2, 3 |
| Shabab Hussain Siam | 4, 5, 6 |
| Md Morshedul Islam Muhib | 7, 8, 9 |

[Original Google Docs proposal](https://docs.google.com/document/d/1sRLz_S72IatQ2541GeGpesOn1pXVG8Qu88mKb4ARf7w/edit)
