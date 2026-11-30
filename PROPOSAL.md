# 3D Bowling

**CSE423 Computer Graphics | Section 08 | Group 03**

## Group Information & Project Overview

Project Title: 3D Bowling

Technology: Python, OpenGL, GLU and GLUT (course template only)

Member 1: N M Saif Kabir

Member 2: Shabab Hussain Siam

Member 3: Md Morshedul Islam Muhib

### Description

3D Bowling is a single-player arcade game where the player rolls a bowling ball down a three-dimensional lane to knock down ten pins. Before each throw, the player can adjust the ball's starting position, aiming direction and shot power. Each round allows up to two throws. The goal is to knock down as many pins as possible across five rounds.

## Member-wise Work Distribution & Feature Specifications

### Member 1: N M Saif Kabir

#### Feature 1: Ball Positioning and Directional Aiming

Input: A / D to move left or right; Left / Right arrows to adjust the angle.

Before throwing, the player can move the ball along the starting line and rotate its aiming direction. A visible aiming indicator shows the selected direction.

#### Feature 2: Power Control and Ball Rolling

Input: W / S to adjust power; Spacebar to throw.

The selected power determines the ball's initial speed. Once released, the ball moves along the aiming direction and rotates as it travels. Its speed gradually decreases. The player cannot change the shot after release.

#### Feature 3: Collision Detection and Gutters

The game detects ball-to-pin contact using distance checks on the horizontal plane. A pin that is hit becomes a falling pin. If the ball moves outside the lane boundary, it enters the gutter and can no longer knock down pins. The throw ends when the ball stops or exits the lane.

### Member 2: Shabab Hussain Siam

#### Feature 4: 3D Bowling Alley and Object Modelling

The bowling alley will include a lane, gutters, foul line, lane markings, a ball and ten pins arranged in a triangular formation. The environment and objects will be constructed using the geometric primitives, colors and transformations available in the lab template.

#### Feature 5: Multiple Camera Views

Input: C

The player can switch between a behind-the-ball camera and an elevated overview camera. The first view helps the player aim, while the second provides a clear view of the lane and remaining pins.

#### Feature 6: Pin Knockdown Animation

When a pin is hit, it tilts toward the floor through a gradual rotation animation. Fallen pins will no longer be treated as standing targets, and will be cleared before the next throw.

### Member 3: Md Morshedul Islam Muhib

#### Feature 7: Pin Chain Reaction

A falling pin can knock down nearby standing pins within a limited distance in its fall direction. Each pin is counted only once. The system uses simple distance checks and timed animations rather than a full physics engine.

#### Feature 8: Score and Round Management

Each fallen pin adds one point. The player gets up to two throws per round, with the remaining standing pins preserved between throws. A strike clears all ten pins on the first throw; a spare clears the remaining pins on the second. The pins reset after each round, and the game ends after five rounds. Maximum arcade score: 50.

#### Feature 9: HUD, Game Over and Restart

Input: R to restart.

The HUD displays the current score, round, remaining throws and shot power. It also shows strike, spare and gutter messages. After the final round, the game displays the final score and allows the player to restart.

## Implementation

The game will use the supplied 3D Lab Assignment Template. Movement, collision checks, game states and scoring will be implemented using Python logic. Animations will be updated using elapsed time. No additional OpenGL functions, external models or physics engines will be used. The members will integrate their features and test aiming, collisions, pin animations, gutters, scoring and camera switching together.

[Original Google Docs proposal](https://docs.google.com/document/d/1sRLz_S72IatQ2541GeGpesOn1pXVG8Qu88mKb4ARf7w/edit)
