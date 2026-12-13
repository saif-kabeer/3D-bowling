"""
CSE423 Group Project — 3D Arcade Bowling
Muhib's additions (Features 7, 8, 9) integrated into the team bowling.py.

Sections added by Muhib are marked:  # >>> MUHIB Feature X <<<
"""

from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import random
import time

# Window size (the template uses 1000 x 800)
WINDOW_W = 1000
WINDOW_H = 800

# Camera-related variables
camera_pos = (0, -260, 80)
CAMERA_TARGET_Y = 520     # the camera looks at this point down the lane
fovY = 36  # Field of view: narrower zooms in, so the far pins look bigger

# Camera views, cycled with C. The game opens in the behind-the-ball view.
CAMERA_NAMES = ["Overview", "Behind ball", "Side", "Pin deck", "From the pit"]
camera_mode = 1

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
AIM_STEP = 0.5            # degrees per arrow key press
# Beyond about 4 degrees the ball leaves the lane before the pins
# (tan(4) * 890 = 62 > LANE_HALF_WIDTH), so wider aims could only gutter
MAX_AIM_ANGLE = 4
POWER_STEP = 5            # percent per W/S press
POWER_METER_PERIOD = 1.2  # seconds for the timed power meter to go 0 -> 100 -> 0
HOOK_STEP = 20            # percent per Q/E press
HOOK_START_Y = 470        # the ball skids straight on the oiled front of the lane, then hooks
HOOK_ACCEL = 300          # sideways acceleration at 100% hook, units per second squared
MIN_SPEED = 480           # ball speed at 0% power: just enough to reach the pins against friction
MAX_SPEED = 900           # ball speed at 100% power
FRICTION = 120            # rolling friction slows the ball by this much per second

PIN_RADIUS = 7
PIN_HEIGHT = 43           # real pin is 15 in tall
PIN_SPACING = 34          # real pins are 12 in apart

# Pin physics. A 16 lb ball is about 4.5 times heavier than a 3.5 lb pin, so a
# hit sends the pin flying and only slows the ball a little.
BALL_MASS = 4.5
PIN_MASS = 1.0
BALL_PIN_BOUNCE = 0.6     # restitution: 1 = perfectly bouncy, 0 = no bounce
PIN_PIN_BOUNCE = 0.5
PIN_SLIDE_FRICTION = 300  # slow-down of an upright or tipping pin, units per second squared
PIN_LYING_FRICTION = 650  # a pin lying on its side drags harder
TIP_PER_SPEED = 0.45      # tipping speed (degrees per second) per unit/s of pin speed
MIN_TIP_SPEED = 90        # slowest tipping speed of a knocked pin, degrees per second
FALL_SCATTER = 10         # a knocked pin falls up to this many degrees off its push direction
YAW_PER_IMPULSE = 0.5     # spin on the lane (degrees per second) per unit of hit impulse
MAX_YAW_SPEED = 540       # fastest a lying pin turns, degrees per second
YAW_FRICTION = 600        # slows a turning pin, degrees per second squared
WOBBLE_SPEED = 60        # a pin pushed slower than this only wobbles and stays up
WOBBLE_MAX = 10           # biggest wobble, degrees
WOBBLE_TIME = 0.8         # seconds for a wobble to die away
TIP_GRAVITY = 700         # gravity speeds up the fall as the pin leans, degrees per second squared
PIN_REACH = PIN_HEIGHT * 0.85   # distance from the base to the centre of the head
SIDE_WALL_X = LANE_HALF_WIDTH + GUTTER_WIDTH   # side walls of the pin deck
PIT_START_Y = PIT_Y - 20  # the pit floor starts here (see draw_lane)
BACK_WALL_Y = PIT_Y + 35  # back wall of the pit
PHYSICS_STEP = 1 / 240    # small fixed steps, so fast objects cannot pass through each other
SETTLE_TIMEOUT = 3.0      # longest wait for the pins to stop before the throw is scored
# Pinsetter: after a throw is scored it lifts the standing pins, sweeps the
# knocked ones into the pit, then lowers the pins (or a fresh rack) back down
SWEEP_HOLD = 0.4          # seconds to look at the result first
LIFT_TIME = 0.3           # standing pins rise while the sweep bar comes down
SWEEP_TIME = 0.5          # the bar pushes the knocked pins into the pit
LOWER_TIME = 0.35         # pins come back down onto the deck
LIFT_HEIGHT = 60          # how high the standing pins are lifted
SWEEP_START_Y = HEAD_PIN_Y - 50
BAR_HIGH_Z = 70           # height of the bar when it is out of the way
RESET_DELAY = SWEEP_HOLD + LIFT_TIME + SWEEP_TIME + LOWER_TIME   # 1.55 s to the next ball

# ---------------------------------------------------------------
# Shared game state (used by all three team members' features)
# ---------------------------------------------------------------
ball_x = 0.0
ball_y = BALL_START_Y
aim_angle = 0.0           # degrees, 0 = straight down the lane, negative = left
power = 50                # shot power in percent, 0..100
hook = 0                  # side spin in percent, -100 (curves left) .. 100 (curves right)
meter_active = False      # the power meter is swinging, waiting for the release
meter_time = 0.0          # seconds since the meter started
meter_mode = False        # M: Space starts a timed meter instead of using the W/S power
ball_state = "aiming"     # "aiming", "rolling", "gutter" or "done"
ball_speed = 0.0          # units per second
dir_x, dir_y = 0.0, 1.0   # unit direction the ball rolls in, fixed at release
spin_angle = 0.0          # degrees the ball has turned while rolling
ball_drop = 0.0           # how far the ball sits below the lane (GUTTER_DEPTH in a gutter)
done_timer = 0.0          # seconds since the throw was scored
went_gutter = False       # the ball dropped into a gutter during this throw
throw_scored = False      # end_throw() has run for this throw
settle_timer = 0.0        # seconds spent waiting for the pins to stop
bar_visible = False       # pinsetter sweep bar
bar_y = SWEEP_START_Y
bar_z = BAR_HIGH_Z
rack_swapped = False      # knocked pins are gone (and a fresh rack set) this reset

# Finger holes, as unit vectors from the ball centre (they make the spin visible)
FINGER_HOLES = [(-0.25, -0.2, 0.95), (0.25, -0.2, 0.95), (0.0, 0.3, 0.95)]
pins = []                 # list of dicts, filled by reset_pins()

# Time of the previous frame, used to measure delta time
last_time = time.perf_counter()
quadric = None            # one quadric reused for every sphere and cylinder

# >>> MUHIB Feature 8/9: scoring, rounds, HUD, game over
score = 0
round_num = 1
max_rounds = 5
throws_remaining = 2
message = ""
message_timer = 0.0
game_over = False
pins_standing_at_throw_start = 10   # how many pins were standing when this throw began
next_round_pending = False          # round is over; start the next one when the ball resets
# <<< MUHIB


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
                "x": x,                   # base of the pin; it moves once the pin is hit
                "y": y,
                "home_x": x,              # pin spot painted on the deck
                "home_y": y,
                "standing": True,         # False once the pin has been knocked
                "fall_dir": (0.0, 0.0),   # unit vector the pin falls towards
                "fall_angle": 0.0,        # 0 = upright, 90 = flat on the lane
                "tip_speed": 0.0,         # degrees per second the pin is tipping at
                "vx": 0.0,                # sliding velocity on the lane
                "vy": 0.0,
                "drop": 0.0,              # how far below the lane the pin sits
                "drop_target": 0.0,       # GUTTER_DEPTH once it slides into a gutter or the pit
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
# SIAM Feature 4: alley and object modelling.
# ---------------------------------------------------------------
def draw_lane():
    """Feature 4: wooden boards, recessed gutters, markings and rear pit."""
    def surface(x1, x2, y1, y2, z, color):
        glColor3f(*color)
        glBegin(GL_QUADS)
        glVertex3f(x1, y1, z)
        glVertex3f(x2, y1, z)
        glVertex3f(x2, y2, z)
        glVertex3f(x1, y2, z)
        glEnd()

    edge = LANE_HALF_WIDTH + GUTTER_WIDTH
    # Rear pit and backdrop are drawn first.
    surface(-edge, edge, PIT_Y - 20, PIT_Y + 35, -GUTTER_DEPTH,
            (0.13, 0.15, 0.19))
    glColor3f(0.22, 0.25, 0.31)
    glBegin(GL_QUADS)
    glVertex3f(-edge, PIT_Y + 35, -GUTTER_DEPTH)
    glVertex3f(edge, PIT_Y + 35, -GUTTER_DEPTH)
    glVertex3f(edge, PIT_Y + 35, 50)
    glVertex3f(-edge, PIT_Y + 35, 50)
    glEnd()

    # Sloped gutter walls and recessed floors.
    for side in (-1, 1):
        inner = side * LANE_HALF_WIDTH
        outer = side * edge
        floor1, floor2 = inner + side * 4, outer - side * 4
        surface(min(floor1, floor2), max(floor1, floor2), APPROACH_START_Y,
                PIT_Y, -GUTTER_DEPTH, (0.19, 0.22, 0.27))
        for top, bottom in ((inner, floor1), (outer, floor2)):
            glColor3f(0.33, 0.36, 0.41)
            glBegin(GL_QUADS)
            glVertex3f(top, APPROACH_START_Y, 0)
            glVertex3f(bottom, APPROACH_START_Y, -GUTTER_DEPTH)
            glVertex3f(bottom, PIT_Y, -GUTTER_DEPTH)
            glVertex3f(top, PIT_Y, 0)
            glEnd()
        surface(min(outer, outer + side * 5), max(outer, outer + side * 5),
                APPROACH_START_Y, PIT_Y, 0, (0.42, 0.29, 0.17))

    # Wood planks and staggered joints.
    width = 2 * LANE_HALF_WIDTH / 20
    for i in range(20):
        left = -LANE_HALF_WIDTH + i * width
        shade = (i % 3) * 0.035
        surface(left, left + width, APPROACH_START_Y, PIT_Y, 0,
                (0.82 + shade, 0.61 + shade, 0.36 + shade))
        surface(left, left + 0.20, APPROACH_START_Y, PIT_Y, 0.15,
                (0.58, 0.39, 0.22))
        for y in range(-90 + (i % 3) * 35, PIT_Y, 145):
            surface(left, left + width, y, min(y + 0.65, PIT_Y), 0.18,
                    (0.65, 0.46, 0.26))

    surface(-LANE_HALF_WIDTH, LANE_HALF_WIDTH, FOUL_LINE_Y - 2,
            FOUL_LINE_Y + 2, 0.5, (0.32, 0.12, 0.09))
    glColor3f(0.32, 0.19, 0.10)
    glBegin(GL_QUADS)
    for i in range(-3, 4):
        x, y = i * 12, 190 - abs(i) * 15
        glVertex3f(x, y + 7, 0.5)
        glVertex3f(x + 2.5, y, 0.5)
        glVertex3f(x, y - 5, 0.5)
        glVertex3f(x - 2.5, y, 0.5)
    glEnd()

    glColor3f(0.38, 0.22, 0.13)
    glPointSize(3)
    glBegin(GL_POINTS)
    for i in range(-3, 4):
        glVertex3f(i * 12, -75, 0.5)
    for pin in pins:
        glVertex3f(pin["home_x"], pin["home_y"], 0.5)
    glEnd()


def pin_profile():
    """Each ring gives its height, radius and the color up to the next ring."""
    white = (0.96, 0.95, 0.91)
    red = (0.76, 0.08, 0.12)
    return (
        (0.00, 0.57, white),
        (0.07, 0.66, white),
        (0.22, 0.96, white),
        (0.34, 1.00, white),
        (0.47, 0.82, white),
        (0.60, 0.48, white),
        (0.65, 0.43, red),
        (0.695, 0.46, white),
        (0.735, 0.49, red),
        (0.78, 0.49, white),
        (0.87, 0.64, white),
    )


def pin_lift(angle):
    """Raise the lowest edge of the tilted model to the floor (angle in radians)."""
    # As it tips, the contact point moves from the narrow base to the belly.
    height = PIN_HEIGHT * math.cos(angle)
    radius = PIN_RADIUS * math.sin(angle)
    return max(r * radius - z * height for z, r, _ in pin_profile())


def draw_pin_model(pin):
    """Feature 4: pin body, tapered neck, two red bands and rounded head."""
    glPushMatrix()
    if pin["standing"]:
        # A wobbling pin rocks back and forth along the direction it was nudged
        angle = wobble_angle(pin)
        fx, fy = pin.get("wobble_dir", (0.0, 0.0))
        if angle < 0:
            angle, fx, fy = -angle, -fx, -fy
    else:
        angle = pin["fall_angle"]
        fx, fy = pin["fall_dir"]
    glTranslatef(pin["x"], pin["y"],
                 pin_lift(math.radians(angle)) - pin.get("drop", 0.0)
                 + pin.get("lift", 0.0))
    if angle > 0 and (fx != 0 or fy != 0):
        glRotatef(angle, -fy, fx, 0)

    profile = pin_profile()
    for (z, r1, color), (top, r2, _) in zip(profile, profile[1:]):
        glPushMatrix()
        glTranslatef(0, 0, z * PIN_HEIGHT)
        glColor3f(*color)
        gluCylinder(quadric, r1 * PIN_RADIUS, r2 * PIN_RADIUS,
                    (top - z) * PIN_HEIGHT, 16, 3)
        glPopMatrix()

    glTranslatef(0, 0, PIN_HEIGHT - PIN_RADIUS * 0.75)
    glColor3f(*profile[-1][2])
    gluSphere(quadric, PIN_RADIUS * 0.75, 16, 12)
    glPopMatrix()


def draw_pins(behind_ball=True):
    """Features 4-6: draw pins on one side of the ball in camera depth order.

    The existing display function draws pins then ball. Its first call draws
    distant pins; draw_ball completes the foreground pass after its own model.
    """
    ball_depth = view_depth(ball_x, ball_y, BALL_RADIUS - ball_drop)
    objects = []
    for pin in pins:
        if pin.get("cleared", False):
            continue
        if ball_state == "aiming" and not pin["standing"]:
            continue
        angle = math.radians(pin["fall_angle"] if not pin["standing"] else 0.0)
        fx, fy = pin["fall_dir"]
        half = PIN_HEIGHT / 2
        x = pin["x"] + fx * half * math.sin(angle)
        y = pin["y"] + fy * half * math.sin(angle)
        z = (half * math.cos(angle) + pin_lift(angle) - pin.get("drop", 0.0)
             + pin.get("lift", 0.0))
        depth = view_depth(x, y, z)
        if (depth >= ball_depth) == behind_ball:
            objects.append((depth, pin))
    # The sweep bar is sorted with the pins so it hides the right ones
    if bar_visible:
        depth = view_depth(0, bar_y, bar_z + 9)
        if (depth >= ball_depth) == behind_ball:
            objects.append((depth, None))
    for _, pin in sorted(objects, key=lambda item: item[0], reverse=True):
        if pin is None:
            draw_sweep_bar()
        else:
            draw_pin_model(pin)


def draw_sweep_bar():
    """Feature 6: the pinsetter's sweep bar, a long box across the pin deck."""
    glPushMatrix()
    glTranslatef(0, bar_y, bar_z + 9)
    glScalef(2 * SIDE_WALL_X, 4, 18)
    glColor3f(0.30, 0.32, 0.36)
    glutSolidCube(1)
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

    # Feature 2: with hook, a marker shows where the ball will reach the pins
    if hook != 0:
        x, y = predict_ball_path()
        glColor3f(1, 1, 0.3)
        glBegin(GL_QUADS)
        glVertex3f(x, y + 7, 1)
        glVertex3f(x + 5, y, 1)
        glVertex3f(x, y - 7, 1)
        glVertex3f(x - 5, y, 1)
        glEnd()


def hook_turn(speed, y, h):
    """
    Feature 2: how far (radians) the hook turns the ball's direction in h seconds.
    Sideways acceleration a bends the path with turn rate a / speed, so a slow
    ball hooks more. Turning keeps the speed the same.
    """
    if y < HOOK_START_Y or speed <= 0:
        return 0.0
    return hook / 100 * HOOK_ACCEL / max(speed, 100) * h


def predict_ball_path():
    """Where the ball would cross the front of the pins, ignoring collisions."""
    x, y = ball_x, ball_y
    dx, dy = aim_direction()
    speed = MIN_SPEED + power / 100 * (MAX_SPEED - MIN_SPEED)
    h = 1 / 120
    while y < HEAD_PIN_Y - 30 and speed > 0 and abs(x) <= LANE_HALF_WIDTH:
        speed = max(0.0, speed - FRICTION * h)
        turn = hook_turn(speed, y, h)
        dx, dy = (dx * math.cos(turn) + dy * math.sin(turn),
                  -dx * math.sin(turn) + dy * math.cos(turn))
        x += dx * speed * h
        y += dy * speed * h
    return x, y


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
    """Feature 4: bowling ball with rotating finger-hole markers."""
    z = BALL_RADIUS - ball_drop
    glPushMatrix()
    glTranslatef(ball_x, ball_y, z)
    glColor3f(0.14, 0.30, 0.77)
    gluSphere(quadric, BALL_RADIUS, 24, 18)

    # Side spin tilts the spin axis (up to 40 degrees), so the holes precess
    tilt = math.radians(hook / 100 * 40)
    axis = (-dir_y * math.cos(tilt), dir_x * math.cos(tilt), -math.sin(tilt))
    cam_x, cam_y, cam_z = camera_pos
    to_cam = (cam_x - ball_x, cam_y - ball_y, cam_z - z)
    for hole in FINGER_HOLES:
        length = math.sqrt(sum(v * v for v in hole))
        normal = tuple(v / length for v in hole)
        hx, hy, hz = rotate_point(normal, axis, spin_angle)
        facing = hx * to_cam[0] + hy * to_cam[1] + hz * to_cam[2]
        # The surface point, rather than the centre, must face the eye.
        if facing <= BALL_RADIUS:
            continue

        # Turn a flat disc to face along the hole normal. Inset it just
        # enough to keep the rim inside the silhouette as the ball spins.
        glPushMatrix()
        inset = BALL_RADIUS * 0.97
        glTranslatef(hx * inset, hy * inset, hz * inset)
        if hx or hy:
            tilt = math.degrees(math.atan2(math.hypot(hx, hy), hz))
            glRotatef(tilt, -hy, hx, 0)
        glScalef(1, 1, 0.08)
        glColor3f(0.08, 0.13, 0.32)
        gluSphere(quadric, BALL_RADIUS * 0.16, 12, 8)
        glColor3f(0.02, 0.03, 0.06)
        gluSphere(quadric, BALL_RADIUS * 0.125, 12, 8)
        glPopMatrix()
    glPopMatrix()

    # Finish the painter's foreground pass without changing showScreen().
    draw_pins(behind_ball=False)


def keyboardListener(key, x, y):
    """
    Handles normal keys: A/D position, W/S power, Q/E hook, Space throw,
    M timed power meter on/off, C camera, R restart.
    >>> MUHIB Feature 9: R now restarts at any time; C toggles camera at any time.
    A/D/W/S/Q/E/M/Space still only work while aiming.
    """
    global ball_x, power, ball_state, ball_speed, dir_x, dir_y, hook
    global score, round_num, throws_remaining, message, message_timer, game_over
    global pins_standing_at_throw_start, meter_active, meter_time, meter_mode
    key = key.lower()  # so the keys still work with Caps Lock on

    # >>> MUHIB Feature 9: restart works from any state
    if key == b'r':
        restart_game()
        return

    # Camera toggle works at any time (Siam Feature 5 hook)
    if key == b'c':
        toggle_camera()
        return

    # Position, aim and power can only change before the throw, and not after game over
    if ball_state != "aiming" or game_over:
        return

    # Feature 2: Space releases the ball. Direction and speed are fixed from now on.
    # In timed-meter mode the first Space starts the meter and the second one
    # releases the ball at the power showing.
    if key == b' ':
        if meter_mode and not meter_active:
            meter_active = True
            meter_time = 0.0
            power = 0
        else:
            meter_active = False
            dir_x, dir_y = aim_direction()
            ball_speed = MIN_SPEED + power / 100 * (MAX_SPEED - MIN_SPEED)
            ball_state = "rolling"
        return

    # Once the meter is running the shot is committed
    if meter_active:
        return

    # M switches the timed power meter on or off
    if key == b'm':
        meter_mode = not meter_mode

    # Feature 2: W raises and S lowers the shot power
    if key == b'w':
        power += POWER_STEP
    if key == b's':
        power -= POWER_STEP
    power = max(0, min(100, power))

    # Feature 1: move the ball left (A) or right (D) along the start line
    if key == b'a':
        ball_x -= BALL_MOVE_STEP
    if key == b'd':
        ball_x += BALL_MOVE_STEP

    # Keep the whole ball on the lane: its centre stays one radius inside each edge
    limit = LANE_HALF_WIDTH - BALL_RADIUS
    ball_x = max(-limit, min(limit, ball_x))

    # Feature 2: Q hooks the ball left, E hooks it right
    if key == b'q':
        hook -= HOOK_STEP
    if key == b'e':
        hook += HOOK_STEP
    hook = max(-100, min(100, hook))


def specialKeyListener(key, x, y):
    """
    Handles arrow keys: Left/Right adjust the aim.
    """
    global aim_angle

    if ball_state != "aiming" or meter_active:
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


def toggle_camera():
    """
    >>> MUHIB Feature 9 hook / Siam Feature 5: step to the next camera view
    in CAMERA_NAMES. Siam's setupCamera() reads camera_mode.
    """
    global camera_mode
    camera_mode = (camera_mode + 1) % len(CAMERA_NAMES)


def restart_game():
    """
    >>> MUHIB Feature 9: reset score, round, throws, pins and ball to start
    a brand-new game. Callable from any state (including game over).
    """
    global score, round_num, throws_remaining, message, message_timer
    global game_over, ball_x, ball_y, ball_speed, dir_x, dir_y, ball_state
    global pins_standing_at_throw_start, ball_drop, spin_angle, done_timer
    global next_round_pending, went_gutter, throw_scored, settle_timer

    global hook, meter_active
    hook = 0
    meter_active = False
    reset_pinsetter()
    went_gutter = False
    throw_scored = False
    settle_timer = 0.0
    score = 0
    round_num = 1
    throws_remaining = 2
    message = ""
    message_timer = 0.0
    game_over = False
    ball_x = 0.0
    ball_y = BALL_START_Y
    ball_speed = 0.0
    dir_x, dir_y = 0.0, 1.0
    ball_state = "aiming"
    ball_drop = 0.0
    spin_angle = 0.0
    done_timer = 0.0
    reset_pins()
    pins_standing_at_throw_start = 10
    next_round_pending = False


def camera_view():
    """Feature 5: return the eye, target and vertical FOV of the active view."""
    if camera_mode == 1:
        # Keep the eye, ball and guide on the same line while aiming.
        dx, dy = aim_direction() if ball_state == "aiming" else (dir_x, dir_y)
        track_y = min(ball_y, HEAD_PIN_Y - 180)
        # As tracking stops, straighten the view before impacts deflect the ball.
        if ball_y > track_y:
            turn = max(0, 1 - (ball_y - track_y) / 150)
            dx *= turn
            dy = math.sqrt(1 - dx * dx)
        eye = (ball_x - dx * 220, track_y - dy * 220, 92)
        target = (ball_x + dx * 430, track_y + dy * 430, 5)
        return eye, target, 44
    if camera_mode == 2:
        # Side: follows the ball from beside the lane, like a TV side camera
        track_y = max(BALL_START_Y, min(ball_y, HEAD_PIN_Y))
        eye = (-300, track_y - 90, 115)
        target = (0, track_y + 110, 0)
        return eye, target, 46
    if camera_mode == 3:
        # Pin deck: steep view over the pins, to watch the scatter up close
        return (0, HEAD_PIN_Y - 170, 260), (0, HEAD_PIN_Y + 60, 0), 50
    if camera_mode == 4:
        # From the pit: behind and above the back wall, looking back up the
        # lane, so the pins sit in the foreground as the ball comes at them.
        # The wall is drawn first, so everything in front paints over it.
        return (0, PIT_Y + 120, 160), (0, HEAD_PIN_Y - 73, 0), 50
    # The high overview frames the approach and pin deck together.
    return (0, -390, 740), (0, 330, 0), 54


def view_depth(x, y, z):
    """Camera-forward depth, for far-to-near object ordering."""
    eye, target, _ = camera_view()
    return ((x - eye[0]) * (target[0] - eye[0])
            + (y - eye[1]) * (target[1] - eye[1])
            + (z - eye[2]) * (target[2] - eye[2]))


def setupCamera():
    """Feature 5: projection and viewing transform selected by C."""
    global camera_pos
    eye, target, fov = camera_view()
    camera_pos = eye
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(fov, WINDOW_W / WINDOW_H, 0.1, 2200)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    gluLookAt(*eye, *target, 0, 0, 1)


def reset_ball():
    """Puts the ball back on the start line, ready to aim."""
    global ball_x, ball_y, ball_speed, ball_state, dir_x, dir_y
    global spin_angle, ball_drop, done_timer, went_gutter, throw_scored, settle_timer
    global meter_active
    meter_active = False
    reset_pinsetter()
    went_gutter = False
    throw_scored = False
    settle_timer = 0.0
    ball_x = 0.0
    ball_y = BALL_START_Y
    ball_speed = 0.0
    dir_x, dir_y = 0.0, 1.0
    spin_angle = 0.0
    ball_drop = 0.0
    done_timer = 0.0
    ball_state = "aiming"


# >>> MUHIB Feature 7: chain reaction
def run_chain_reaction():
    """
    Pin-to-pin collisions. A sliding pin, or the body of a tipping pin as it
    sweeps down, knocks over any pin it touches. The chain now spreads at the
    speed the pins really move, instead of all in one frame.
    Each pin is treated as a line on the lane (its "footprint") with a radius.
    """
    active = [p for p in pins if not p.get("cleared", False)]
    touch = 2 * PIN_RADIUS
    for i, a in enumerate(active):
        for b in active[i + 1:]:
            if a["standing"] and b["standing"]:
                continue  # two untouched pins never move into each other
            if a["drop_target"] != b["drop_target"]:
                continue  # one is in a gutter or the pit, the other on the deck
            dist, pa, ta, pb, tb = footprint_contact(a, b)
            if dist >= touch:
                continue

            # Normal from a to b at the contact
            if dist > 0:
                nx, ny = (pb[0] - pa[0]) / dist, (pb[1] - pa[1]) / dist
            else:
                nx, ny = unit(b["x"] - a["x"], b["y"] - a["y"], (0.0, 1.0))

            # Equal masses: the impulse splits the closing speed between them
            avx, avy = point_velocity(a, ta)
            bvx, bvy = point_velocity(b, tb)
            closing = (avx - bvx) * nx + (avy - bvy) * ny
            if closing > 0:
                impulse = (1 + PIN_PIN_BOUNCE) * closing / 2
                a["vx"] -= impulse * nx
                a["vy"] -= impulse * ny
                b["vx"] += impulse * nx
                b["vy"] += impulse * ny
                for pin in (a, b):
                    if not pin["standing"]:
                        add_yaw(pin, impulse)   # already down: the hit turns it
                knock_pin(a, (-nx, -ny))
                knock_pin(b, (nx, ny))

            # Push them apart so they do not overlap. An untouched pin stays put.
            overlap = touch - dist
            if a["standing"]:
                b["x"] += nx * overlap
                b["y"] += ny * overlap
            elif b["standing"]:
                a["x"] -= nx * overlap
                a["y"] -= ny * overlap
            else:
                a["x"] -= nx * overlap / 2
                a["y"] -= ny * overlap / 2
                b["x"] += nx * overlap / 2
                b["y"] += ny * overlap / 2
# <<< MUHIB


def end_throw():
    """
    >>> MUHIB Feature 8: Called once when a throw ends.
    Counts pins with standing == False, awards 1 point per fallen pin,
    decides strike/spare/gutter, advances rounds (5 rounds, max score 50).
    """
    global score, round_num, throws_remaining, message, message_timer
    global game_over, pins_standing_at_throw_start, next_round_pending

    standing_now = sum(1 for p in pins if p["standing"])
    pins_down = pins_standing_at_throw_start - standing_now
    score += pins_down

    # Decide the on-screen message
    if went_gutter and pins_down == 0:
        message = "Gutter!"
    elif throws_remaining == 2 and pins_down == 10:
        message = "Strike!"
    elif throws_remaining == 1 and standing_now == 0:
        message = "Spare!"
    elif pins_down > 0:
        message = f"{pins_down} pin{'s' if pins_down != 1 else ''} down"
    else:
        message = "Miss"
    message_timer = 2.0  # seconds to show the message

    throws_remaining -= 1

    # End of round: all pins down or no throws left
    if standing_now == 0 or throws_remaining == 0:
        if round_num < max_rounds:
            # Wait for the ball reset, so the player sees the pins finish falling
            next_round_pending = True
            return   # start_next_round() sets the standing count
        else:
            game_over = True

    # Record how many pins are standing at the start of the next throw (same round)
    pins_standing_at_throw_start = standing_now


def start_next_round():
    """Called when the ball resets after a round ends: fresh pins, two throws."""
    global round_num, throws_remaining, pins_standing_at_throw_start, next_round_pending
    round_num += 1
    throws_remaining = 2
    reset_pins()
    pins_standing_at_throw_start = 10
    next_round_pending = False
# <<< MUHIB


def unit(x, y, fallback):
    """Unit vector along (x, y), or fallback when it has no length."""
    length = math.hypot(x, y)
    if length == 0:
        return fallback
    return x / length, y / length


def closest_on_segment(px, py, ax, ay, bx, by):
    """Closest point to p on the segment a-b, and how far along it is (0..1)."""
    dx, dy = bx - ax, by - ay
    length_sq = dx * dx + dy * dy
    t = 0.0
    if length_sq > 0:
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length_sq))
    return ax + t * dx, ay + t * dy, t


def pin_footprint(pin):
    """
    The pin seen from above, as a segment from its base to its head.
    Upright it is a single point; as it tips the head moves out along fall_dir.
    """
    angle = 0.0 if pin["standing"] else math.radians(pin["fall_angle"])
    reach = PIN_REACH * math.sin(angle)
    fx, fy = pin["fall_dir"]
    return pin["x"], pin["y"], pin["x"] + fx * reach, pin["y"] + fy * reach


def footprint_contact(a, b):
    """
    Nearest points of two pin footprints: (distance, point on a, t on a,
    point on b, t on b). Checking each end against the other segment is
    close enough at pin size.
    """
    ax1, ay1, ax2, ay2 = pin_footprint(a)
    bx1, by1, bx2, by2 = pin_footprint(b)
    best = None
    for t, px, py in ((0.0, ax1, ay1), (1.0, ax2, ay2)):
        cx, cy, tb = closest_on_segment(px, py, bx1, by1, bx2, by2)
        d = math.hypot(cx - px, cy - py)
        if best is None or d < best[0]:
            best = (d, (px, py), t, (cx, cy), tb)
    for t, px, py in ((0.0, bx1, by1), (1.0, bx2, by2)):
        cx, cy, ta = closest_on_segment(px, py, ax1, ay1, ax2, ay2)
        d = math.hypot(cx - px, cy - py)
        if d < best[0]:
            best = (d, (cx, cy), ta, (px, py), t)
    return best


def point_velocity(pin, t):
    """
    Velocity on the lane of the point t of the way from the base to the head.
    A tipping pin's body sweeps forward: speed = angular speed * height * cos(angle).
    """
    if pin["standing"]:
        return 0.0, 0.0
    angle = math.radians(pin["fall_angle"])
    sweep = math.radians(pin["tip_speed"]) * t * PIN_REACH * math.cos(angle)
    fx, fy = pin["fall_dir"]
    return pin["vx"] + fx * sweep, pin["vy"] + fy * sweep


def knock_pin(pin, push_dir):
    """
    First hit on a pin: it starts tipping the way it is moving.
    A harder hit tips it faster.
    """
    if not pin["standing"]:
        return
    speed = math.hypot(pin["vx"], pin["vy"])

    # A light touch only rocks the pin on its base; it stays up
    if speed < WOBBLE_SPEED:
        amount = WOBBLE_MAX * speed / WOBBLE_SPEED
        if amount > pin.get("wobble_amount", 0.0) * wobble_envelope(pin):
            pin["wobble_amount"] = amount
            pin["wobble_dir"] = unit(pin["vx"], pin["vy"], push_dir)
            pin["wobble_time"] = 0.0
        pin["vx"], pin["vy"] = 0.0, 0.0
        return

    pin["standing"] = False
    pin["wobble_amount"] = 0.0
    # Real pins never fall exactly along the push: scatter by up to FALL_SCATTER
    fx, fy = unit(pin["vx"], pin["vy"], push_dir)
    pin["fall_dir"] = rotate_dir(fx, fy, random.uniform(-FALL_SCATTER, FALL_SCATTER))
    add_yaw(pin, speed)
    pin["fall_angle"] = 0.0
    pin["tip_speed"] = max(MIN_TIP_SPEED, speed * TIP_PER_SPEED)


def rotate_dir(x, y, degrees):
    """Turns a direction on the lane by degrees (positive = clockwise from above)."""
    a = math.radians(degrees)
    return (x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a))


def add_yaw(pin, impulse):
    """An off-centre hit sets a knocked pin turning on the lane, either way."""
    yaw = pin.get("yaw_speed", 0.0) + random.uniform(-1, 1) * impulse * YAW_PER_IMPULSE
    pin["yaw_speed"] = max(-MAX_YAW_SPEED, min(MAX_YAW_SPEED, yaw))


def wobble_envelope(pin):
    """How much of the wobble is left: dies away exponentially, 0 after WOBBLE_TIME."""
    t = pin.get("wobble_time", WOBBLE_TIME)
    if t >= WOBBLE_TIME:
        return 0.0
    return math.exp(-5 * t)


def wobble_angle(pin):
    """Current rocking angle in degrees: a damped swing, about 3 swings a second."""
    t = pin.get("wobble_time", WOBBLE_TIME)
    return (pin.get("wobble_amount", 0.0) * wobble_envelope(pin)
            * math.sin(2 * math.pi * 3 * t))


def pins_moving():
    """True while any pin is still sliding, tipping, settling or wobbling."""
    for pin in pins:
        if pin.get("cleared", False):
            continue
        if pin["standing"]:
            if wobble_envelope(pin) > 0:
                return True
            continue
        if (math.hypot(pin["vx"], pin["vy"]) > 2 or pin["tip_speed"] != 0
                or pin["fall_angle"] < 90 or pin.get("yaw_speed", 0.0) != 0):
            return True
    return False


def check_pin_hits():
    """
    Feature 3: ball-pin collision on the lane plane.
    The ball touches a pin when its centre is within BALL_RADIUS + PIN_RADIUS of
    the pin's footprint, so it also hits pins that are tipping or lying down.
    The bounce conserves momentum: the 4.5x heavier ball sends the pin flying
    and only slows down and bends a little.
    """
    global ball_speed, dir_x, dir_y, ball_x, ball_y
    touch = BALL_RADIUS + PIN_RADIUS

    for pin in pins:
        if pin.get("cleared", False) or pin["drop_target"] > 0:
            continue
        ax, ay, bx, by = pin_footprint(pin)
        cx, cy, t = closest_on_segment(ball_x, ball_y, ax, ay, bx, by)
        dist = math.hypot(cx - ball_x, cy - ball_y)
        if dist >= touch:
            continue

        # Unit vector from the ball to the pin: the pin is pushed this way
        nx, ny = unit(cx - ball_x, cy - ball_y, (dir_x, dir_y))

        ball_vx, ball_vy = dir_x * ball_speed, dir_y * ball_speed
        pin_vx, pin_vy = point_velocity(pin, t)
        closing = (ball_vx - pin_vx) * nx + (ball_vy - pin_vy) * ny
        if closing > 0:
            # Impulse for a bounce between two masses with restitution e:
            # J = (1 + e) * closing speed / (1/M + 1/m)
            impulse = (1 + BALL_PIN_BOUNCE) * closing / (1 / BALL_MASS + 1 / PIN_MASS)
            ball_vx -= impulse / BALL_MASS * nx
            ball_vy -= impulse / BALL_MASS * ny
            pin["vx"] += impulse / PIN_MASS * nx
            pin["vy"] += impulse / PIN_MASS * ny
            if not pin["standing"]:
                add_yaw(pin, impulse / PIN_MASS)   # already down: the hit turns it
            knock_pin(pin, (nx, ny))
            ball_speed = math.hypot(ball_vx, ball_vy)
            dir_x, dir_y = unit(ball_vx, ball_vy, (dir_x, dir_y))

        # The heavy ball does not get pushed back: move the pin out of it
        overlap = touch - dist
        pin["x"] += nx * overlap
        pin["y"] += ny * overlap


def step_pins(h):
    """
    Feature 6: moves every knocked pin forward by h seconds.
    Tipping: gravity speeds up the fall as the pin leans (like an inverted
    pendulum); it bounces a little when it lands, then settles flat.
    Sliding: constant friction, harder once the pin lies down. Pins bounce off
    the side walls and the back of the pit, and drop into gutters and the pit.
    """
    for pin in pins:
        if pin.get("cleared", False):
            continue
        if pin["standing"]:
            if "wobble_time" in pin:
                pin["wobble_time"] += h
            continue

        if pin["fall_angle"] < 90 or pin["tip_speed"] != 0:
            pin["tip_speed"] += TIP_GRAVITY * math.sin(math.radians(pin["fall_angle"])) * h
            pin["fall_angle"] += pin["tip_speed"] * h
            if pin["fall_angle"] >= 90:
                pin["fall_angle"] = 90.0
                if pin["tip_speed"] > 60:
                    pin["tip_speed"] *= -0.3   # small bounce off the lane
                else:
                    pin["tip_speed"] = 0.0

        # Yaw: once mostly down, the pin turns on the lane like a pinwheel
        yaw = pin.get("yaw_speed", 0.0)
        if yaw != 0 and pin["fall_angle"] > 45:
            pin["fall_dir"] = rotate_dir(*pin["fall_dir"], yaw * h)
            slow = YAW_FRICTION * h
            pin["yaw_speed"] = 0.0 if abs(yaw) <= slow else yaw - math.copysign(slow, yaw)

        speed = math.hypot(pin["vx"], pin["vy"])
        if speed > 0:
            friction = PIN_LYING_FRICTION if pin["fall_angle"] > 80 else PIN_SLIDE_FRICTION
            keep = max(0.0, speed - friction * h) / speed
            pin["vx"] *= keep
            pin["vy"] *= keep
        pin["x"] += pin["vx"] * h
        pin["y"] += pin["vy"] * h

        # Side walls of the pin deck and back wall of the pit. Both ends of the
        # pin must stay inside, so a lying pin's head cannot poke through.
        wall = SIDE_WALL_X - PIN_RADIUS
        back = BACK_WALL_Y - PIN_RADIUS
        ax, ay, bx, by = pin_footprint(pin)
        past_side = max(abs(ax), abs(bx)) - wall
        if past_side > 0:
            side = 1 if (bx if abs(bx) > abs(ax) else ax) > 0 else -1
            pin["x"] -= side * past_side
            if pin["vx"] * side > 0:
                pin["vx"] *= -0.4
        past_back = max(ay, by) - back
        if past_back > 0:
            pin["y"] -= past_back
            if pin["vy"] > 0:
                pin["vy"] *= -0.2

        # Off the deck into a gutter or the pit: ease down to the lower floor
        if abs(pin["x"]) > LANE_HALF_WIDTH or pin["y"] > PIT_START_Y:
            pin["drop_target"] = GUTTER_DEPTH
        pin["drop"] += (pin["drop_target"] - pin["drop"]) * min(1.0, h * 15)

    # >>> MUHIB Feature 7: pins knock over their neighbours
    run_chain_reaction()


def step_ball(h):
    """Moves the rolling ball forward by h seconds."""
    global ball_x, ball_y, ball_speed, ball_state, spin_angle
    global dir_x, dir_y, ball_drop, went_gutter

    # Rolling friction: a constant slow-down (deceleration), never below zero
    ball_speed = max(0.0, ball_speed - FRICTION * h)

    # Feature 2: past the oil the side spin grips and bends the path
    if ball_state == "rolling":
        turn = hook_turn(ball_speed, ball_y, h)
        dir_x, dir_y = (dir_x * math.cos(turn) + dir_y * math.sin(turn),
                        -dir_x * math.sin(turn) + dir_y * math.cos(turn))

    # distance = speed * time, split along the direction vector
    ball_x += dir_x * ball_speed * h
    ball_y += dir_y * ball_speed * h

    # Rolling without slipping: v = w * r, so the angle turned is distance / r (radians)
    spin_angle += math.degrees(ball_speed * h / BALL_RADIUS)

    # Feature 3: once the ball's centre passes the lane edge it drops into
    # the gutter, which guides it straight to the pit past the pins
    if ball_state == "rolling" and abs(ball_x) > LANE_HALF_WIDTH:
        ball_state = "gutter"
        went_gutter = True
        dir_x, dir_y = 0.0, 1.0

    ease = min(1.0, h * 12)   # about 0.2 s to settle into the gutter or pit
    if ball_state == "gutter":
        # Slide to the middle of the gutter and sink to its floor
        side = 1 if ball_x > 0 else -1
        ball_x += (side * (LANE_HALF_WIDTH + GUTTER_WIDTH / 2) - ball_x) * ease
        ball_drop += (GUTTER_DEPTH - ball_drop) * ease

    # Into the pit: drop to its floor and stop against the back wall
    if ball_y > PIT_START_Y:
        ball_drop += (GUTTER_DEPTH - ball_drop) * ease
        if ball_y >= BACK_WALL_Y - BALL_RADIUS:
            ball_y = BACK_WALL_Y - BALL_RADIUS
            ball_speed = 0.0

    if ball_state == "rolling":
        check_pin_hits()


def clear_old_pins():
    """Feature 6: knocked pins never stay on the deck once the next ball is ready."""
    if ball_state == "aiming":
        for pin in pins:
            if not pin["standing"]:
                pin["cleared"] = True


def ease(u):
    """Ease-in-out (smoothstep): starts and ends gently, never moves linearly."""
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def reset_pinsetter():
    global bar_visible, bar_y, bar_z, rack_swapped
    bar_visible = False
    bar_y = SWEEP_START_Y
    bar_z = BAR_HIGH_Z
    rack_swapped = False


def run_pinsetter(t):
    """
    Feature 6: the reset after a scored throw, t seconds in.
    hold -> lift standing pins as the bar comes down -> sweep -> lower pins.
    """
    global bar_visible, bar_y, bar_z, rack_swapped, ball_y
    lift_start = SWEEP_HOLD
    sweep_start = lift_start + LIFT_TIME
    lower_start = sweep_start + SWEEP_TIME

    if t < lift_start:
        return

    bar_visible = True
    if t < sweep_start:
        u = ease((t - lift_start) / LIFT_TIME)
        set_standing_lift(LIFT_HEIGHT * u)
        bar_y, bar_z = SWEEP_START_Y, BAR_HIGH_Z * (1 - u)
        return

    if t < lower_start:
        set_standing_lift(LIFT_HEIGHT)
        bar_z = 0.0
        bar_y = SWEEP_START_Y + (PIT_Y + 15 - SWEEP_START_Y) * ease((t - sweep_start) / SWEEP_TIME)
        # Push everything lying in front of the bar towards the pit
        front = bar_y + 2
        for pin in pins:
            if pin["standing"] or pin.get("cleared", False):
                continue
            ax, ay, bx, by = pin_footprint(pin)
            nearest = min(ay, by) - PIN_RADIUS
            if nearest < front and pin["y"] > SWEEP_START_Y - PIN_HEIGHT:
                pin["y"] += front - nearest
        if SWEEP_START_Y - BALL_RADIUS < ball_y < front + BALL_RADIUS:
            ball_y = front + BALL_RADIUS
        return

    if not rack_swapped:
        rack_swapped = True
        for pin in pins:
            if not pin["standing"]:
                pin["cleared"] = True
        if next_round_pending:
            start_next_round()   # >>> MUHIB Feature 8: a fresh rack comes down
            set_standing_lift(LIFT_HEIGHT)
    u = ease((t - lower_start) / LOWER_TIME)
    set_standing_lift(LIFT_HEIGHT * (1 - u))
    bar_z = BAR_HIGH_Z * u


def set_standing_lift(height):
    for pin in pins:
        if pin["standing"]:
            pin["lift"] = height


def update(dt):
    """
    Moves everything forward by dt seconds. Game logic goes here, drawing does not.
    Physics runs in small fixed steps so a fast ball or pin cannot skip past
    another object between frames.
    """
    global ball_state, done_timer, message, message_timer
    global throw_scored, settle_timer, meter_time, power

    clear_old_pins()

    # Hide the result message once its time is up
    if message_timer > 0:
        message_timer -= dt
        if message_timer <= 0:
            message = ""

    # Feature 2: the power meter swings 0 -> 100 -> 0. A cosine wave lingers at
    # the ends, so full power is reachable but needs timing.
    if ball_state == "aiming" and meter_active:
        meter_time += dt
        power = round(50 - 50 * math.cos(2 * math.pi * meter_time / POWER_METER_PERIOD))

    if ball_state != "aiming":
        steps = max(1, int(math.ceil(dt / PHYSICS_STEP)))
        h = dt / steps
        for _ in range(steps):
            if ball_state in ("rolling", "gutter"):
                step_ball(h)
            step_pins(h)

    if ball_state in ("rolling", "gutter"):
        # The ball is finished once it stops (on the lane or in the pit)
        if ball_speed == 0:
            ball_state = "done"

    elif ball_state == "done":
        if not throw_scored:
            # >>> MUHIB Feature 8: score once the pins have stopped moving
            settle_timer += dt
            if not pins_moving() or settle_timer >= SETTLE_TIMEOUT:
                end_throw()
                throw_scored = True
        else:
            # Feature 6: the pinsetter clears the deck, then the next ball
            done_timer += dt
            run_pinsetter(done_timer)
            if done_timer >= RESET_DELAY:
                set_standing_lift(0.0)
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


def draw_power_meter():
    """
    Feature 2: power bar in screen space, bottom left. Same 2D projection as
    draw_text. Bright while the timed meter swings, dimmer otherwise.
    """
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WINDOW_W, 0, WINDOW_H)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    x, y, w, h = 10, 20, 240, 14
    fill = w * power / 100
    glBegin(GL_QUADS)
    glColor3f(0.15, 0.15, 0.18)      # track
    glVertex3f(x, y, 0)
    glVertex3f(x + w, y, 0)
    glVertex3f(x + w, y + h, 0)
    glVertex3f(x, y + h, 0)
    if meter_active:
        glColor3f(1, 1, 0.3)         # same yellow as the aim guide
    else:
        glColor3f(0.5, 0.5, 0.2)
    glVertex3f(x, y, 0)
    glVertex3f(x + fill, y, 0)
    glVertex3f(x + fill, y + h, 0)
    glVertex3f(x, y + h, 0)
    glEnd()

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

    if meter_active:
        draw_text(x, y + h + 8, "Space: throw")
    elif meter_mode:
        draw_text(x, y + h + 8, "Space: start power meter   M: meter off")
    else:
        draw_text(x, y + h + 8, "W/S: power   Space: throw   M: timed meter")


def showScreen():
    """
    Display function: clears the screen, sets the camera and draws the scene.
    >>> MUHIB Feature 9: HUD shows score, round, throws, power, messages.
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

    # >>> MUHIB Feature 9: HUD overlay
    draw_text(10, 770, "3D Bowling - Group 3")
    draw_text(10, 740, f"Power: {power}%")
    if ball_state == "aiming" and not game_over:
        draw_power_meter()
    if hook == 0:
        draw_text(10, 620, "Hook: none")
    else:
        draw_text(10, 620, f"Hook: {abs(hook)}% {'right' if hook > 0 else 'left'}")
    draw_text(10, 590, f"Camera: {CAMERA_NAMES[camera_mode]} (C to change)")
    draw_text(10, 710, f"Score: {score}")
    draw_text(10, 680, f"Round: {round_num} / {max_rounds}")
    draw_text(10, 650, f"Throws: {throws_remaining}")

    if message:
        draw_text(380, 770, message)

    if game_over:
        draw_text(420, 400, "GAME OVER")
        draw_text(390, 370, f"Final Score: {score}")
        draw_text(350, 340, "Press R to restart")
    # <<< MUHIB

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
