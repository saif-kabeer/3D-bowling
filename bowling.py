from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import random
import time

WINDOW_W = 1000
WINDOW_H = 800

camera_pos = (0, -260, 80)
CAMERA_TARGET_Y = 520
fovY = 36

CAMERA_NAMES = ["Overview", "Behind ball", "Side", "Pin deck", "From the pit"]
camera_mode = 1

LANE_HALF_WIDTH = 60
GUTTER_WIDTH = 20
GUTTER_DEPTH = 6
FOUL_LINE_Y = 0
APPROACH_START_Y = -120
HEAD_PIN_Y = 850
PIT_Y = 1000

BALL_RADIUS = 12
BALL_START_Y = -40
BALL_MOVE_STEP = 4
AIM_STEP = 0.5
MAX_AIM_ANGLE = 4
POWER_STEP = 5
POWER_METER_PERIOD = 1.2
HOOK_STEP = 20
HOOK_START_Y = 470
HOOK_ACCEL = 300
MIN_SPEED = 480
MAX_SPEED = 900
FRICTION = 120

PIN_RADIUS = 7
PIN_HEIGHT = 43
PIN_SPACING = 34

BALL_MASS = 4.5
PIN_MASS = 1.0
BALL_PIN_BOUNCE = 0.6
PIN_PIN_BOUNCE = 0.5
PIN_SLIDE_FRICTION = 300
PIN_LYING_FRICTION = 650
TIP_PER_SPEED = 0.45
MIN_TIP_SPEED = 90
FALL_SCATTER = 10
YAW_PER_IMPULSE = 0.5
MAX_YAW_SPEED = 540
YAW_FRICTION = 600
WOBBLE_SPEED = 60
WOBBLE_MAX = 10
WOBBLE_TIME = 0.8
TIP_GRAVITY = 700
PIN_REACH = PIN_HEIGHT * 0.85
SIDE_WALL_X = LANE_HALF_WIDTH + GUTTER_WIDTH
PIT_START_Y = PIT_Y - 20
BACK_WALL_Y = PIT_Y + 35
PHYSICS_STEP = 1 / 240
SETTLE_TIMEOUT = 3.0
SWEEP_HOLD = 0.4
LIFT_TIME = 0.3
SWEEP_TIME = 0.5
LOWER_TIME = 0.35
LIFT_HEIGHT = 60
SWEEP_START_Y = HEAD_PIN_Y - 50
BAR_HIGH_Z = 70
RESET_DELAY = SWEEP_HOLD + LIFT_TIME + SWEEP_TIME + LOWER_TIME

ball_x = 0.0
ball_y = BALL_START_Y
aim_angle = 0.0
power = 50
hook = 0
meter_active = False
meter_time = 0.0
meter_mode = False
ball_state = "aiming"
ball_speed = 0.0
dir_x, dir_y = 0.0, 1.0
spin_angle = 0.0
ball_drop = 0.0
done_timer = 0.0
went_gutter = False
throw_scored = False
settle_timer = 0.0
bar_visible = False
bar_y = SWEEP_START_Y
bar_z = BAR_HIGH_Z
rack_swapped = False

FINGER_HOLES = [(-0.25, -0.2, 0.95), (0.25, -0.2, 0.95), (0.0, 0.3, 0.95)]
pins = []

last_time = time.perf_counter()
quadric = None

score = 0
round_num = 1
max_rounds = 5
throws_remaining = 2
message = ""
message_timer = 0.0
game_over = False
pins_standing_at_throw_start = 10
next_round_pending = False


# Feature 4: 3D bowling alley and object modelling - Shabab Hussain Siam
def reset_pins():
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
                "home_x": x,
                "home_y": y,
                "standing": True,
                "fall_dir": (0.0, 0.0),
                "fall_angle": 0.0,
                "tip_speed": 0.0,
                "vx": 0.0,
                "vy": 0.0,
                "drop": 0.0,
                "drop_target": 0.0,
            })


# Feature 9: HUD, game over and restart - Md Morshedul Islam Muhib
def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    glColor3f(1, 1, 1)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()

    gluOrtho2D(0, WINDOW_W, 0, WINDOW_H)

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


# Feature 4: 3D bowling alley and object modelling - Shabab Hussain Siam
def draw_lane():
    def surface(x1, x2, y1, y2, z, color):
        glColor3f(*color)
        glBegin(GL_QUADS)
        glVertex3f(x1, y1, z)
        glVertex3f(x2, y1, z)
        glVertex3f(x2, y2, z)
        glVertex3f(x1, y2, z)
        glEnd()

    edge = LANE_HALF_WIDTH + GUTTER_WIDTH
    surface(-edge, edge, PIT_Y - 20, PIT_Y + 35, -GUTTER_DEPTH,
            (0.13, 0.15, 0.19))
    glColor3f(0.22, 0.25, 0.31)
    glBegin(GL_QUADS)
    glVertex3f(-edge, PIT_Y + 35, -GUTTER_DEPTH)
    glVertex3f(edge, PIT_Y + 35, -GUTTER_DEPTH)
    glVertex3f(edge, PIT_Y + 35, 50)
    glVertex3f(-edge, PIT_Y + 35, 50)
    glEnd()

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
    glBegin(GL_QUADS)
    spots = [(i * 12, -75) for i in range(-3, 4)]
    spots += [(pin["home_x"], pin["home_y"]) for pin in pins]
    for x, y in spots:
        flat_square(x, y, 0.5, 1.2)
    glEnd()


# Feature 4: 3D bowling alley and object modelling - Shabab Hussain Siam
def flat_square(x, y, z, half):
    glVertex3f(x - half, y - half, z)
    glVertex3f(x + half, y - half, z)
    glVertex3f(x + half, y + half, z)
    glVertex3f(x - half, y + half, z)


# Feature 4: 3D bowling alley and object modelling - Shabab Hussain Siam
def pin_profile():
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


# Feature 4: 3D bowling alley and object modelling - Shabab Hussain Siam
def pin_lift(angle):
    height = PIN_HEIGHT * math.cos(angle)
    radius = PIN_RADIUS * math.sin(angle)
    return max(r * radius - z * height for z, r, _ in pin_profile())


# Feature 4: 3D bowling alley and object modelling - Shabab Hussain Siam
def draw_pin_model(pin):
    glPushMatrix()
    if pin["standing"]:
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


# Feature 6: Pin knockdown animation - Shabab Hussain Siam
def draw_pins(behind_ball=True):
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
    if bar_visible:
        depth = view_depth(0, bar_y, bar_z + 9)
        if (depth >= ball_depth) == behind_ball:
            objects.append((depth, None))
    for _, pin in sorted(objects, key=lambda item: item[0], reverse=True):
        if pin is None:
            draw_sweep_bar()
        else:
            draw_pin_model(pin)


# Feature 6: Pin knockdown animation - Shabab Hussain Siam
def draw_sweep_bar():
    glPushMatrix()
    glTranslatef(0, bar_y, bar_z + 9)
    glScalef(2 * SIDE_WALL_X, 4, 18)
    glColor3f(0.30, 0.32, 0.36)
    glutSolidCube(1)
    glPopMatrix()


# Feature 1: Ball positioning and directional aiming - N M Saif Kabir
def aim_direction():
    a = math.radians(aim_angle)
    return math.sin(a), math.cos(a)


# Feature 1: Ball positioning and directional aiming - N M Saif Kabir
def draw_aim_guide():
    dx, dy = aim_direction()
    glColor3f(1, 1, 0.3)
    glBegin(GL_QUADS)
    for i in range(1, 13):
        distance = BALL_RADIUS + i * 25
        flat_square(ball_x + dx * distance, ball_y + dy * distance, 1, 3.0)
    glEnd()

    if hook != 0:
        x, y = predict_ball_path()
        glColor3f(1, 1, 0.3)
        glBegin(GL_QUADS)
        glVertex3f(x, y + 7, 1)
        glVertex3f(x + 5, y, 1)
        glVertex3f(x, y - 7, 1)
        glVertex3f(x - 5, y, 1)
        glEnd()


# Feature 2: Power control and ball rolling - N M Saif Kabir
def hook_turn(speed, y, h):
    if y < HOOK_START_Y or speed <= 0:
        return 0.0
    return hook / 100 * HOOK_ACCEL / max(speed, 100) * h


# Feature 2: Power control and ball rolling - N M Saif Kabir
def predict_ball_path():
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


# Feature 4: 3D bowling alley and object modelling - Shabab Hussain Siam
def rotate_point(p, axis, angle_deg):
    t = math.radians(angle_deg)
    px, py, pz = p
    ax, ay, az = axis
    cross = (ay * pz - az * py, az * px - ax * pz, ax * py - ay * px)
    dot = ax * px + ay * py + az * pz
    c, s = math.cos(t), math.sin(t)
    return (px * c + cross[0] * s + ax * dot * (1 - c),
            py * c + cross[1] * s + ay * dot * (1 - c),
            pz * c + cross[2] * s + az * dot * (1 - c))


# Feature 4: 3D bowling alley and object modelling - Shabab Hussain Siam
def draw_ball():
    z = BALL_RADIUS - ball_drop
    glPushMatrix()
    glTranslatef(ball_x, ball_y, z)
    glColor3f(0.14, 0.30, 0.77)
    gluSphere(quadric, BALL_RADIUS, 24, 18)

    tilt = math.radians(hook / 100 * 40)
    axis = (-dir_y * math.cos(tilt), dir_x * math.cos(tilt), -math.sin(tilt))
    cam_x, cam_y, cam_z = camera_pos
    to_cam = (cam_x - ball_x, cam_y - ball_y, cam_z - z)
    for hole in FINGER_HOLES:
        length = math.sqrt(sum(v * v for v in hole))
        normal = tuple(v / length for v in hole)
        hx, hy, hz = rotate_point(normal, axis, spin_angle)
        facing = hx * to_cam[0] + hy * to_cam[1] + hz * to_cam[2]
        if facing <= BALL_RADIUS:
            continue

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

    draw_pins(behind_ball=False)


def keyboardListener(key, x, y):
    global ball_x, power, ball_state, ball_speed, dir_x, dir_y, hook
    global score, round_num, throws_remaining, message, message_timer, game_over
    global pins_standing_at_throw_start, meter_active, meter_time, meter_mode
    key = key.lower()

    # Feature 9: HUD, game over and restart - Md Morshedul Islam Muhib
    if key == b'r':
        restart_game()
        return

    # Feature 5: Multiple camera views - Shabab Hussain Siam
    if key == b'c':
        toggle_camera()
        return

    if ball_state != "aiming" or game_over:
        return

    # Feature 2: Power control and ball rolling - N M Saif Kabir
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

    if meter_active:
        return

    # Feature 2: Power control and ball rolling - N M Saif Kabir
    if key == b'm':
        meter_mode = not meter_mode

    if key == b'w':
        power += POWER_STEP
    if key == b's':
        power -= POWER_STEP
    power = max(0, min(100, power))

    # Feature 1: Ball positioning and directional aiming - N M Saif Kabir
    if key == b'a':
        ball_x -= BALL_MOVE_STEP
    if key == b'd':
        ball_x += BALL_MOVE_STEP

    limit = LANE_HALF_WIDTH - BALL_RADIUS
    ball_x = max(-limit, min(limit, ball_x))

    # Feature 2: Power control and ball rolling - N M Saif Kabir
    if key == b'q':
        hook -= HOOK_STEP
    if key == b'e':
        hook += HOOK_STEP
    hook = max(-100, min(100, hook))


# Feature 1: Ball positioning and directional aiming - N M Saif Kabir
def specialKeyListener(key, x, y):
    global aim_angle

    if ball_state != "aiming" or meter_active:
        return

    if key == GLUT_KEY_LEFT:
        aim_angle -= AIM_STEP
    if key == GLUT_KEY_RIGHT:
        aim_angle += AIM_STEP
    aim_angle = max(-MAX_AIM_ANGLE, min(MAX_AIM_ANGLE, aim_angle))


def mouseListener(button, state, x, y):
    pass


# Feature 5: Multiple camera views - Shabab Hussain Siam
def toggle_camera():
    global camera_mode
    camera_mode = (camera_mode + 1) % len(CAMERA_NAMES)


# Feature 9: HUD, game over and restart - Md Morshedul Islam Muhib
def restart_game():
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


# Feature 5: Multiple camera views - Shabab Hussain Siam
def camera_view():
    if camera_mode == 1:
        dx, dy = aim_direction() if ball_state == "aiming" else (dir_x, dir_y)
        track_y = min(ball_y, HEAD_PIN_Y - 180)
        if ball_y > track_y:
            turn = max(0, 1 - (ball_y - track_y) / 150)
            dx *= turn
            dy = math.sqrt(1 - dx * dx)
        eye = (ball_x - dx * 220, track_y - dy * 220, 92)
        target = (ball_x + dx * 430, track_y + dy * 430, 5)
        return eye, target, 44
    if camera_mode == 2:
        track_y = max(BALL_START_Y, min(ball_y, HEAD_PIN_Y))
        eye = (-300, track_y - 90, 115)
        target = (0, track_y + 110, 0)
        return eye, target, 46
    if camera_mode == 3:
        return (0, HEAD_PIN_Y - 170, 260), (0, HEAD_PIN_Y + 60, 0), 50
    if camera_mode == 4:
        return (0, PIT_Y + 120, 160), (0, HEAD_PIN_Y - 73, 0), 50
    return (0, -390, 740), (0, 330, 0), 54


# Feature 5: Multiple camera views - Shabab Hussain Siam
def view_depth(x, y, z):
    eye, target, _ = camera_view()
    return ((x - eye[0]) * (target[0] - eye[0])
            + (y - eye[1]) * (target[1] - eye[1])
            + (z - eye[2]) * (target[2] - eye[2]))


# Feature 5: Multiple camera views - Shabab Hussain Siam
def setupCamera():
    global camera_pos
    eye, target, fov = camera_view()
    camera_pos = eye
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(fov, WINDOW_W / WINDOW_H, 0.1, 2200)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    gluLookAt(*eye, *target, 0, 0, 1)


# Feature 8: Score and round management - Md Morshedul Islam Muhib
def reset_ball():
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


# Feature 7: Pin chain reaction - Md Morshedul Islam Muhib
def run_chain_reaction():
    active = [p for p in pins if not p.get("cleared", False)]
    touch = 2 * PIN_RADIUS
    for i, a in enumerate(active):
        for b in active[i + 1:]:
            if a["standing"] and b["standing"]:
                continue
            if a["drop_target"] != b["drop_target"]:
                continue
            dist, pa, ta, pb, tb = footprint_contact(a, b)
            if dist >= touch:
                continue

            if dist > 0:
                nx, ny = (pb[0] - pa[0]) / dist, (pb[1] - pa[1]) / dist
            else:
                nx, ny = unit(b["x"] - a["x"], b["y"] - a["y"], (0.0, 1.0))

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
                        add_yaw(pin, impulse)
                knock_pin(a, (-nx, -ny))
                knock_pin(b, (nx, ny))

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


# Feature 8: Score and round management - Md Morshedul Islam Muhib
def end_throw():
    global score, round_num, throws_remaining, message, message_timer
    global game_over, pins_standing_at_throw_start, next_round_pending

    standing_now = sum(1 for p in pins if p["standing"])
    pins_down = pins_standing_at_throw_start - standing_now
    score += pins_down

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
    message_timer = 2.0

    throws_remaining -= 1

    if standing_now == 0 or throws_remaining == 0:
        if round_num < max_rounds:
            next_round_pending = True
            return
        else:
            game_over = True

    pins_standing_at_throw_start = standing_now


# Feature 8: Score and round management - Md Morshedul Islam Muhib
def start_next_round():
    global round_num, throws_remaining, pins_standing_at_throw_start, next_round_pending
    round_num += 1
    throws_remaining = 2
    reset_pins()
    pins_standing_at_throw_start = 10
    next_round_pending = False


# Feature 3: Collision detection and gutters - N M Saif Kabir
def unit(x, y, fallback):
    length = math.hypot(x, y)
    if length == 0:
        return fallback
    return x / length, y / length


# Feature 3: Collision detection and gutters - N M Saif Kabir
def closest_on_segment(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    length_sq = dx * dx + dy * dy
    t = 0.0
    if length_sq > 0:
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length_sq))
    return ax + t * dx, ay + t * dy, t


# Feature 3: Collision detection and gutters - N M Saif Kabir
def pin_footprint(pin):
    angle = 0.0 if pin["standing"] else math.radians(pin["fall_angle"])
    reach = PIN_REACH * math.sin(angle)
    fx, fy = pin["fall_dir"]
    return pin["x"], pin["y"], pin["x"] + fx * reach, pin["y"] + fy * reach


# Feature 7: Pin chain reaction - Md Morshedul Islam Muhib
def footprint_contact(a, b):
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


# Feature 3: Collision detection and gutters - N M Saif Kabir
def point_velocity(pin, t):
    if pin["standing"]:
        return 0.0, 0.0
    angle = math.radians(pin["fall_angle"])
    sweep = math.radians(pin["tip_speed"]) * t * PIN_REACH * math.cos(angle)
    fx, fy = pin["fall_dir"]
    return pin["vx"] + fx * sweep, pin["vy"] + fy * sweep


# Feature 6: Pin knockdown animation - Shabab Hussain Siam
def knock_pin(pin, push_dir):
    if not pin["standing"]:
        return
    speed = math.hypot(pin["vx"], pin["vy"])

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
    fx, fy = unit(pin["vx"], pin["vy"], push_dir)
    pin["fall_dir"] = rotate_dir(fx, fy, random.uniform(-FALL_SCATTER, FALL_SCATTER))
    add_yaw(pin, speed)
    pin["fall_angle"] = 0.0
    pin["tip_speed"] = max(MIN_TIP_SPEED, speed * TIP_PER_SPEED)


# Feature 6: Pin knockdown animation - Shabab Hussain Siam
def rotate_dir(x, y, degrees):
    a = math.radians(degrees)
    return (x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a))


# Feature 6: Pin knockdown animation - Shabab Hussain Siam
def add_yaw(pin, impulse):
    yaw = pin.get("yaw_speed", 0.0) + random.uniform(-1, 1) * impulse * YAW_PER_IMPULSE
    pin["yaw_speed"] = max(-MAX_YAW_SPEED, min(MAX_YAW_SPEED, yaw))


# Feature 6: Pin knockdown animation - Shabab Hussain Siam
def wobble_envelope(pin):
    t = pin.get("wobble_time", WOBBLE_TIME)
    if t >= WOBBLE_TIME:
        return 0.0
    return math.exp(-5 * t)


# Feature 6: Pin knockdown animation - Shabab Hussain Siam
def wobble_angle(pin):
    t = pin.get("wobble_time", WOBBLE_TIME)
    return (pin.get("wobble_amount", 0.0) * wobble_envelope(pin)
            * math.sin(2 * math.pi * 3 * t))


# Feature 8: Score and round management - Md Morshedul Islam Muhib
def pins_moving():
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


# Feature 3: Collision detection and gutters - N M Saif Kabir
def check_pin_hits():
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

        nx, ny = unit(cx - ball_x, cy - ball_y, (dir_x, dir_y))

        ball_vx, ball_vy = dir_x * ball_speed, dir_y * ball_speed
        pin_vx, pin_vy = point_velocity(pin, t)
        closing = (ball_vx - pin_vx) * nx + (ball_vy - pin_vy) * ny
        if closing > 0:
            impulse = (1 + BALL_PIN_BOUNCE) * closing / (1 / BALL_MASS + 1 / PIN_MASS)
            ball_vx -= impulse / BALL_MASS * nx
            ball_vy -= impulse / BALL_MASS * ny
            pin["vx"] += impulse / PIN_MASS * nx
            pin["vy"] += impulse / PIN_MASS * ny
            if not pin["standing"]:
                add_yaw(pin, impulse / PIN_MASS)
            knock_pin(pin, (nx, ny))
            ball_speed = math.hypot(ball_vx, ball_vy)
            dir_x, dir_y = unit(ball_vx, ball_vy, (dir_x, dir_y))

        overlap = touch - dist
        pin["x"] += nx * overlap
        pin["y"] += ny * overlap


# Feature 6: Pin knockdown animation - Shabab Hussain Siam
def step_pins(h):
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
                    pin["tip_speed"] *= -0.3
                else:
                    pin["tip_speed"] = 0.0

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

        if abs(pin["x"]) > LANE_HALF_WIDTH or pin["y"] > PIT_START_Y:
            pin["drop_target"] = GUTTER_DEPTH
        pin["drop"] += (pin["drop_target"] - pin["drop"]) * min(1.0, h * 15)

    run_chain_reaction()


# Feature 2: Power control and ball rolling - N M Saif Kabir
def step_ball(h):
    global ball_x, ball_y, ball_speed, ball_state, spin_angle
    global dir_x, dir_y, ball_drop, went_gutter

    ball_speed = max(0.0, ball_speed - FRICTION * h)

    if ball_state == "rolling":
        turn = hook_turn(ball_speed, ball_y, h)
        dir_x, dir_y = (dir_x * math.cos(turn) + dir_y * math.sin(turn),
                        -dir_x * math.sin(turn) + dir_y * math.cos(turn))

    ball_x += dir_x * ball_speed * h
    ball_y += dir_y * ball_speed * h

    spin_angle += math.degrees(ball_speed * h / BALL_RADIUS)

    if ball_state == "rolling" and abs(ball_x) > LANE_HALF_WIDTH:
        ball_state = "gutter"
        went_gutter = True
        dir_x, dir_y = 0.0, 1.0

    ease = min(1.0, h * 12)
    if ball_state == "gutter":
        side = 1 if ball_x > 0 else -1
        ball_x += (side * (LANE_HALF_WIDTH + GUTTER_WIDTH / 2) - ball_x) * ease
        ball_drop += (GUTTER_DEPTH - ball_drop) * ease

    if ball_y > PIT_START_Y:
        ball_drop += (GUTTER_DEPTH - ball_drop) * ease
        if ball_y >= BACK_WALL_Y - BALL_RADIUS:
            ball_y = BACK_WALL_Y - BALL_RADIUS
            ball_speed = 0.0

    if ball_state == "rolling":
        check_pin_hits()


# Feature 6: Pin knockdown animation - Shabab Hussain Siam
def clear_old_pins():
    if ball_state == "aiming":
        for pin in pins:
            if not pin["standing"]:
                pin["cleared"] = True


# Feature 6: Pin knockdown animation - Shabab Hussain Siam
def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


# Feature 6: Pin knockdown animation - Shabab Hussain Siam
def reset_pinsetter():
    global bar_visible, bar_y, bar_z, rack_swapped
    bar_visible = False
    bar_y = SWEEP_START_Y
    bar_z = BAR_HIGH_Z
    rack_swapped = False


# Feature 6: Pin knockdown animation - Shabab Hussain Siam
def run_pinsetter(t):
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
            start_next_round()
            set_standing_lift(LIFT_HEIGHT)
    u = ease((t - lower_start) / LOWER_TIME)
    set_standing_lift(LIFT_HEIGHT * (1 - u))
    bar_z = BAR_HIGH_Z * u


# Feature 6: Pin knockdown animation - Shabab Hussain Siam
def set_standing_lift(height):
    for pin in pins:
        if pin["standing"]:
            pin["lift"] = height


def update(dt):
    global ball_state, done_timer, message, message_timer
    global throw_scored, settle_timer, meter_time, power

    clear_old_pins()

    if message_timer > 0:
        message_timer -= dt
        if message_timer <= 0:
            message = ""

    # Feature 2: Power control and ball rolling - N M Saif Kabir
    if ball_state == "aiming" and meter_active:
        meter_time += dt
        power = round(50 - 50 * math.cos(2 * math.pi * meter_time / POWER_METER_PERIOD))

    # Feature 3: Collision detection and gutters - N M Saif Kabir
    if ball_state != "aiming":
        steps = max(1, int(math.ceil(dt / PHYSICS_STEP)))
        h = dt / steps
        for _ in range(steps):
            if ball_state in ("rolling", "gutter"):
                step_ball(h)
            step_pins(h)

    if ball_state in ("rolling", "gutter"):
        if ball_speed == 0:
            ball_state = "done"

    # Feature 8: Score and round management - Md Morshedul Islam Muhib
    elif ball_state == "done":
        if not throw_scored:
            settle_timer += dt
            if not pins_moving() or settle_timer >= SETTLE_TIMEOUT:
                end_throw()
                throw_scored = True
        else:
            done_timer += dt
            run_pinsetter(done_timer)
            if done_timer >= RESET_DELAY:
                set_standing_lift(0.0)
                reset_ball()


def idle():
    global last_time
    now = time.perf_counter()
    dt = now - last_time
    last_time = now

    if dt > 0.05:
        dt = 0.05

    update(dt)
    glutPostRedisplay()


# Feature 2: Power control and ball rolling - N M Saif Kabir
def draw_power_meter():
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
    glColor3f(0.15, 0.15, 0.18)
    glVertex3f(x, y, 0)
    glVertex3f(x + w, y, 0)
    glVertex3f(x + w, y + h, 0)
    glVertex3f(x, y + h, 0)
    if meter_active:
        glColor3f(1, 1, 0.3)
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
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    glViewport(0, 0, WINDOW_W, WINDOW_H)

    setupCamera()

    # Feature 4: 3D bowling alley and object modelling - Shabab Hussain Siam
    draw_lane()
    if ball_state == "aiming":
        draw_aim_guide()
    draw_pins()
    draw_ball()

    # Feature 9: HUD, game over and restart - Md Morshedul Islam Muhib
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

    glutSwapBuffers()


def main():
    global quadric
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(WINDOW_W, WINDOW_H)
    glutInitWindowPosition(0, 0)
    glutCreateWindow(b"3D Bowling")

    quadric = gluNewQuadric()
    reset_pins()

    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)

    glutMainLoop()


if __name__ == "__main__":
    main()
