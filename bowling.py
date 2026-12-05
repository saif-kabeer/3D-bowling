from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import time

# Window size (the template uses 1000 x 800)
WINDOW_W = 1000
WINDOW_H = 800

# Camera-related variables
camera_pos = (0, -260, 80)
CAMERA_TARGET_Y = 520     # the camera looks at this point down the lane
fovY = 36  # Field of view: narrower zooms in, so the far pins look bigger

# ---------------------------------------------------------------
# Lane layout. z is up, the lane runs along +y, x is left/right.
# Sizes are scaled from a real lane: 1 inch is about 2.86 units.
# ---------------------------------------------------------------
LANE_HALF_WIDTH = 60      # real lane is 42 in wide
GUTTER_WIDTH = 20
GUTTER_DEPTH = 6          # gutters sit this far below the lane
FOUL_LINE_Y = 0
APPROACH_START_Y = -120   # where the lane drawing starts, behind the foul line
HEAD_PIN_Y = 850          # front pin of the triangle
PIT_Y = 1000              # end of the lane (shortened so it stays inside the far plane)

BALL_RADIUS = 12          # real ball is 8.5 in across
BALL_START_Y = -40        # ball waits here, behind the foul line
BALL_MOVE_STEP = 4        # how far one A/D press moves the ball sideways
AIM_STEP = 1.5            # degrees per arrow key press
MAX_AIM_ANGLE = 15        # the aim can turn at most this far from straight ahead
POWER_STEP = 5            # percent per W/S press
MIN_SPEED = 300           # ball speed at 0% power, units per second
MAX_SPEED = 900           # ball speed at 100% power
FRICTION = 120            # rolling friction slows the ball by this much per second

PIN_RADIUS = 7
PIN_HEIGHT = 43           # real pin is 15 in tall
PIN_SPACING = 34          # real pins are 12 in apart

# A 16 lb ball is about 4.5 times heavier than a 3.5 lb pin, so a hit only
# slows the ball a little and pushes it slightly off its line
PIN_HIT_SPEED_KEEP = 0.85 # fraction of speed the ball keeps after a hit
PIN_HIT_DEFLECT = 0.2     # how strongly a hit pushes the ball sideways
RESET_DELAY = 1.5         # seconds between the end of a throw and the next ball

# ---------------------------------------------------------------
# Shared game state (used by all three team members' features)
# ---------------------------------------------------------------
ball_x = 0.0
ball_y = BALL_START_Y
aim_angle = 0.0           # degrees, 0 = straight down the lane, negative = left
power = 50                # shot power in percent, 0..100
ball_state = "aiming"     # "aiming", "rolling", "gutter" or "done"
ball_speed = 0.0          # units per second
dir_x, dir_y = 0.0, 1.0   # unit direction the ball rolls in, fixed at release
spin_angle = 0.0          # degrees the ball has turned while rolling
ball_drop = 0.0           # how far the ball sits below the lane (GUTTER_DEPTH in a gutter)
done_timer = 0.0          # seconds since the throw ended

# Finger holes, as unit vectors from the ball centre (they make the spin visible)
FINGER_HOLES = [(-0.25, -0.2, 0.95), (0.25, -0.2, 0.95), (0.0, 0.3, 0.95)]
pins = []                 # list of dicts, filled by reset_pins()

# Time of the previous frame, used to measure delta time
last_time = time.perf_counter()
quadric = None            # one quadric reused for every sphere and cylinder


def reset_pins():
    """
    Puts ten standing pins in a triangle: 1, 2, 3, 4 pins per row.
    Rows are PIN_SPACING * sin(60) apart, so every pin is PIN_SPACING from its neighbours.
    """
    global pins
    pins = []
    row_gap = PIN_SPACING * math.sin(math.radians(60))
    for row in range(4):
        for i in range(row + 1):
            x = (i - row / 2) * PIN_SPACING
            y = HEAD_PIN_Y + row * row_gap
            pins.append({
                "x": x,
                "y": y,
                "standing": True,
                "fall_dir": (0.0, 0.0),   # unit vector the pin falls towards
                "fall_angle": 0.0,        # 0 = upright, 90 = flat on the lane
            })


def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    glColor3f(1, 1, 1)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()

    # Set up an orthographic projection that matches window coordinates
    gluOrtho2D(0, WINDOW_W, 0, WINDOW_H)  # left, right, bottom, top

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    # Draw text at (x, y) in screen coordinates
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))

    # Restore original projection and modelview matrices
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


# ---------------------------------------------------------------
# PLACEHOLDER drawing: simple shapes so the physics can be tested.
# Siam replaces these with the full alley and pin models (feature 4).
# ---------------------------------------------------------------
def draw_lane():
    glBegin(GL_QUADS)
    # Lane surface
    glColor3f(0.85, 0.65, 0.4)
    glVertex3f(-LANE_HALF_WIDTH, APPROACH_START_Y, 0)
    glVertex3f(LANE_HALF_WIDTH, APPROACH_START_Y, 0)
    glVertex3f(LANE_HALF_WIDTH, PIT_Y, 0)
    glVertex3f(-LANE_HALF_WIDTH, PIT_Y, 0)

    # Gutters, a little lower than the lane
    glColor3f(0.3, 0.3, 0.35)
    for side in (-1, 1):
        inner = side * LANE_HALF_WIDTH
        outer = side * (LANE_HALF_WIDTH + GUTTER_WIDTH)
        glVertex3f(inner, APPROACH_START_Y, -GUTTER_DEPTH)
        glVertex3f(outer, APPROACH_START_Y, -GUTTER_DEPTH)
        glVertex3f(outer, PIT_Y, -GUTTER_DEPTH)
        glVertex3f(inner, PIT_Y, -GUTTER_DEPTH)

    # Foul line, drawn just above the lane so it is not hidden
    glColor3f(0.8, 0.1, 0.1)
    glVertex3f(-LANE_HALF_WIDTH, FOUL_LINE_Y - 2, 0.5)
    glVertex3f(LANE_HALF_WIDTH, FOUL_LINE_Y - 2, 0.5)
    glVertex3f(LANE_HALF_WIDTH, FOUL_LINE_Y + 2, 0.5)
    glVertex3f(-LANE_HALF_WIDTH, FOUL_LINE_Y + 2, 0.5)
    glEnd()


def draw_pins():
    for pin in pins:
        if not pin["standing"]:
            continue
        glPushMatrix()
        glTranslatef(pin["x"], pin["y"], 0)
        glColor3f(0.95, 0.95, 0.95)
        gluCylinder(quadric, PIN_RADIUS, PIN_RADIUS * 0.6, PIN_HEIGHT * 0.8, 12, 4)
        glTranslatef(0, 0, PIN_HEIGHT * 0.85)
        gluSphere(quadric, PIN_RADIUS * 0.7, 12, 8)
        glPopMatrix()


def aim_direction():
    """
    Unit vector on the lane for the current aim angle.
    The lane runs along +y, so straight ahead is (0, 1):
    x = sin(angle), y = cos(angle).
    """
    a = math.radians(aim_angle)
    return math.sin(a), math.cos(a)


def draw_aim_guide():
    """
    Feature 1: a dotted line from the ball in the aim direction.
    GL_LINES is not in the template, so the line is made of points.
    """
    dx, dy = aim_direction()
    glPointSize(6)
    glColor3f(1, 1, 0.3)
    glBegin(GL_POINTS)
    for i in range(1, 13):
        distance = BALL_RADIUS + i * 25
        glVertex3f(ball_x + dx * distance, ball_y + dy * distance, 1)
    glEnd()


def rotate_point(p, axis, angle_deg):
    """
    Rotates point p around a unit axis through the origin (Rodrigues' formula):
    p' = p cos(t) + (axis x p) sin(t) + axis (axis . p)(1 - cos(t))
    """
    t = math.radians(angle_deg)
    px, py, pz = p
    ax, ay, az = axis
    cross = (ay * pz - az * py, az * px - ax * pz, ax * py - ay * px)
    dot = ax * px + ay * py + az * pz
    c, s = math.cos(t), math.sin(t)
    return (px * c + cross[0] * s + ax * dot * (1 - c),
            py * c + cross[1] * s + ay * dot * (1 - c),
            pz * c + cross[2] * s + az * dot * (1 - c))


def draw_ball():
    glPushMatrix()
    glTranslatef(ball_x, ball_y, BALL_RADIUS - ball_drop)
    glColor3f(0.15, 0.25, 0.8)
    gluSphere(quadric, BALL_RADIUS, 20, 16)

    # Rolling turns the ball around the horizontal axis at right angles to its path:
    # axis = up x direction = (0, 0, 1) x (dir_x, dir_y, 0) = (-dir_y, dir_x, 0)
    axis = (-dir_y, dir_x, 0.0)

    # There is no depth test in the template, so a hole on the far side of the
    # ball would show through. Only draw holes that face the camera.
    cam_x, cam_y, cam_z = camera_pos
    to_cam = (cam_x - ball_x, cam_y - ball_y, cam_z - (BALL_RADIUS - ball_drop))

    glColor3f(0.05, 0.05, 0.1)
    for hole in FINGER_HOLES:
        hx, hy, hz = rotate_point(hole, axis, spin_angle)
        if hx * to_cam[0] + hy * to_cam[1] + hz * to_cam[2] <= 0:
            continue  # facing away from the camera
        glPushMatrix()
        # Sit the hole slightly inside the surface so only a dark dot shows
        glTranslatef(hx * BALL_RADIUS * 0.92, hy * BALL_RADIUS * 0.92, hz * BALL_RADIUS * 0.92)
        gluSphere(quadric, BALL_RADIUS * 0.15, 8, 6)
        glPopMatrix()

    glPopMatrix()


def keyboardListener(key, x, y):
    """
    Handles normal keys: A/D position, W/S power, Space throw, C camera, R restart.
    """
    global ball_x, power, ball_state, ball_speed, dir_x, dir_y
    key = key.lower()  # so the keys still work with Caps Lock on

    # Position, aim and power can only change before the throw
    if ball_state != "aiming":
        return

    # Feature 1: move the ball left (A) or right (D) along the start line
    if key == b'a':
        ball_x -= BALL_MOVE_STEP
    if key == b'd':
        ball_x += BALL_MOVE_STEP

    # Keep the whole ball on the lane: its centre stays one radius inside each edge
    limit = LANE_HALF_WIDTH - BALL_RADIUS
    ball_x = max(-limit, min(limit, ball_x))

    # Feature 2: W raises and S lowers the shot power
    if key == b'w':
        power += POWER_STEP
    if key == b's':
        power -= POWER_STEP
    power = max(0, min(100, power))

    # Feature 2: Space releases the ball. Direction and speed are fixed from now on.
    if key == b' ':
        dir_x, dir_y = aim_direction()
        ball_speed = MIN_SPEED + power / 100 * (MAX_SPEED - MIN_SPEED)
        ball_state = "rolling"


def specialKeyListener(key, x, y):
    """
    Handles arrow keys: Left/Right adjust the aim.
    """
    global aim_angle

    if ball_state != "aiming":
        return

    # Feature 1: turn the aim left or right, within MAX_AIM_ANGLE
    if key == GLUT_KEY_LEFT:
        aim_angle -= AIM_STEP
    if key == GLUT_KEY_RIGHT:
        aim_angle += AIM_STEP
    aim_angle = max(-MAX_AIM_ANGLE, min(MAX_AIM_ANGLE, aim_angle))


def mouseListener(button, state, x, y):
    """
    The game does not use the mouse.
    """
    pass


def setupCamera():
    """
    Configures the camera's projection and view settings.
    """
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    # aspect ratio = window width / height = 1000 / 800 = 1.25
    gluPerspective(fovY, WINDOW_W / WINDOW_H, 0.1, 1500)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    x, y, z = camera_pos
    # z is the up direction, the lane runs along +y
    gluLookAt(x, y, z,
              0, CAMERA_TARGET_Y, 0,
              0, 0, 1)


def reset_ball():
    """Puts the ball back on the start line, ready to aim."""
    global ball_x, ball_y, ball_speed, ball_state, dir_x, dir_y
    global spin_angle, ball_drop, done_timer
    ball_x = 0.0
    ball_y = BALL_START_Y
    ball_speed = 0.0
    dir_x, dir_y = 0.0, 1.0
    spin_angle = 0.0
    ball_drop = 0.0
    done_timer = 0.0
    ball_state = "aiming"


def end_throw():
    """
    Called once when a throw ends. Scoring and rounds (feature 8) go here:
    count pins with standing == False, then decide the next throw or round.
    """
    pass


def check_pin_hits():
    """
    Feature 3: ball-pin collision on the lane plane.
    They touch when the distance between centres is less than the sum of the radii.
    Comparing squared values avoids a square root on every frame.
    """
    global ball_speed, dir_x, dir_y
    touch = BALL_RADIUS + PIN_RADIUS

    for pin in pins:
        if not pin["standing"]:
            continue  # a pin can only be hit once
        dx = pin["x"] - ball_x
        dy = pin["y"] - ball_y
        dist_sq = dx * dx + dy * dy
        if dist_sq >= touch * touch:
            continue

        # Unit vector from the ball to the pin: the pin is pushed this way
        dist = math.sqrt(dist_sq)
        if dist == 0:
            nx, ny = dir_x, dir_y
        else:
            nx, ny = dx / dist, dy / dist

        pin["standing"] = False
        pin["fall_dir"] = (nx, ny)

        # The ball loses some speed and bends away from the pin it hit
        ball_speed *= PIN_HIT_SPEED_KEEP
        dir_x -= nx * PIN_HIT_DEFLECT
        dir_y -= ny * PIN_HIT_DEFLECT
        length = math.sqrt(dir_x * dir_x + dir_y * dir_y)
        dir_x, dir_y = dir_x / length, dir_y / length


def update(dt):
    """
    Moves everything forward by dt seconds. Game logic goes here, drawing does not.
    """
    global ball_x, ball_y, ball_speed, ball_state, spin_angle
    global dir_x, dir_y, ball_drop, done_timer

    if ball_state in ("rolling", "gutter"):
        # Rolling friction: a constant slow-down (deceleration), never below zero
        ball_speed = max(0.0, ball_speed - FRICTION * dt)

        # distance = speed * time, split along the direction vector
        ball_x += dir_x * ball_speed * dt
        ball_y += dir_y * ball_speed * dt

        # Rolling without slipping: v = w * r, so the angle turned is distance / r (radians)
        spin_angle += math.degrees(ball_speed * dt / BALL_RADIUS)

        # Feature 3: once the ball's centre passes the lane edge it drops into
        # the gutter, which guides it straight to the pit past the pins
        if ball_state == "rolling" and abs(ball_x) > LANE_HALF_WIDTH:
            ball_state = "gutter"
            side = 1 if ball_x > 0 else -1
            ball_x = side * (LANE_HALF_WIDTH + GUTTER_WIDTH / 2)
            ball_drop = GUTTER_DEPTH
            dir_x, dir_y = 0.0, 1.0

        if ball_state == "rolling":
            check_pin_hits()

        # The throw is over when the ball stops or falls into the pit
        if ball_speed == 0 or ball_y > PIT_Y:
            ball_state = "done"
            end_throw()

    elif ball_state == "done":
        # Short pause so the player sees the result, then the next ball
        done_timer += dt
        if done_timer >= RESET_DELAY:
            reset_ball()


def idle():
    """
    Runs continuously: measures the time since the last frame, updates the game,
    then asks GLUT to redraw.
    """
    global last_time
    now = time.perf_counter()
    dt = now - last_time
    last_time = now

    # A long pause (e.g. dragging the window) must not make objects jump
    if dt > 0.05:
        dt = 0.05

    update(dt)
    glutPostRedisplay()


def showScreen():
    """
    Display function: clears the screen, sets the camera and draws the scene.
    """
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    glViewport(0, 0, WINDOW_W, WINDOW_H)

    setupCamera()

    draw_lane()
    if ball_state == "aiming":
        draw_aim_guide()
    draw_pins()
    draw_ball()

    draw_text(10, 770, "3D Bowling")
    draw_text(10, 740, f"Power: {power}%")

    glutSwapBuffers()


def main():
    global quadric
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)  # Double buffering, RGB color, depth test
    glutInitWindowSize(WINDOW_W, WINDOW_H)
    glutInitWindowPosition(0, 0)
    glutCreateWindow(b"3D Bowling")

    quadric = gluNewQuadric()  # needs the window (OpenGL context) to exist first
    reset_pins()

    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)

    glutMainLoop()


if __name__ == "__main__":
    main()
