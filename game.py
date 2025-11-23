from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import math, random, time

WIN_W, WIN_H = 1000, 800

FLOOR_EXTENT = 600.0        
WALL_HEIGHT = 120.0
FLOOR_Z = 0.0

PLAYER_START = (0.0, 0.0, 30.0)
PLAYER_SPEED = 220.0
PLAYER_TURN_SPEED = 140.0
PLAYER_RADIUS = 25.0

GUN_LENGTH = 60.0
GUN_MUZZLE_OFFSET = 50.0
BULLET_SPEED = 1000.0
BULLET_SIZE = 10.0
BULLET_FIRE_COOLDOWN = 0.18
MAX_MISSED = 10

ENEMY_COUNT = 5
ENEMY_BASE_RADIUS = 40.0
ENEMY_PULSE_AMPL = 9.0
ENEMY_SPEED = 20.0
ENEMY_RESPAWN_MARGIN = 220.0

FOV_Y = 120.0
CAM_DIST = 520.0
CAM_HEIGHT = 360.0

CAM_MODE_THIRD = 0
CAM_MODE_FIRST = 1

CHEAT_ROTATE_SPEED = 100.0
AUTO_FIRE_FOV_DEG =0.5

class Player:
    def __init__(self):
        self.x, self.y, self.z = PLAYER_START
        self.heading_deg = 0.0
        self.alive = True
        self.lie_down = 0.0
        self.lives = 5
        self.score = 0
        self.missed = 0
        self.fire_cooldown = 0.0

class Bullet:
    def __init__(self, x, y, z, heading_deg):
        self.x = x
        self.y = y
        self.z = z
        self.heading_deg = heading_deg
        self.active = True
        self.gothit = False 

    def step(self, dt):
        if self.active == False or self.gothit== True:
            return
        rad = math.radians(self.heading_deg)
        self.x += math.cos(rad) * BULLET_SPEED * dt
        self.y += math.sin(rad) * BULLET_SPEED * dt
        if (abs(self.x) > FLOOR_EXTENT*1.2 or
            abs(self.y) > FLOOR_EXTENT*1.2):
            self.active = False

class Enemy:
    def __init__(self):
        self.respawn()

    def respawn(self):
        side = random.choice([0,1,2,3])
        margin = ENEMY_RESPAWN_MARGIN
        if side == 0:
            self.x = random.uniform(-FLOOR_EXTENT, FLOOR_EXTENT)
            self.y = FLOOR_EXTENT - random.uniform(0, margin)
        elif side == 1:
            self.x = random.uniform(-FLOOR_EXTENT, FLOOR_EXTENT)
            self.y = -FLOOR_EXTENT + random.uniform(0, margin)
        elif side == 2:
            self.x = FLOOR_EXTENT - random.uniform(0, margin)
            self.y = random.uniform(-FLOOR_EXTENT, FLOOR_EXTENT)
        else:
            self.x = -FLOOR_EXTENT + random.uniform(0, margin)
            self.y = random.uniform(-FLOOR_EXTENT, FLOOR_EXTENT)
        self.z = ENEMY_BASE_RADIUS
        self.pulsePhase = random.uniform(0, math.tau)

    def step(self, dt, target_xy):
        tx, ty = target_xy
        vx = tx - self.x
        vy = ty - self.y
        d = math.hypot(vx, vy) + 1e-6
        self.x += (vx / d) * ENEMY_SPEED * dt
        self.y += (vy / d) * ENEMY_SPEED * dt
        self.pulsePhase = (self.pulsePhase + dt*2.5) % math.tau

    def radius(self):
        return ENEMY_BASE_RADIUS + ENEMY_PULSE_AMPL * math.sin(self.pulsePhase)

player = Player()
bullets = []
enemies = [Enemy() for _ in range(ENEMY_COUNT)]

cam_mode = CAM_MODE_THIRD
orbit_angle_deg = 45.0
cam_height = CAM_HEIGHT

cheat_mode = False
cheat_auto_view = False

_last_time = time.time()

def draw_text2d(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    glDisable(GL_LIGHTING)
    glColor3f(1, 1, 1)
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

def draw_floor_and_walls():
    glPushMatrix()
    glBegin(GL_QUADS)
    cell = 100.0
    for ix in range(-6, 6):
        for iy in range(-6, 6):
            x0 = ix*cell
            y0 = iy*cell
            x1 = x0 + cell
            y1 = y0 + cell
            if (ix + iy) & 1:
                glColor3f(0.588, 0.482, 0.714)
            else:
                glColor3f(1,1,1)
            glVertex3f(x0, y0, FLOOR_Z)
            glVertex3f(x1, y0, FLOOR_Z)
            glVertex3f(x1, y1, FLOOR_Z)
            glVertex3f(x0, y1, FLOOR_Z)
    glEnd()

    glColor3f(0.0, 1.0, 1.0)
    thickness = 8.0
    draw_wall(-FLOOR_EXTENT, FLOOR_EXTENT, FLOOR_EXTENT, FLOOR_EXTENT, WALL_HEIGHT, thickness)
    glColor3f(0, 1, 0)
    draw_wall(-FLOOR_EXTENT, -FLOOR_EXTENT, FLOOR_EXTENT, -FLOOR_EXTENT, WALL_HEIGHT, thickness)
    glColor3f(0, 0, 1)
    draw_wall(FLOOR_EXTENT, -FLOOR_EXTENT, FLOOR_EXTENT, FLOOR_EXTENT, WALL_HEIGHT, thickness)
    glColor3f(1, 1, 1)
    draw_wall(-FLOOR_EXTENT, -FLOOR_EXTENT, -FLOOR_EXTENT, FLOOR_EXTENT, WALL_HEIGHT, thickness)
    glPopMatrix()

def draw_wall(x0, y0, x1, y1, h, t):
    glBegin(GL_QUADS)
    glVertex3f(x0, y0, FLOOR_Z)
    glVertex3f(x1, y1, FLOOR_Z)
    glVertex3f(x1, y1, FLOOR_Z + t)
    glVertex3f(x0, y0, FLOOR_Z + t)
    glVertex3f(x0, y0, FLOOR_Z + t)
    glVertex3f(x1, y1, FLOOR_Z + t)
    glVertex3f(x1, y1, FLOOR_Z + h)
    glVertex3f(x0, y0, FLOOR_Z + h)
    glVertex3f(x0, y0, FLOOR_Z)
    glVertex3f(x1, y1, FLOOR_Z)
    glVertex3f(x1, y1, FLOOR_Z + h - t)
    glVertex3f(x0, y0, FLOOR_Z + h - t)
    glEnd()

def draw_player():
    glPushMatrix()
    glTranslatef(player.x, player.y, player.z)
    if not player.alive:
        glRotatef(player.lie_down, 0, 1, 0)
    glRotatef(player.heading_deg, 0, 0, 1)

    glPushMatrix()
    glTranslatef(0, 0, 50)
    glColor3f(0.0, 0.392, 0.0)
    glScalef(0.6, 1.0,  1.5)
    glutSolidCube(40)
    glPopMatrix()

    glPushMatrix()
    glTranslatef(0, 0, 102)
    glColor3f(0, 0, 0)
    glutSolidSphere(17, 17, 17)
    glPopMatrix()

    for sign in (-1, 1):
        glPushMatrix()
        glTranslatef( -6,15*sign, -15)
        glScalef(0.7, 0.7, 1.0)
        glColor3f(0.15, 0.4, 0.7)
        gluCylinder(gluNewQuadric(), 4, 15, 40, 10, 1)
        glPopMatrix()

    for sign in (-1, 1):
        glPushMatrix()
        glTranslatef( 0,22*sign, 60)
        glRotatef(90, 0, 1, 0)
        glColor3f(1.0, 0.878, 0.741)
        gluCylinder(gluNewQuadric(), 10, 4, 40, 10, 1)
        glPopMatrix()

    glPushMatrix()
    glTranslatef( 0,0, 50)
    glRotatef(90, 0, 1, 0)
    glColor3f(0.753, 0.753, 0.753)
    gluCylinder(gluNewQuadric(), 15, 1, 60, 10, 1)
    glPopMatrix()

    glPopMatrix()

def gun_world_muzzle():
    rad = math.radians(player.heading_deg)
    fwdx = math.cos(rad)
    fwdy = math.sin(rad)
    mx = player.x + fwdx * (GUN_MUZZLE_OFFSET)
    my = player.y + fwdy * (GUN_MUZZLE_OFFSET)
    mz = player.z + 30.0
    return mx, my, mz

def draw_enemy(e: Enemy):
    glPushMatrix()
    glTranslatef(e.x, e.y, e.z)
    glRotatef((e.pulsePhase * 180.0 / math.pi) % 360.0, 0, 0, 1)
    r = e.radius()
    glColor3f(1,0, 0)
    glutSolidSphere(r, 18, 18)
    glTranslatef(0, 0, r*1.3)
    glColor3f(0, 0, 0)
    glutSolidSphere(r*0.45, 18, 18)
    glPopMatrix()

def draw_bullet(b: Bullet):
    if b.active == False or b.gothit == True:
        return
    glPushMatrix()
    glTranslatef(b.x, b.y, b.z)
    glRotatef(b.heading_deg, 0, 0, 1)
    glScalef(1.0, 0.6, 0.6)
    glColor3f(1.0, 0.85, 0.05)
    glutSolidCube(BULLET_SIZE)
    glPopMatrix()

def setup_camera():
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(FOV_Y, WIN_W/float(WIN_H), 0.1, 3000.0)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    rad = math.radians(player.heading_deg)
    mx, my, mz = gun_world_muzzle()
    look_dist = 200.0
    
    lx = mx + math.cos(rad) * look_dist
    ly = my + math.sin(rad) * look_dist
    lz = mz 
    if cam_mode != CAM_MODE_THIRD:
        if cheat_mode and cheat_auto_view:
            gluLookAt(mx-25*math.cos(rad), my-25*math.sin(rad), mz + 50.0, lx, ly, lz, 0, 0, 1)
        else:
            gluLookAt(mx-25*math.cos(rad), my-25*math.sin(rad), mz + 50.0, lx, ly, lz, 0, 0, 1)

    else:
        if cheat_mode and cheat_auto_view:
            lx = mx + math.cos(rad) * look_dist
            ly = my + math.sin(rad) * look_dist
            lz = mz 
            gluLookAt(mx-25*math.cos(rad), my-25*math.sin(rad), mz + 50.0, lx, ly, lz, 0, 0, 1)
        else:

            ang = math.radians(orbit_angle_deg)
            camx =  math.cos(ang) * CAM_DIST
            camy =  math.sin(ang) * CAM_DIST
            camz = cam_height
            gluLookAt(camx, camy, camz, 0, 0, 0, 0, 0, 1)

_keys_down = set()

def keyboard_down(key, x, y):
    global cheat_mode, cheat_auto_view
    k = key.lower() if isinstance(key, bytes) else key
    if k == b'w':
        _keys_down.add('w')
    elif k == b's':
        _keys_down.add('s')
    elif k == b'a':
        _keys_down.add('a')
    elif k == b'd':
        _keys_down.add('d')
    elif k == b'c':
        cheat_mode = not cheat_mode
    elif k == b'v':
        cheat_auto_view = not cheat_auto_view
    elif k == b'r':
        if not player.alive:
            reset_game()

def keyboard_up(key, x, y):
    k = key.lower() if isinstance(key, bytes) else key
    if k == b'w':
        _keys_down.discard('w')
    elif k == b's':
        _keys_down.discard('s')
    elif k == b'a':
        _keys_down.discard('a')
    elif k == b'd':
        _keys_down.discard('d')
    elif k==b'r':
        if not player.alive:
            reset_game()

def special_keys(key, x, y):
    global orbit_angle_deg, cam_height
    if key == GLUT_KEY_LEFT:
        orbit_angle_deg -= 2.0
    elif key == GLUT_KEY_RIGHT:
        orbit_angle_deg += 2.0
    elif key == GLUT_KEY_UP:
        cam_height = min(cam_height + 10.0, 1200.0)
    elif key == GLUT_KEY_DOWN:
        cam_height = max(cam_height - 10.0, 30.0)

def mouse(button, state, x, y):
    global cam_mode
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        try_fire_bullet()
    elif button == GLUT_RIGHT_BUTTON and state == GLUT_DOWN:
        cam_mode = CAM_MODE_FIRST if cam_mode == CAM_MODE_THIRD else CAM_MODE_THIRD

def reset_game():
    global bullets, enemies, cam_mode, orbit_angle_deg, cam_height
    player.x, player.y, player.z = PLAYER_START
    player.heading_deg = 0.0
    player.alive = True
    player.lie_down = 0.0
    player.lives = 5
    player.score = 0
    player.missed = 0
    player.fire_cooldown = 0.0
    bullets = []
    enemies[:] = [Enemy() for _ in range(ENEMY_COUNT)]
    cam_mode = CAM_MODE_THIRD
    orbit_angle_deg = 45.0
    cam_height = CAM_HEIGHT

def try_fire_bullet():
    if not player.alive: return
    if player.fire_cooldown > 0.0: return
    mx, my, mz = gun_world_muzzle()
    bullets.append(Bullet(mx, my, mz, player.heading_deg))
    player.fire_cooldown = BULLET_FIRE_COOLDOWN

def update_player(dt):
    if 'a' in _keys_down:
        player.heading_deg = (player.heading_deg + PLAYER_TURN_SPEED*dt) % 360.0
    if 'd' in _keys_down:
        player.heading_deg = (player.heading_deg - PLAYER_TURN_SPEED*dt) % 360.0

    rad = math.radians(player.heading_deg)
    fwdx = math.cos(rad)
    fwdy = math.sin(rad)
    move = 0.0
    if 'w' in _keys_down: move += 1.0
    if 's' in _keys_down: move -= 1.0

    if move != 0.0 and player.alive:
        nx = player.x + fwdx * PLAYER_SPEED * move * dt
        ny = player.y + fwdy * PLAYER_SPEED * move * dt
        player.x = max(-FLOOR_EXTENT+30.0, min(FLOOR_EXTENT-30.0, nx))
        player.y = max(-FLOOR_EXTENT+30.0, min(FLOOR_EXTENT-30.0, ny))

    if cheat_mode and player.alive:
        player.heading_deg = (player.heading_deg + CHEAT_ROTATE_SPEED*dt) % 360.0
        if enemy_in_front():
            try_fire_bullet()

    if player.fire_cooldown > 0.0:
        player.fire_cooldown = max(0.0, player.fire_cooldown - dt)

    if not player.alive and player.lie_down < 90.0:
        player.lie_down = min(90.0, player.lie_down + 120.0*dt)

def enemy_in_front():
    rad = math.radians(player.heading_deg)
    fwd = (math.cos(rad), math.sin(rad))
    px, py = player.x, player.y
    cone_cos = math.cos(math.radians(AUTO_FIRE_FOV_DEG))
    for e in enemies:
        vx = e.x - px
        vy = e.y - py
        d = math.hypot(vx, vy)
        if d < 1e-5: 
            return True
        ux, uy = vx/d, vy/d
        if ux*fwd[0] + uy*fwd[1] >= cone_cos:
            return True
    return False

def update_enemies(dt):
    if not player.alive: 
        for e in enemies:
            e.pulsePhase = (e.pulsePhase + dt*3.5) % math.tau
        return
    for e in enemies:
        e.step(dt, (player.x, player.y))

def update_bullets(dt):
    global bullets
    for b in bullets:
        b.step(dt)
    handle_bullet_hits()
    missed_now = 0
    alive_bullets = []
    for b in bullets:
        if not b.active:
            missed_now += 1
        else:
            alive_bullets.append(b)
    if missed_now:
        player.missed += missed_now
    bullets = alive_bullets

def handle_bullet_hits():
    for b in bullets:
        if not b.active:
            continue
        for e in enemies:
            dx = b.x - e.x
            dy = b.y - e.y
            dz = (b.z - e.z)
            dist = math.sqrt(dx*dx + dy*dy + dz*dz)
            if dist <= (e.radius() + BULLET_SIZE*0.5):
                b.gothit = True
                player.score += 1
                e.respawn()
                break

def check_player_enemy_contact():
    if not player.alive: return
    for e in enemies:
        dx = player.x - e.x
        dy = player.y - e.y
        dist = math.hypot(dx, dy)
        if dist <= (PLAYER_RADIUS + e.radius()*0.6):
            player.lives -= 1
            e.respawn()
            if player.lives <= 0:
                player.alive = False
            break

def check_game_over():
    if player.missed >= MAX_MISSED:
        player.alive = False

def idle():
    global _last_time
    t = time.time()
    dt = t - _last_time
    _last_time = t
    if dt > 0.08:
        dt = 0.08

    update_player(dt)
    update_bullets(dt)
    update_enemies(dt)
    check_player_enemy_contact()
    check_game_over()

    glutPostRedisplay()

def draw_hud():
    draw_text2d(12, WIN_H-28, f"Score: {player.score}   Lives: {player.lives}   Missed: {player.missed}/{MAX_MISSED}")
    draw_text2d(12, WIN_H-56, f"Cam: {'FIRST' if cam_mode==CAM_MODE_FIRST else 'THIRD'}   Cheat: {'ON' if cheat_mode else 'OFF'}   CheatView: {'ON' if cheat_auto_view else 'OFF'}")
    if not player.alive:
        draw_text2d(WIN_W//2 - 90, WIN_H//2 + 20, "GAME OVER")
        draw_text2d(WIN_W//2 - 170, WIN_H//2 - 10, "Press R to Restart")

def render_scene():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glEnable(GL_DEPTH_TEST)
    glViewport(0, 0, WIN_W, WIN_H)

    setup_camera()

    glDisable(GL_LIGHTING)

    draw_floor_and_walls()

    for e in enemies:
        draw_enemy(e)
    for b in bullets:
        draw_bullet(b)
    draw_player()

    draw_hud()

    glutSwapBuffers()

glutInit()
glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
glutInitWindowSize(WIN_W, WIN_H)
glutInitWindowPosition(50, 30)
glutCreateWindow(b"Bullet Frenzy - Unique Build")

glClearColor(0.05, 0.05, 0.08, 1.0)

glutDisplayFunc(render_scene)
glutKeyboardFunc(keyboard_down)
glutKeyboardUpFunc(keyboard_up)
glutSpecialFunc(special_keys)
glutMouseFunc(mouse)
glutIdleFunc(idle)

glutMainLoop()
