from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import time

# Window size (the template uses 1000 x 800)
WINDOW_W = 1000
WINDOW_H = 800

# Camera-related variables
camera_pos = (0, -250, 120)
fovY = 70  # Field of view

# Time of the previous frame, used to measure delta time
last_time = time.perf_counter()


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


def keyboardListener(key, x, y):
    """
    Handles normal keys: A/D position, W/S power, Space throw, C camera, R restart.
    """
    pass


def specialKeyListener(key, x, y):
    """
    Handles arrow keys: Left/Right adjust the aim.
    """
    pass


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
              0, 300, 0,
              0, 0, 1)


def update(dt):
    """
    Moves everything forward by dt seconds. Game logic goes here, drawing does not.
    """
    pass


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

    draw_text(10, 770, "3D Bowling")

    glutSwapBuffers()


def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)  # Double buffering, RGB color, depth test
    glutInitWindowSize(WINDOW_W, WINDOW_H)
    glutInitWindowPosition(0, 0)
    glutCreateWindow(b"3D Bowling")

    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)

    glutMainLoop()


if __name__ == "__main__":
    main()
