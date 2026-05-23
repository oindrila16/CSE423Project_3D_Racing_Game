

from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import math
import time
import os
import json
import random

# ------------------------ Window ------------------------
WIN_W, WIN_H = 1000, 700

# Lives / Game Over
MAX_LIVES = 5
lives = MAX_LIVES
last_checkpoint_s = 0.0   # last valid checkpoint param along the track


# ------------------------ Track -------------------------
TRACK_A = 250.0  # ellipse major radius (X)
TRACK_B = 160.0  # ellipse minor radius (Z)
TRACK_SEGMENTS = 400
ROAD_HALF_WIDTH = 8.0
CHECKPOINT_T = 0.0  # checkpoint at angle 0 (s=0)

# Precomputed track arrays
track_center = []   # [(x, y, z)]
track_tangent = []  # [(tx, ty, tz)] unit tangent
track_left = []     # [(x, y, z)] left edge
track_right = []    # [(x, y, z)] right edge

##race win
RACE_LAPS = 3
race_finished = False
winner = None           # "YOU" or "AI"
finish_time = None


# Pause timing (so lap timer freezes when paused)
total_pause = 0.0     # total paused time accumulated in the current lap
paused_at = None      # timestamp when pause started, or None if not paused


# ------------------------ Car ---------------------------
car_s = 0.0          # param along track [0,1)
car_speed = 0.0      # units/s (parametric speed scaled to arc length approx.)
MAX_SPEED_BASE = 85.0
ACC_BASE = 55.0
DEC = 60.0
DRAG_BASE = 0.99
car_yaw_offset = 0.0   # degrees; visual rotation left/right
YAW_RATE = 90.0        # deg/s
MAX_YAW = 25.0         # deg
car_offset = 0.0       # lateral offset from center (meters)
LATERAL_RATE = 12.0    # m/s lateral movement
BOUND_HIT_SLOW = 0.7   # speed multiplier when hitting boundary

# ------------------------ Camera ------------------------
CAM_DIST = 20.0
CAM_HEIGHT = 10.0
LOOK_AHEAD = 6.0

# ------------------------ Game/Lap ----------------------
laps = 0
best_lap = None
lap_start_time = None
health = 100.0  # 0..100
lap_times = []  # history of completed lap times

# Persistence for best lap
BEST_LAP_FILE = os.path.join(os.path.dirname(__file__), "best_lap.json")
LEADERBOARD_FILE = os.path.join(os.path.dirname(__file__), "leaderboard.json")

# Collision feedback
collision_flash = 0.0  # seconds remaining for screen flash
camera_shake = 0.0     # seconds remaining for camera shake
FLASH_DURATION = 0.25
SHAKE_DURATION = 0.6
SHAKE_AMPLITUDE = 0.6  # meters

# ------------------------ Car Models/Customization ------
car_models = ["cube", "sedan", "sport", "truck"]
car_model_index = 2  # default: sport
car_colors = [
    (0.9, 0.2, 0.2),
    (0.2, 0.6, 0.9),
    (0.2, 0.9, 0.3),
    (0.95, 0.85, 0.2),
    (0.8, 0.2, 0.8),
]
car_color_index = 0
spoiler_enabled = True
decals_enabled = True

# ------------------------ Simple Drift Physics ----------
lat_vel = 0.0       # lateral velocity (m/s)
LAT_ACC = 18.0      # lateral accel due to steering
LAT_DAMP = 8.0      # lateral velocity damping
SLIP_THRESHOLD = 3.5

# Effects: skid marks and smoke particles
skid_marks = []  # list of {x,y,z, life}
SMOKE = []       # list of {x,y,z, vy, life, max}
SPARKS = []      # list of {x,y,z, vx, vy, vz, life}

# ------------------------ Weather & Environment ----------
weather_mode = "clear"  # clear, rain, fog, snow
DAY_LENGTH = 30.0      # seconds for a full day-night cycle
day_time = 0.0          # 0..DAY_LENGTH

# Weather particle caches
RAIN = []  # {x,y,z, vy}
SNOW = []  # {x,y,z, vy}
MAX_RAIN = 400
MAX_SNOW = 220

##bump the car
CAR_RADIUS = 1.6
AI_RADIUS = 1.6
PLAYER_MASS = 1.0
AI_MASS = 1.0
SIDE_PUSH = 1.0          # how strongly lateral separation applies
RESTITUTION = 0.35       # 0=bouncy-less, 1=very bouncy
COLLISION_COOLDOWN = 0.25
LAUNCH_GRACE = 0.8       # seconds after “Go!” with no collisions

# Moving obstacles (rolling barrels) and interactive elements
moving_barrels = [
    {"s": 0.18, "offset": -2.5, "speed": 0.06},
    {"s": 0.44, "offset": 3.0, "speed": -0.05},
]

ramps = [
    {"center": 0.70, "half": 0.01, "width": 2.5, "impulse": 10.0},
]

destructible_barriers = [
    {"s": 0.83, "offset": 0.0, "radius": 0.9, "destroyed": False},
]

# Simple jump physics
car_y_offset = 0.0
car_y_vel = 0.0
GRAVITY = -25.0

# Scenery
scenery_trees = []  # list of positions [(x,y,z)]

# ------------------------ Nitro & Power-ups --------------
nitro = 100.0
NITRO_MAX = 100.0
NITRO_DRAIN = 35.0   # per second when held
NITRO_GAIN = 10.0    # per second when not used
nitro_active = False
shield_timer = 0.0

powerups_speed = [
    {"s": 0.12, "offset": -2.0, "radius": 0.8, "used": False},
]
powerups_shield = [
    {"s": 0.36, "offset": 0.0, "radius": 0.8, "used": False},
]
powerups_trap = [
    {"s": 0.59, "offset": 2.0, "radius": 0.9, "used": False},
]

# Off-track penalty
offtrack_timer = 0.0
penalty_slow = 0.0  # seconds remaining

# ------------------------ Advanced Visuals (Phase 9) -----
# Fake blob shadows & environment particles
DUST = []   # {x,y,z, vy, life}
LEAVES = [] # {x,y,z, vx, vy, vz, life}

# ------------------------ Track Presets (Phase 10) -------
track_presets = [
    {"name": "Forest Oval", "A": 250.0, "B": 160.0, "road": 8.0, "weather": "clear"},
    {"name": "Desert Long", "A": 360.0, "B": 120.0, "road": 10.0, "weather": "clear"},
    {"name": "Snow Ring",  "A": 220.0, "B": 220.0, "road": 9.0, "weather": "snow"},
]
current_track_index = 0

def apply_track_preset(idx: int):
    global TRACK_A, TRACK_B, ROAD_HALF_WIDTH, weather_mode, current_track_index
    idx = max(0, min(idx, len(track_presets)-1))
    p = track_presets[idx]
    TRACK_A = p["A"]
    TRACK_B = p["B"]
    ROAD_HALF_WIDTH = p["road"]
    weather_mode = p["weather"]
    current_track_index = idx
    build_track()
    reset()

# Checkpoints (s parameters) for proper lap validation
checkpoints_s = [0.0, 0.25, 0.5, 0.75]
next_checkpoint_index = 1  # after start line, expect 0.25 next

# Speed boost zones: list of tuples (s_center, s_halfwidth, lateral_halfwidth_m, boost_per_sec)
boost_zones = [
    (0.125, 0.01, 2.0, 45.0),
    (0.625, 0.01, 2.0, 45.0),
]

# Obstacles: list of dicts with s, offset (m), radius (m), height
obstacles = [
    {"s": 0.33, "offset": 2.5, "radius": 0.8, "hit": False},
    {"s": 0.58, "offset": -3.0, "radius": 0.8, "hit": False},
    {"s": 0.91, "offset": 0.0, "radius": 0.9, "hit": False},
]

# AI opponents
NUM_AI = 5
# Each AI: {s, offset, speed, base_speed, color (r,g,b), laps}
ai_cars = []

# Start countdown / race state
race_started = False
countdown_start_time = None
countdown_length = 3.0  # seconds for 3-2-1, then Go
race_start_time = None  # time when Go happened

# Input state
keys_down = set()
last_time = None

# ------------------------ UI/UX (Phase 8) ----------------
paused = False
show_help = False
wireframe_mode = False
hud_theme = 0  # 0 default, 1 alt

# Replay system
replay_mode = False
replay_samples = []   # samples for the last completed lap
current_lap_samples = []  # samples being recorded this lap
replay_index = 0
replay_speed = 1.0
prev_nitro_active = False
nitro_glow = 0.0



# ------------------------ Helpers -----------------------
def ellipse_point(theta: float):
    x = TRACK_A * math.cos(theta)
    z = TRACK_B * math.sin(theta)
    return x, 0.0, z


def ellipse_tangent(theta: float):
    # derivative wrt theta: (-A sin, 0, B cos)
    tx = -TRACK_A * math.sin(theta)
    tz =  TRACK_B * math.cos(theta)
    l = math.hypot(tx, tz)
    if l == 0:
        return 1.0, 0.0, 0.0
    return tx / l, 0.0, tz / l

def ellipse_normal(theta: float):
    # Unit normal pointing to track's "left" in XZ plane
    tx, _, tz = ellipse_tangent(theta)
    nx, nz = -tz, tx
    l = math.hypot(nx, nz)
    if l == 0:
        return 1.0, 0.0, 0.0
    return nx / l, 0.0, nz / l


def build_track():
    track_center.clear()
    track_tangent.clear()
    track_left.clear()
    track_right.clear()
    for i in range(TRACK_SEGMENTS + 1):
        t = i / TRACK_SEGMENTS
        th = t * 2.0 * math.pi
        x, y, z = ellipse_point(th)
        tx, ty, tz = ellipse_tangent(th)
        # normal in XZ plane (rotate tangent by +90 degrees)
        nx, ny, nz = -tz, 0.0, tx
        # left/right edges
        lx, ly, lz = x + nx * ROAD_HALF_WIDTH, y, z + nz * ROAD_HALF_WIDTH
        rx, ry, rz = x - nx * ROAD_HALF_WIDTH, y, z - nz * ROAD_HALF_WIDTH
        track_center.append((x, y, z))
        track_tangent.append((tx, ty, tz))
        track_left.append((lx, ly, lz))
        track_right.append((rx, ry, rz))
    # Build scenery: place trees every 20 segments on alternating sides
    scenery_trees.clear()
    step = 20
    for i in range(0, TRACK_SEGMENTS, step):
        side = -1.0 if (i // step) % 2 == 0 else 1.0
        # position outward from right edge by some meters
        lx, ly, lz = track_left[i]
        rx, ry, rz = track_right[i]
        # pick side point
        bx, by, bz = (lx, ly, lz) if side < 0 else (rx, ry, rz)
        # extend outwards
        cx, cy, cz = track_center[i]
        # approximate normal from center to chosen edge
        nx, ny, nz = (bx - cx), 0.0, (bz - cz)
        # normalize
        l = math.hypot(nx, nz)
        if l == 0:
            continue
        nx, nz = nx / l, nz / l
        tx, ty, tz = cx + nx * (ROAD_HALF_WIDTH * 1.8), 0.0, cz + nz * (ROAD_HALF_WIDTH * 1.8)
        scenery_trees.append((tx, ty, tz))


def s_to_theta(s: float) -> float:
    # s in [0,1) maps to theta in [0, 2pi)
    s = s % 1.0
    return s * 2.0 * math.pi


def sample_track(s: float):
    th = s_to_theta(s)
    x, y, z = ellipse_point(th)
    tx, ty, tz = ellipse_tangent(th)
    return (x, y, z), (tx, ty, tz)

def sample_track_with_offset(s: float, offset_m: float):
    th = s_to_theta(s)
    cx, cy, cz = ellipse_point(th)
    nx, ny, nz = ellipse_normal(th)
    px, py, pz = cx + nx * offset_m, cy, cz + nz * offset_m
    tx, ty, tz = ellipse_tangent(th)
    return (px, py, pz), (tx, ty, tz)


def crosses(prev_s: float, cur_s: float, target_s: float) -> bool:
    prev_s %= 1.0
    cur_s %= 1.0
    target_s %= 1.0
    if prev_s <= cur_s:
        return prev_s < target_s <= cur_s
    else:
        return prev_s < target_s or target_s <= cur_s


# ------------------------ Persistence -------------------
def load_best_lap():
    global best_lap
    try:
        if os.path.exists(BEST_LAP_FILE):
            with open(BEST_LAP_FILE, 'r') as f:
                data = json.load(f)
            val = data.get('best_lap', None)
            if isinstance(val, (int, float)) and val > 0:
                best_lap = float(val)
    except Exception:
        pass


def save_leaderboard_entry(lap_time):
    try:
        board = []
        if os.path.exists(LEADERBOARD_FILE):
            with open(LEADERBOARD_FILE, 'r') as f:
                board = json.load(f)
        board.append({"name": "Player", "lap": lap_time, "ts": time.time()})
        board = sorted(board, key=lambda x: x.get("lap", 999999.0))[:10]
        with open(LEADERBOARD_FILE, 'w') as f:
            json.dump(board, f)
    except Exception:
        pass


def save_best_lap():
    try:
        with open(BEST_LAP_FILE, 'w') as f:
            json.dump({'best_lap': best_lap}, f)
    except Exception:
        pass


# ------------------------ Rendering ---------------------
def setup_3d():
    glViewport(0, 0, WIN_W, WIN_H)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(60.0, WIN_W / max(1.0, float(WIN_H)), 0.1, 2000.0)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()


def draw_axes():
    glBegin(GL_LINES)
    # X red
    glColor3f(1, 0, 0)
    glVertex3f(0, 0, 0)
    glVertex3f(5, 0, 0)
    # Y green
    glColor3f(0, 1, 0)
    glVertex3f(0, 0, 0)
    glVertex3f(0, 5, 0)
    # Z blue
    glColor3f(0, 0, 1)
    glVertex3f(0, 0, 0)
    glVertex3f(0, 0, 5)
    glEnd()


def draw_track():
    # Road surface
    glColor3f(0.15, 0.15, 0.15)
    glBegin(GL_QUAD_STRIP)
    for i in range(TRACK_SEGMENTS + 1):
        lx, ly, lz = track_left[i]
        rx, ry, rz = track_right[i]
        glVertex3f(lx, ly, lz)
        glVertex3f(rx, ry, rz)
    glEnd()
    # Center line as dashed segments
    glColor3f(1.0, 1.0, 0.6)
    glBegin(GL_LINES)
    dash_step = 8
    for i in range(0, TRACK_SEGMENTS, dash_step * 2):
        for j in range(dash_step):
            k = i + j
            if k + 1 >= len(track_center):
                break
            x0, y0, z0 = track_center[k]
            x1, y1, z1 = track_center[k + 1]
            glVertex3f(x0, y0 + 0.01, z0)
            glVertex3f(x1, y1 + 0.01, z1)
    glEnd()


    # Center line as dashed segments
    glColor3f(1.0, 1.0, 0.6)
    glBegin(GL_LINES)
    dash_step = 8
    for i in range(0, TRACK_SEGMENTS, dash_step * 2):
        for j in range(dash_step):
            k = i + j
            if k + 1 >= len(track_center):
                break
            x0, y0, z0 = track_center[k]
            x1, y1, z1 = track_center[k + 1]
            glVertex3f(x0, y0 + 0.01, z0)
            glVertex3f(x1, y1 + 0.01, z1)
    glEnd()

    # Checkpoint bands across the road at each checkpoint
    for cp_s in checkpoints_s:
        k0 = int((cp_s % 1.0) * TRACK_SEGMENTS)
        k1 = (k0 + 1) % (TRACK_SEGMENTS + 1)
        glColor3f(1.0, 0.4, 0.1)
        lx0, ly0, lz0 = track_left[k0]
        rx0, ry0, rz0 = track_right[k0]
        lx1, ly1, lz1 = track_left[k1]
        rx1, ry1, rz1 = track_right[k1]
        glBegin(GL_QUADS)
        glVertex3f(lx0, ly0 + 0.02, lz0)
        glVertex3f(rx0, ry0 + 0.02, rz0)
        glVertex3f(rx1, ry1 + 0.02, rz1)
        glVertex3f(lx1, ly1 + 0.02, lz1)
        glEnd()

    # Boost zones as blue bands
    for center, halfw, _, _ in boost_zones:
        s0 = (center - halfw) % 1.0
        s1 = (center + halfw) % 1.0
        glColor3f(0.3, 0.6, 1.0)
        # render two small bands at edges of window in param discretization
        for s_band in (s0, s1):
            k0 = int((s_band % 1.0) * TRACK_SEGMENTS)
            k1 = (k0 + 1) % (TRACK_SEGMENTS + 1)
            lx0, ly0, lz0 = track_left[k0]
            rx0, ry0, rz0 = track_right[k0]
            lx1, ly1, lz1 = track_left[k1]
            rx1, ry1, rz1 = track_right[k1]
            glBegin(GL_QUADS)
            glVertex3f(lx0, ly0 + 0.02, lz0)
            glVertex3f(rx0, ry0 + 0.02, rz0)
            glVertex3f(rx1, ry1 + 0.02, rz1)
            glVertex3f(lx1, ly1 + 0.02, lz1)
            glEnd()
    # Dust particles
    if DUST:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glColor4f(0.7, 0.6, 0.4, 0.5)
        for p in DUST:
            s = 0.4
            glBegin(GL_QUADS)
            glVertex3f(p["x"]-s, p["y"], p["z"]-s)
            glVertex3f(p["x"]+s, p["y"], p["z"]-s)
            glVertex3f(p["x"]+s, p["y"], p["z"]+s)
            glVertex3f(p["x"]-s, p["y"], p["z"]+s)
            glEnd()
    # Leaves
    if LEAVES:
        glColor4f(0.2, 0.8, 0.2, 0.9)
        glPointSize(3.0)
        glBegin(GL_POINTS)
        for leaf in LEAVES:
            glVertex3f(leaf["x"], leaf["y"], leaf["z"])
        glEnd()
    # Sparks as small glowing points
    if SPARKS:
        glPointSize(3.0)
        glBegin(GL_POINTS)
        glColor3f(1.0, 0.8, 0.2)
        for s in SPARKS:
            glVertex3f(s["x"], s["y"], s["z"])
        glEnd()

    # Obstacles visuals
    for obs in obstacles:
        if obs.get("hit"):
            continue
        s = obs["s"]
        off = obs["offset"]
        (px, py, pz), fwd = sample_track_with_offset(s, off)
        # Up vector is Y; draw a cone/cube at py
        glPushMatrix()
        glTranslatef(px, py + 0.5, pz)
        glColor3f(1.0, 0.6, 0.2)
        # barrel as small cube
        glutSolidCube(1.0)
        glPopMatrix()


def draw_ground():
    # Simple green ground plane under the track
    glColor3f(0.1, 0.35, 0.1)
    size = 800
    step = 80
    y = -0.01
    glBegin(GL_QUADS)
    glVertex3f(-size, y, -size)
    glVertex3f(size, y, -size)
    glVertex3f(size, y, size)
    glVertex3f(-size, y, size)
    glEnd()


def draw_car(pos, fwd, color=(0.9, 0.2, 0.2), yaw_offset=0.0, model="cube", spoiler=False, decals=False):
    # pos: (x,y,z), fwd: unit vector
    px, py, pz = pos
    # Compute heading angle from forward
    heading = math.degrees(math.atan2(fwd[0], fwd[2]))  # atan2(x, z)
    glPushMatrix()
    glTranslatef(px, py + 1.0, pz)
    glRotatef(heading + yaw_offset, 0, 1, 0)
    # Choose model
    glColor3f(*color)
    if model == "cube":
        glutSolidCube(2.0)
    elif model == "sedan":
        # base
        glPushMatrix()
        glScalef(2.2, 0.7, 1.2)
        glutSolidCube(2.0)
        glPopMatrix()
        # cabin
        glPushMatrix()
        glTranslatef(0.0, 1.0, -0.1)
        glScalef(1.6, 0.6, 0.9)
        glutSolidCube(1.4)
        glPopMatrix()
    elif model == "sport":
        # low wide body
        glPushMatrix()
        glScalef(2.4, 0.5, 1.4)
        glutSolidCube(2.0)
        glPopMatrix()
        # cockpit
        glPushMatrix()
        glTranslatef(0.0, 0.8, 0.0)
        glScalef(1.2, 0.5, 0.9)
        glutSolidCube(1.6)
        glPopMatrix()
    elif model == "truck":
        # chassis
        glPushMatrix()
        glScalef(2.6, 0.7, 1.5)
        glutSolidCube(2.0)
        glPopMatrix()
        # cab
        glPushMatrix()
        glTranslatef(0.7, 1.0, 0.0)
        glScalef(1.1, 0.9, 1.1)
        glutSolidCube(1.4)
        glPopMatrix()

    # decals (simple stripes)
    if decals:
        glColor3f(1.0, 1.0, 1.0)
        glBegin(GL_QUADS)
        glVertex3f(-0.8, 0.1, 1.2)
        glVertex3f(-0.4, 0.1, 1.2)
        glVertex3f(-0.4, 0.1, -1.2)
        glVertex3f(-0.8, 0.1, -1.2)
        glEnd()

    # spoiler
    if spoiler:
        glColor3f(0.1, 0.1, 0.1)
        glPushMatrix()
        glTranslatef(0.0, 0.9, -1.4)
        glScalef(1.4, 0.08, 0.4)
        glutSolidCube(1.0)
        glPopMatrix()
    # wheels as small cubes
    glColor3f(0.05, 0.05, 0.05)
    for sx in (-0.9, 0.9):
        for sz in (-0.9, 0.9):
            glPushMatrix()
            glTranslatef(sx, -0.9, sz)
            glutSolidCube(0.6)
            glPopMatrix()
    glPopMatrix()
def respawn_after_crash():
    """Respawn the player at the last checkpoint with full health."""
    global car_s, car_speed, car_offset, lat_vel, car_y_offset, car_y_vel, health, collision_flash, camera_shake
    car_s = (last_checkpoint_s + 0.001) % 1.0  # nudge forward so we don't re-trigger instantly
    car_speed = 0.0
    car_offset = 0.0
    lat_vel = 0.0
    car_y_offset = 0.0
    car_y_vel = 0.0
    health = 100.0
    # feedback
    collision_flash = FLASH_DURATION
    camera_shake = SHAKE_DURATION * 0.5

LIFE_LOSS_COOLDOWN = 0.5
life_loss_cd = 0.0

def lose_life(n=1):
    global lives, race_finished, winner, finish_time, life_loss_cd
    lives -= int(n)
    if lives <= 0:
        lives = 0
        race_finished = True
        winner = "AI"
        finish_time = time.time() - race_start_time if race_start_time else None
    else:
        respawn_after_crash()
    life_loss_cd = LIFE_LOSS_COOLDOWN


def apply_damage(amount):
    """Centralized damage handling: subtract HP; if HP falls to zero, lose a life or end race."""
    global health, lives, race_finished, winner, finish_time
    # shield blocks damage entirely
    if shield_timer > 0.0 or amount <= 0.0:
        return
    health = max(0.0, health - float(amount))
    if health <= 0.0:
        lives -= 1
        if lives <= 0:
            # GAME OVER
            race_finished = True
            winner = "AI"  # will show "YOU LOSE!" in your HUD
            finish_time = time.time() - race_start_time if race_start_time else None
        else:
            respawn_after_crash()


# ------------------------ Game Loop ---------------------
def update(dt):
    global car_s, car_speed, car_yaw_offset, laps, best_lap, lap_start_time, car_offset, health, next_checkpoint_index, ai_cars, race_started, countdown_start_time, race_start_time, collision_flash, camera_shake, lap_times, lat_vel, car_y_offset, car_y_vel, day_time, nitro, nitro_active, shield_timer, offtrack_timer, penalty_slow, current_lap_samples, prev_nitro_active, nitro_glow, race_finished, winner, finish_time,life_loss_cd
    global total_pause, paused_at
    life_loss_cd = max(0.0, life_loss_cd - dt)
            # --- WEATHER UPDATE EVEN DURING COUNTDOWN ---
    (px, py, pz), _ = sample_track_with_offset(car_s, car_offset)
    if weather_mode == "rain":
        while len(RAIN) < MAX_RAIN:
            RAIN.append({
                "x": px + (random.random()-0.5)*30.0,
                "y": 18.0 + random.random()*6.0,
                "z": pz + (random.random()-0.5)*30.0,
                "vy": -30.0 - random.random()*10.0
            })
        for r in RAIN[:]:
            r["y"] += r["vy"] * dt
            if r["y"] < 0.0:
                RAIN.remove(r)
    elif weather_mode == "snow":
        while len(SNOW) < MAX_SNOW:
            SNOW.append({
                "x": px + (random.random()-0.5)*35.0,
                "y": 18.0 + random.random()*8.0,
                "z": pz + (random.random()-0.5)*35.0,
                "vy": -6.0 - random.random()*2.0,
                "vx": (random.random()-0.5)*0.7,   
                "vz": (random.random()-0.5)*0.7    
            })
        for s in SNOW:
            s["y"] += s["vy"] * dt
            s["x"] += s["vx"] * dt
            s["z"] += s["vz"] * dt
            # small wind wobble
            s["x"] += math.sin(time.time()*0.8)*0.25*dt
            s["z"] += math.cos(time.time()*1.1)*0.25*dt
            if s["y"] < 0.0:   # respawn above the player instead of removing
                s["x"] = px + (random.random()-0.5)*35.0
                s["y"] = 18.0 + random.random()*8.0
                s["z"] = pz + (random.random()-0.5)*35.0
        # --- END WEATHER UPDATE ---
    # Pause gate (except countdown handling and small visual timers)
    if paused or replay_mode:
        # still decay visual effects
            if race_finished:
                # let visuals decay if you want, but stop gameplay
                if collision_flash > 0.0:
                    collision_flash = max(0.0, collision_flash - dt)
                if camera_shake > 0.0:
                    camera_shake = max(0.0, camera_shake - dt)
            return
    # Always sample player position for particles
    #(px, py, pz), _ = sample_track_with_offset(car_s, car_offset)
    

    # Day/night progression
    day_time = (day_time + dt) % DAY_LENGTH

    # Scale dynamics by health and weather
    health_clamped = max(0.0, min(100.0, health))
    health_factor = 0.5 + 0.5 * (health_clamped / 100.0)  # 0.5..1.0
    # Weather multipliers
    weather_speed = 1.0
    weather_acc = 1.0
    weather_drag = 0.0
    weather_lat = 1.0
    if weather_mode == "rain":
        weather_speed, weather_acc, weather_drag, weather_lat = 0.92, 0.9, 0.01, 0.85
    elif weather_mode == "snow":
        weather_speed, weather_acc, weather_drag, weather_lat = 0.88, 0.85, 0.015, 0.75
    elif weather_mode == "fog":
        weather_speed, weather_acc, weather_drag, weather_lat = 0.95, 0.95, 0.0, 0.95

    MAX_SPEED = MAX_SPEED_BASE * health_factor * weather_speed
    ACC = ACC_BASE * health_factor * weather_acc
    DRAG = DRAG_BASE + (1.0 - health_factor) * 0.02 + weather_drag
    lat_effect = LAT_ACC * weather_lat

    now = time.time()
    # Countdown gate: block all inputs and AI movement until race starts
    if not race_started:
        if countdown_start_time is None:
            countdown_start_time = now
        remaining = countdown_length - (now - countdown_start_time)
        car_speed = 0.0

        if remaining <= 0.0:
            race_started = True
            lap_start_time = now
            race_start_time = now
            collision_flash = 0.0   # << prevent carryover flash
            camera_shake = 0.0      # << prevent carryover shake
            total_pause = 0.0
            paused_at = None
        return


    # Input -> lateral and yaw (drift-like)
    steer = 0.0
    if b'left' in keys_down:
        car_yaw_offset -= YAW_RATE * dt
        steer += 1.0
    if b'right' in keys_down:
        car_yaw_offset += YAW_RATE * dt
        steer -= 1.0
    car_yaw_offset = max(-MAX_YAW, min(MAX_YAW, car_yaw_offset))
    # Lateral velocity integration
    lat_vel += steer * lat_effect * dt
    # Damping proportional to current lateral velocity
    lat_vel -= lat_vel * LAT_DAMP * dt
    car_offset += lat_vel * dt

    # Speed control + nitro
    if b'up' in keys_down:
        car_speed += ACC * dt
    elif b'down' in keys_down:
        car_speed -= DEC * dt
    else:
        car_speed *= DRAG
    # Nitro activation with key 'n'
    nitro_active = (b'n' in keys_down)
    if nitro_active and nitro > 0.0:
        car_speed = min(MAX_SPEED * 1.35, car_speed + (ACC * 1.5 + 60.0) * dt)
        nitro = max(0.0, nitro - NITRO_DRAIN * dt)
        nitro_glow = min(1.0, nitro_glow + 4.5 * dt)
    else:
        nitro = min(NITRO_MAX, nitro + NITRO_GAIN * dt)
        nitro_glow = max(0.0, nitro_glow - 1.2 * dt)
    car_speed = max(0.0, min(MAX_SPEED, car_speed))

    # Track boundary collision
    max_off = ROAD_HALF_WIDTH * 0.95
    new_off = max(-max_off, min(max_off, car_offset))
    if abs(car_offset) > max_off and abs(new_off - car_offset) > 1e-6:
        # Hit boundary -> slow down and small damage
        car_speed *= BOUND_HIT_SLOW
        health = max(0.0, health - 1.0)
        apply_damage(1.0)
        if life_loss_cd <= 0.0:
            lose_life(1)

        collision_flash = max(collision_flash, FLASH_DURATION * 0.5)
        camera_shake = max(camera_shake, SHAKE_DURATION * 0.3)
        # bounce lateral velocity a bit
        lat_vel *= -0.3
    car_offset = new_off

    # Off-track penalty if hugging boundary too long
    if abs(car_offset) > ROAD_HALF_WIDTH * 0.9:
        offtrack_timer += dt
        if offtrack_timer > 1.5:
            penalty_slow = 2.0
            offtrack_timer = 0.0
    else:
        offtrack_timer = max(0.0, offtrack_timer - dt*0.5)

    # Advance along track based on speed
    a, b = TRACK_A, TRACK_B
    perim = math.pi * (3*(a+b) - math.sqrt((3*a+b)*(a+3*b)))
    ds = (car_speed / max(1e-5, perim)) * dt
    prev_s = car_s
    car_s = (car_s + ds) % 1.0
    (px, py, pz), _ = sample_track_with_offset(car_s, car_offset)

    # Ramps: check if on ramp and apply jump impulse
    for r in ramps:
        # if within param window and near center laterally
        d = (car_s - r["center"] + 1.5) % 1.0 - 0.5
        if abs(d) < r["half"] and abs(car_offset) < r["width"] * 0.5 and car_y_offset <= 0.0:
            car_y_vel = r["impulse"]
            car_y_offset = 0.01

    # Jump physics
    if car_y_offset > 0.0 or car_y_vel > 0.0:
        car_y_vel += GRAVITY * dt
        car_y_offset = max(0.0, car_y_offset + car_y_vel * dt)
        if car_y_offset <= 0.0:
            car_y_offset = 0.0
            car_y_vel = 0.0

    # Apply speed boost zones
    for center, halfw, lat_half, boost in boost_zones:
        # compute signed short distance in parameter space prev->cur crossing region
        # We'll simply check cur proximity to center and lateral proximity
        # Convert wrap-aware distance between cur and center
        d = (car_s - center + 1.5) % 1.0 - 0.5
        if abs(d) < halfw and abs(car_offset) <= lat_half:
            car_speed = min(MAX_SPEED, car_speed + boost * dt)

    # Obstacles collision
    for obs in obstacles:
        if obs.get("hit"):
            continue
        s = obs["s"]
        off = obs["offset"]
        (ox, oy, oz), _ = sample_track_with_offset(s, off)
        (px, py, pz), _ = sample_track_with_offset(car_s, car_offset)
        dx, dz = (px - ox), (pz - oz)
        dist = math.hypot(dx, dz)
        if dist < obs["radius"] + 0.75:  # car approx radius
            obs["hit"] = True
            health = max(0.0, health - 15.0)
            if life_loss_cd <= 0.0:
                lose_life(1)        # -1 life
                health = 100.0      # reset health (since life lost)
            car_speed *= 0.5
            # sparks burst
            for _ in range(12):
                SPARKS.append({"x": px, "y": py+0.5, "z": pz, "vx": (random.random()-0.5)*8.0, "vy": random.random()*8.0, "vz": (random.random()-0.5)*8.0, "life": 0.4})
            collision_flash = FLASH_DURATION
            camera_shake = SHAKE_DURATION
    # Update AI opponents (only when race started)
    a, b = TRACK_A, TRACK_B
    perim = math.pi * (3*(a+b) - math.sqrt((3*a+b)*(a+3*b)))
    player_prog = laps + car_s
    for ai in ai_cars:
        # Fair start: reaction delay and acceleration ramp
        if race_start_time is None:
            continue
        t_since_go = time.time() - race_start_time
        in_grace = (race_start_time is not None) and ((time.time() - race_start_time) < LAUNCH_GRACE)

        if t_since_go < ai.get("reaction", 0.0):
            # stay put until reaction time
            ds_ai = 0.0
        else:
            # Rubber-banding: adjust target speed based on gap to player
            ai_prog = ai.get("laps", 0) + ai["s"]
            gap = ai_prog - player_prog
            rb = 1.0
            if gap > 0.2:   # ahead -> slow a bit
                rb = max(0.95, 1.0 - min(0.05, (gap - 0.2) * 0.1))
            elif gap < -0.2:  # behind -> speed up a bit
                rb = min(1.05, 1.0 + min(0.05, (-0.2 - gap) * 0.1))
            target_speed = ai["base_speed"] * rb
            # Never exceed 90% of player's current MAX_SPEED so player can compete
            target_speed = min(target_speed, MAX_SPEED * 0.90)

            # Occasional mistakes: brief brake or drift to edge
            ai["mistake_timer"] = max(0.0, ai.get("mistake_timer", 0.0) - dt)
            ai["mistake_cooldown"] = max(0.0, ai.get("mistake_cooldown", 0.0) - dt)
            if ai["mistake_timer"] <= 0.0 and ai["mistake_cooldown"] <= 0.0 and random.random() < 0.02:
                ai["mistake_timer"] = 0.8
                ai["mistake_cooldown"] = 4.0 + random.random()*4.0
                # pick an edge to drift toward
                ai["target_offset"] = (ROAD_HALF_WIDTH * 0.8) * (1 if random.random() < 0.5 else -1)
                target_speed *= 0.9
            elif ai["mistake_timer"] > 0.0:
                target_speed *= 0.9

            # Overtake/avoidance: steer away from player when close
            (ax, ay, az), _ = sample_track_with_offset(ai["s"], ai["offset"])
            (px_tmp, py_tmp, pz_tmp), _ = sample_track_with_offset(car_s, car_offset)
            dist_xz = math.hypot(ax - px_tmp, az - pz_tmp)
            if dist_xz < 6.0:
                desired_side = -1.0 if (car_offset >= 0.0) else 1.0
                ai["target_offset"] = desired_side * min(ROAD_HALF_WIDTH * 0.8, abs(ai.get("target_offset", 0.0)) + 0.6)
                target_speed *= 0.95
            else:
                # return toward center slowly
                ai["target_offset"] *= 0.98

            # Move AI lateral offset toward target_offset smoothly
            toff = ai.get("target_offset", 0.0)
            ai["offset"] += (toff - ai["offset"]) * min(1.5*dt, 0.2)

            # accelerate toward target speed
            ai_acc = ai.get("acc", ACC_BASE * 0.9)
            if ai["speed"] < target_speed:
                ai["speed"] = min(target_speed, ai["speed"] + ai_acc * dt)
            else:
                ai["speed"] = max(target_speed, ai["speed"] - (DEC*0.5) * dt)

            # Launch cap for first second after Go so AI don't surge ahead
            if t_since_go < 1.0:
                ai["speed"] = min(ai["speed"], 35.0)
            ds_ai = (ai["speed"] / max(1e-5, perim)) * dt

        ai_prev_s = ai["s"]
        ai["s"] = (ai["s"] + ds_ai) % 1.0
        # clamp to track laterally
        max_off_ai = ROAD_HALF_WIDTH * 0.9
        ai["offset"] = max(-max_off_ai, min(max_off_ai, ai["offset"]))
        # lap counting for ranking
        if crosses(ai_prev_s, ai["s"], checkpoints_s[0]):
            ai["laps"] += 1

    # Moving barrels update
    for mb in moving_barrels:
        mb["s"] = (mb["s"] + mb["speed"] * dt) % 1.0

    # Destructible barriers
    for bar in destructible_barriers:
        if bar.get("destroyed"):
            continue
        (bx, by, bz), _ = sample_track_with_offset(bar["s"], bar["offset"])
        (px, py, pz), _ = sample_track_with_offset(car_s, car_offset)
        if math.hypot(px - bx, pz - bz) < bar["radius"] + 0.8 and car_y_offset < 0.5:
            bar["destroyed"] = True
            health = max(0.0, health - 10.0)
            apply_damage(10.0)
            if life_loss_cd <= 0.0:
                lose_life(1)
            car_speed *= 0.6
            collision_flash = max(collision_flash, FLASH_DURATION)
            camera_shake = max(camera_shake, SHAKE_DURATION * 0.8)

    # Moving barrels collision
    for mb in moving_barrels:
        (mx, my, mz), _ = sample_track_with_offset(mb["s"], mb["offset"])
        (px, py, pz), _ = sample_track_with_offset(car_s, car_offset)
        if math.hypot(px - mx, pz - mz) < 0.9 and car_y_offset < 0.5:
            car_speed *= 0.6
            health = max(0.0, health - (0.0 if shield_timer>0 else 5.0))
            apply_damage(5.0)
            if life_loss_cd <= 0.0 and shield_timer <= 0.0:
                lose_life(1)
            collision_flash = max(collision_flash, FLASH_DURATION * 0.6)
            camera_shake = max(camera_shake, SHAKE_DURATION * 0.6)
            for _ in range(8):
                SPARKS.append({"x": px, "y": py+0.6, "z": pz, "vx": (random.random()-0.5)*6.0, "vy": random.random()*5.0, "vz": (random.random()-0.5)*6.0, "life": 0.3})
            

    # Power-ups collision
    # Speed burst: refill nitro and small instant boost
    for pu in powerups_speed:
        if pu.get("used"):
            continue
        (ux, uy, uz), _ = sample_track_with_offset(pu["s"], pu["offset"])
        (px, py, pz), _ = sample_track_with_offset(car_s, car_offset)
        if math.hypot(px - ux, pz - uz) < pu["radius"] + 0.8:
            pu["used"] = True
            nitro = min(NITRO_MAX, nitro + 50.0)
            car_speed = min(MAX_SPEED * 1.25, car_speed + 20.0)
            

    # Shield pickup: grant temporary immunity
    for pu in powerups_shield:
        if pu.get("used"):
            continue
        (ux, uy, uz), _ = sample_track_with_offset(pu["s"], pu["offset"])
        (px, py, pz), _ = sample_track_with_offset(car_s, car_offset)
        if math.hypot(px - ux, pz - uz) < pu["radius"] + 0.8:
            pu["used"] = True
            shield_timer = max(shield_timer, 6.0)
           

    # Trap: slows player and adds penalty
    for pu in powerups_trap:
        if pu.get("used"):
            continue
        (ux, uy, uz), _ = sample_track_with_offset(pu["s"], pu["offset"])
        (px, py, pz), _ = sample_track_with_offset(car_s, car_offset)
        if math.hypot(px - ux, pz - uz) < pu["radius"] + 0.8:
            pu["used"] = True
            car_speed *= 0.5
            penalty_slow = max(penalty_slow, 2.5)
            collision_flash = max(collision_flash, FLASH_DURATION * 0.5)
           
        
    
        # Player–AI collisions
        in_grace = (race_start_time is not None) and ((time.time() - race_start_time) < LAUNCH_GRACE)
        if not in_grace:
            (px, py, pz), pfwd = sample_track_with_offset(car_s, car_offset)
            th_p   = s_to_theta(car_s)
            p_left = ellipse_normal(th_p)
            p_fwd  = ellipse_tangent(th_p)
            # meters per unit of s (approx ellipse perimeter)
            a, b = TRACK_A, TRACK_B
            perim = math.pi * (3*(a+b) - math.sqrt((3*a+b)*(a+3*b)))
            m_per_s = perim  # ~ meters traveled when s changes by 1.0
            for ai in ai_cars:
                # tick collision cooldown
                ai["hit_cd"] = max(0.0, ai.get("hit_cd", 0.0) - dt)
                (ax, ay, az), afwd = sample_track_with_offset(ai["s"], ai["offset"])
                # quick circle collision in XZ
                dx, dz = px - ax, pz - az
                dist = math.hypot(dx, dz)
                min_dist = CAR_RADIUS + AI_RADIUS

                if dist < min_dist and ai["hit_cd"] <= 0.0 and car_y_offset < 0.5:
                    # world normal from AI -> Player
                    nx, nz = (1.0, 0.0) if dist < 1e-4 else (dx/dist, dz/dist)
                    # AI local basis (needs theta)
                    th_a   = s_to_theta(ai["s"])
                    a_left = ellipse_normal(th_a)
                    a_fwd  = ellipse_tangent(th_a)
                    # project normal into player’s local basis (left/fwd)
                    nL_p = nx * p_left[0] + nz * p_left[2]   # lateral component (meters)
                    nF_p = nx * p_fwd[0]  + nz * p_fwd[2]    # forward component (meters)
                    nL_a = nx * a_left[0] + nz * a_left[2]
                    nF_a = nx * a_fwd[0]  + nz * a_fwd[2]
                    # penetration & mass split
                    pen = (min_dist - dist)
                    total_mass = PLAYER_MASS + AI_MASS
                    push_p = pen * (AI_MASS / total_mass)
                    push_a = pen * (PLAYER_MASS / total_mass)
                    # separate: lateral -> offset, forward -> s (convert meters->s)
                    car_offset   += SIDE_PUSH * nL_p * push_p
                    car_s        += (nF_p * push_p) / max(1e-5, m_per_s)
                    ai["offset"] -= SIDE_PUSH * nL_a * push_a
                    ai["s"]      -= (nF_a * push_a) / max(1e-5, m_per_s)
                    # bounce/slowdown along local forward
                    vnp = car_speed * nF_p
                    vna = ai["speed"] * nF_a
                    car_speed  = max(0.0, car_speed  - max(0.0, vnp) * (1.0 + RESTITUTION))
                    ai["speed"] = max(0.0, ai["speed"] - max(0.0, vna) * (1.0 + RESTITUTION))
                    # damage & FX
                    dmg = 5.0 if shield_timer <= 0 else 0.0
                    health = max(0.0, health - dmg)
                    apply_damage(5.0)
                    collision_flash = max(collision_flash, FLASH_DURATION * 0.9)
                    camera_shake    = max(camera_shake,    SHAKE_DURATION * 0.8)
                    for _ in range(10):
                        SPARKS.append({
                            "x": (px+ax)/2.0, "y": py+0.6, "z": (pz+az)/2.0,
                            "vx": (random.random()-0.5)*7.0,
                            "vy": random.random()*6.0,
                            "vz": (random.random()-0.5)*7.0,
                            "life": 0.35
                        })
                    
                # keep AI within road (inside the for-loop, outside the if)
                max_off_ai = ROAD_HALF_WIDTH * 0.9
                ai["offset"] = max(-max_off_ai, min(max_off_ai, ai["offset"]))

    # Checkpoint / lap validation

    # Expected next checkpoint
    target_s = checkpoints_s[next_checkpoint_index]
    last_checkpoint_s = target_s

    if crosses(prev_s, car_s, target_s):
        next_checkpoint_index = (next_checkpoint_index + 1) % len(checkpoints_s)

    # Crossing start/finish
    if crosses(prev_s, car_s, checkpoints_s[0]):
        if next_checkpoint_index == 0:
            # Valid lap
            now = time.time()
            if lap_start_time is not None:
                lap_time = now - lap_start_time
            else:
                 lap_time = 0.0
            lap_start_time = now
            total_pause = 0.0
            paused_at = None
            laps += 1
            lap_times.append(lap_time)
            if best_lap is None or lap_time < best_lap:
                best_lap = lap_time
                save_best_lap()
            save_leaderboard_entry(lap_time)
            print(f"Lap {laps} completed in {lap_time:.2f}s (best: {best_lap:.2f}s)")
            next_checkpoint_index = 1
            # finalize replay buffer
            replay_samples = current_lap_samples[:]
            current_lap_samples.clear()
            # ----- WIN CHECK -----
            if not race_finished and laps >= RACE_LAPS:
                race_finished = True
                winner = "YOU"
                finish_time = time.time() - race_start_time if race_start_time else None
                car_speed = 0.0  # stop the car at finish

        else:
            # Crossed start but not all checkpoints -> reset sequence
            next_checkpoint_index = 1
        last_checkpoint_s = checkpoints_s[0]  # 0.0


    # Effects: skid marks and smoke updates
    # Skid marks when slipping
    if abs(lat_vel) > SLIP_THRESHOLD and car_speed > 10.0:
        (mx, my, mz), _ = sample_track_with_offset(car_s, car_offset)
        skid_marks.append({"x": mx, "y": my+0.02, "z": mz, "life": 1.5})

    # Replay: record current lap
    if race_started:
        (rx, ry, rz), rfwd = sample_track_with_offset(car_s, car_offset)
        current_lap_samples.append({
            "x": rx, "y": ry, "z": rz, "fwd": rfwd, "s": car_s, "off": car_offset
        })

    # Smoke particles on hard brake or high slip
    if (b'down' in keys_down and car_speed > 5.0) or abs(lat_vel) > SLIP_THRESHOLD*1.5:
        (sx, sy, sz), _ = sample_track_with_offset(car_s, car_offset - 0.2)
        SMOKE.append({"x": sx, "y": sy+0.8, "z": sz, "vy": 3.5+random.random()*1.0, "life": 0.7, "max": 0.7})

    # Decay visual feedback timers
    if collision_flash > 0.0:
        collision_flash = max(0.0, collision_flash - dt)
    if camera_shake > 0.0:
        camera_shake = max(0.0, camera_shake - dt)

    # --- Player position needed for particles ---
    (px, py, pz), _ = sample_track_with_offset(car_s, car_offset)


    # Decay skid marks and smoke
    for m in skid_marks[:]:
        m["life"] -= dt
        if m["life"] <= 0:
            skid_marks.remove(m)
    for p in SMOKE[:]:
        p["life"] -= dt
        p["y"] += p["vy"] * dt
        if p["life"] <= 0:
            SMOKE.remove(p)

    # Sparks
    for s in SPARKS[:]:
        s["life"] -= dt
        s["x"] += s["vx"] * dt
        s["y"] += s["vy"] * dt
        s["z"] += s["vz"] * dt
        s["vy"] += GRAVITY * 0.8 * dt
        if s["life"] <= 0:
            SPARKS.remove(s)

    # Shield decay and penalty decay
    if shield_timer > 0.0:
        shield_timer = max(0.0, shield_timer - dt)
    if penalty_slow > 0.0:
        penalty_slow = max(0.0, penalty_slow - dt)
        car_speed *= 0.97

    # Environment particles
    if weather_mode == "clear" and car_speed > 40.0 and car_y_offset <= 0.05:
        (dx, dy, dz), _ = sample_track_with_offset(car_s, car_offset - 0.4)
        for _ in range(2):
            DUST.append({"x": dx, "y": dy + 0.1, "z": dz,
                         "vy": 2.0 + random.random() * 1.0,
                         "life": 0.6})
    if track_presets[current_track_index]["name"].startswith("Forest") and random.random() < 0.05 * dt:
        (lx, ly, lz), _ = sample_track_with_offset(car_s, car_offset + (random.random() - 0.5) * 6.0)
        LEAVES.append({"x": lx, "y": ly + 3.0, "z": lz + 3.0,
                       "vx": (random.random() - 0.5) * 1.0,
                       "vy": -0.5 - random.random() * 0.5,
                       "vz": (random.random() - 0.5) * 1.0,
                       "life": 2.0})
    for d in DUST[:]:
        d["life"] -= dt
        d["y"] += d["vy"] * dt
        if d["life"] <= 0:
            DUST.remove(d)
    for leaf in LEAVES[:]:
        leaf["life"] -= dt
        leaf["x"] += leaf["vx"] * dt
        leaf["y"] += leaf["vy"] * dt
        leaf["z"] += leaf["vz"] * dt
        if leaf["life"] <= 0:
            LEAVES.remove(leaf)



def display():
    global last_time, replay_mode, replay_index
    glDisable(GL_FOG)

    # Day/Night based sky color
    t = (day_time / DAY_LENGTH)  # 0..1
    # simple cosine blend from day (light blue) to night (dark blue)
    k = 0.5 - 0.5*math.cos(2*math.pi*t)  # 0..1..0 over day length
    # Night when k near 1; Day when k near 0
    day_color = (0.5, 0.75, 0.95)
    night_color = (0.02, 0.02, 0.08)
    sky_r = day_color[0]*(1-k) + night_color[0]*k
    sky_g = day_color[1]*(1-k) + night_color[1]*k
    sky_b = day_color[2]*(1-k) + night_color[2]*k
    glClearColor(sky_r, sky_g, sky_b, 1.0)
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

    now = time.time()
    if last_time is None:
        last_time = now
    dt = now - last_time
    last_time = now

    # Replay camera path
    if replay_mode and replay_samples:
        # advance replay index
        global replay_index
        replay_index = min(len(replay_samples)-1, replay_index + max(1, int(60 * dt * replay_speed)))
        samp = replay_samples[replay_index]
        pos = (samp["x"], samp["y"], samp["z"])
        fwd = samp["fwd"]
        if replay_index >= len(replay_samples)-1:
            # auto-exit at end
            replay_mode = False
            replay_index = 0
    else:
        update(dt)
        # Sample car position and forward tangent on track with lateral offset
        pos, fwd = sample_track_with_offset(car_s, car_offset)

    setup_3d()

    # Sample car position already obtained (replay or live)

    # Follow camera behind the car
    # camera direction ~ track forward; place eye behind along -fwd
    ex = pos[0] - fwd[0] * CAM_DIST
    ey = pos[1] + CAM_HEIGHT
    ez = pos[2] - fwd[2] * CAM_DIST
    # Apply camera shake
    if camera_shake > 0.0:
        t = time.time() * 20.0
        p = camera_shake / SHAKE_DURATION
        amp = SHAKE_AMPLITUDE * p
        ex += math.sin(t * 1.3) * amp
        ey += math.sin(t * 1.7 + 1.0) * amp * 0.6
        ez += math.cos(t * 1.5 + 2.0) * amp
    cx = pos[0] + fwd[0] * LOOK_AHEAD
    cy = pos[1] + 1.0
    cz = pos[2] + fwd[2] * LOOK_AHEAD
    gluLookAt(ex, ey, ez,  cx, cy, cz,  0, 1, 0)

    # Wireframe mode
    if wireframe_mode:
        glPolygonMode(GL_FRONT_AND_BACK, GL_LINE)
    else:
        glPolygonMode(GL_FRONT_AND_BACK, GL_FILL)

    # Scene
    draw_ground()
    draw_track()
    # Blob shadows under player and AI (simple dark disks)
    def draw_blob(x, z, r=1.6, a=0.35):
        glColor4f(0.0, 0.0, 0.0, a)
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(x, 0.02, z)
        steps = 16
        for i in range(steps+1):
            ang = 2*math.pi*i/steps
            glVertex3f(x + math.cos(ang)*r, 0.02, z + math.sin(ang)*r)
        glEnd()
    # Player shadow
    (ps, py_s, pz_s), _ = sample_track_with_offset(car_s, car_offset)
    draw_blob(ps, pz_s, r=1.7)
    # AI shadows
    for ai in ai_cars:
        (ax, ay, az), _ = sample_track_with_offset(ai["s"], ai["offset"])
        draw_blob(ax, az, r=1.6)
    # Scenery trees
    for (tx, ty, tz) in scenery_trees:
        glPushMatrix()
        glTranslatef(tx, ty, tz)
        # trunk
        glColor3f(0.35, 0.2, 0.05)
        glPushMatrix()
        glTranslatef(0, 1.0, 0)
        glScalef(0.3, 2.0, 0.3)
        glutSolidCube(1.0)
        glPopMatrix()
        # foliage
        glColor3f(0.1, 0.6, 0.1)
        glTranslatef(0, 2.0, 0)
        glutSolidCone(1.2, 2.5, 6, 2)
        glPopMatrix()
    # Weather particles render (after 3D to overlay in world)
    if weather_mode == "rain" and RAIN:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glColor3f(0.6, 0.7, 1.0)
        glBegin(GL_LINES)
        for r in RAIN:
            glVertex3f(r["x"], r["y"], r["z"])
            glVertex3f(r["x"], r["y"] - 0.6, r["z"]) 
        glEnd()
        glDisable(GL_BLEND)
    if weather_mode == "snow" and SNOW:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glColor4f(0.95, 0.95, 0.98, 0.95)
        glDisable(GL_DEPTH_TEST)          # <-- key for visibility
        glPointSize(4.0)
        glBegin(GL_POINTS)
        for s in SNOW:
            glVertex3f(s["x"], s["y"], s["z"])
        glEnd()
        glEnable(GL_DEPTH_TEST)
        glDisable(GL_BLEND)

    # Moving barrels render
    for mb in moving_barrels:
        (mx, my, mz), _ = sample_track_with_offset(mb["s"], mb["offset"])
        glPushMatrix()
        glTranslatef(mx, my + 0.6, mz)
        glColor3f(0.6, 0.3, 0.1)
        glutSolidCube(1.2)
        glPopMatrix()

    # Ramps render (simple colored strip)
    for r in ramps:
        k0 = int((r["center"] % 1.0) * TRACK_SEGMENTS)
        k1 = (k0 + 1) % (TRACK_SEGMENTS + 1)
        glColor3f(0.9, 0.8, 0.2)
        lx0, ly0, lz0 = track_left[k0]
        rx0, ry0, rz0 = track_right[k0]
        lx1, ly1, lz1 = track_left[k1]
        rx1, ry1, rz1 = track_right[k1]
        glBegin(GL_QUADS)
        glVertex3f(lx0, ly0 + 0.02, lz0)
        glVertex3f(rx0, ry0 + 0.02, rz0)
        glVertex3f(rx1, ry1 + 0.02, rz1)
        glVertex3f(lx1, ly1 + 0.02, lz1)
        glEnd()

    # Destructible barriers render
    for bar in destructible_barriers:
        if bar.get("destroyed"):
            continue
        (bx, by, bz), _ = sample_track_with_offset(bar["s"], bar["offset"])
        glPushMatrix()
        glTranslatef(bx, by + 0.6, bz)
        glColor3f(0.8, 0.1, 0.1)
        glutSolidCube(1.2)
        glPopMatrix()
    
    # Power-ups render
    # Speed (blue ring)
    for pu in powerups_speed:
        if pu.get("used"):
            continue
        (ux, uy, uz), _ = sample_track_with_offset(pu["s"], pu["offset"])
        glPushMatrix()
        glTranslatef(ux, uy + 0.2, uz)
        glColor3f(0.2, 0.6, 1.0)
        glutSolidTorus(0.15, 0.6, 8, 16)
        glPopMatrix()
    # Shield (green sphere)
    for pu in powerups_shield:
        if pu.get("used"):
            continue
        (ux, uy, uz), _ = sample_track_with_offset(pu["s"], pu["offset"])
        glPushMatrix()
        glTranslatef(ux, uy + 0.7, uz)
        glColor3f(0.2, 0.9, 0.3)
        glutSolidSphere(0.5, 10, 8)
        glPopMatrix()
    # Trap (red spikes - cube placeholder)
    for pu in powerups_trap:
        if pu.get("used"):
            continue
        (ux, uy, uz), _ = sample_track_with_offset(pu["s"], pu["offset"])
        glPushMatrix()
        glTranslatef(ux, uy + 0.4, uz)
        glColor3f(0.9, 0.2, 0.2)
        glScalef(0.6, 0.3, 0.6)
        glutSolidCube(1.2)
        glPopMatrix()
    # Skid marks (dark quads)
    if skid_marks:
        glDisable(GL_LIGHTING)
        glColor4f(0.05, 0.05, 0.05, 0.7)
        glBegin(GL_QUADS)
        for m in skid_marks:
            alpha = max(0.1, min(0.7, m["life"]))
            glColor4f(0.05, 0.05, 0.05, alpha)
            s = 0.5
            glVertex3f(m["x"]-s, m["y"], m["z"]-s)
            glVertex3f(m["x"]+s, m["y"], m["z"]-s)
            glVertex3f(m["x"]+s, m["y"], m["z"]+s)
            glVertex3f(m["x"]-s, m["y"], m["z"]+s)
        glEnd()
    # Smoke particles (billboard quads)
    if SMOKE:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glColor4f(0.6, 0.6, 0.6, 0.6)
        for p in SMOKE:
            a = max(0.0, p["life"]/max(0.01,p["max"]))
            s = 0.8 * (1.0 - a) + 0.4
            glColor4f(0.6, 0.6, 0.6, a*0.6)
            glBegin(GL_QUADS)
            glVertex3f(p["x"]-s, p["y"], p["z"]-s)
            glVertex3f(p["x"]/1.0+s, p["y"], p["z"]-s)
            glVertex3f(p["x"]/1.0+s, p["y"], p["z"]+s)
            glVertex3f(p["x"]-s, p["y"], p["z"]+s)
            glEnd()
        glDisable(GL_BLEND)
    # draw_axes()  # debug
    # Draw AI cars
    for i, ai in enumerate(ai_cars):
        (ap, _fwd) = sample_track_with_offset(ai["s"], ai["offset"]) 
        draw_car(ap, _fwd, color=ai["color"], yaw_offset=0.0, model="cube", spoiler=False, decals=False)
    # Draw player last so it appears on top if depth overlaps
    draw_car((pos[0], pos[1] + car_y_offset, pos[2]), fwd, color=car_colors[car_color_index], yaw_offset=car_yaw_offset, model=car_models[car_model_index], spoiler=spoiler_enabled, decals=decals_enabled)

    # Simple HUD (optional)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glDisable(GL_DEPTH_TEST)
    # HUD theme colors
    if hud_theme == 0:
        glColor3f(1, 1, 1)
    else:
        glColor3f(0.2, 1.0, 0.8)
    def text(x, y, s):
        glRasterPos2f(x, y)
        for ch in s:
            glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))
    text(10, WIN_H - 24, f"Speed: {car_speed:5.1f}")
    text(180, WIN_H - 24, f"Lap: {laps}")
    text(260, WIN_H - 24, f"HP: {health:3.0f}")
    text(10, WIN_H - 44, f"Weather: {weather_mode.capitalize()}")
    text(340, WIN_H - 24, f"Lives: {lives}")

    # Ranking
    total_cars = 1 + len(ai_cars)
    # compute progress = laps + s
    player_prog = laps + car_s
    ahead = 1
    for ai in ai_cars:
        ai_prog = ai["laps"] + ai["s"]
        if ai_prog > player_prog:
            ahead += 1
    text(420, WIN_H - 24, f"Pos: {ahead}/{total_cars}")
    # Opponent stats (top 3 ahead by progress)
    standings = sorted(
        [{"prog": ai["laps"] + ai["s"], "speed": ai["speed"], "color": ai["color"]} for ai in ai_cars],
        key=lambda x: x["prog"], reverse=True
    )
    shown = 0
    y0 = WIN_H - 50
    for entry in standings:
        if entry["prog"] <= player_prog or shown >= 3:
            continue
        cr = int(entry["color"][0]*255)
        cg = int(entry["color"][1]*255)
        cb = int(entry["color"][2]*255)
        text(820, y0 - shown*18, f"AI{shown+1}: {entry['speed']:4.0f}")
        shown += 1
    # Current lap time
    if lap_start_time is not None:
        if race_started and lap_start_time is not None:
            now_for_timer = paused_at if paused and paused_at is not None else time.time()
            cur_lap = now_for_timer - lap_start_time - total_pause
            if cur_lap < 0: cur_lap = 0.0
        else:
            cur_lap = 0.0
        text(520, WIN_H - 24, f"LapTime: {cur_lap:5.2f}s")
    if best_lap is not None:
        text(680, WIN_H - 24, f"Best: {best_lap:.2f}s")
    # Checkpoint progress HUD
    text(10, WIN_H - 64, f"CP: {next_checkpoint_index}/4")
    # Nitro bar
    glColor3f(0.2, 0.6, 1.0)
    glBegin(GL_QUADS)
    nx = 10
    ny = 20
    nw = 200 * (nitro / NITRO_MAX)
    glVertex2f(nx, ny)
    glVertex2f(nx + nw, ny)
    glVertex2f(nx + nw, ny + 10)
    glVertex2f(nx, ny + 10)
    glEnd()
    text(220, 20, "Nitro (N)")
    # Shield indicator
    if shield_timer > 0.0:
        text(10, 60, f"Shield: {shield_timer:3.1f}s")

    

    # Flash overlay on collision
    if collision_flash > 0.0:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        alpha = min(0.5, 0.6 * (collision_flash / FLASH_DURATION))
        glColor4f(1.0, 0.2, 0.2, alpha)
        glBegin(GL_QUADS)
        glVertex2f(0, 0)
        glVertex2f(WIN_W, 0)
        glVertex2f(WIN_W, WIN_H)
        glVertex2f(0, WIN_H)
        glEnd()
        glDisable(GL_BLEND)



    # Fog effect when in fog weather
    if weather_mode == "fog":
        glEnable(GL_FOG)
        glFogi(GL_FOG_MODE, GL_EXP2)
        glFogf(GL_FOG_DENSITY, 0.02)
        glFogfv(GL_FOG_COLOR, (GLfloat * 4)(sky_r, sky_g, sky_b, 1.0))
    else:
        glDisable(GL_FOG)

    # Replay overlay
    if replay_mode:
        glColor3f(1,1,0)
        text(WIN_W/2 - 80, WIN_H - 60, "REPLAY - Press L to exit")
    # Pause overlay
    if paused:
        glColor3f(1,1,1)
        text(WIN_W/2 - 60, WIN_H/2 + 40, "PAUSED")
        text(WIN_W/2 - 120, WIN_H/2 + 10, "O: Resume   R: Restart   H: Help")
        text(WIN_W/2 - 160, WIN_H/2 - 20, "M/C/P/D: Car   W: Weather   T: HUD Theme")
    # Countdown overlay
    if not race_started:
        now = time.time()
        if countdown_start_time is None:
            remaining = countdown_length
        else:
            remaining = countdown_length - (now - countdown_start_time)
        if remaining > 0:
            n = int(remaining) + 1  # 3..1
            msg = str(max(1, min(3, n)))
        else:
            msg = "Go!"
        # Large text centered
        glColor3f(1, 1, 0)
        glRasterPos2f(WIN_W/2 - 15, WIN_H/2)
        for ch in msg:
            glutBitmapCharacter(GLUT_BITMAP_TIMES_ROMAN_24, ord(ch))
    # Help / HUD hints
    glColor3f(1,1,1)
    if show_help:
        lines = [
            "Controls:",
            "Arrows: Drive, N: Nitro, O: Pause, H: Help",
            "M/C/P/D: Model/Color/Spoiler/Decals, W: Weather, T: HUD Theme",
            "X: Wireframe, L: Replay last lap, R: Reset"
        ]
        for i, s in enumerate(lines):
            text(10, WIN_H - 140 - i*18, s)
    else:
        text(10, 40, "M:Model C:Color P:Spoiler D:Decals W:Weather N:Nitro R:Reset O:Pause H:Help X:Wire L:Replay T:Theme")
    if race_finished:
        glColor3f(1, 1, 0)
        msg = "YOU WIN!" if winner == "YOU" else "YOU LOSE!"
        glRasterPos2f(WIN_W/2 - 60, WIN_H/2 + 10)
        for ch in msg: glutBitmapCharacter(GLUT_BITMAP_TIMES_ROMAN_24, ord(ch))
        if finish_time is not None:
            tmsg = f"Race Time: {finish_time:.2f}s"
            glRasterPos2f(WIN_W/2 - 80, WIN_H/2 - 18)
            for ch in tmsg: glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))
        glRasterPos2f(WIN_W/2 - 120, WIN_H/2 - 44)
        for ch in "Press R to restart": glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))

    glEnable(GL_DEPTH_TEST)
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

    glutSwapBuffers()


def reshape(w, h):
    global WIN_W, WIN_H
    WIN_W, WIN_H = max(1, w), max(1, h)
    glViewport(0, 0, WIN_W, WIN_H)


# ------------------------ Input -------------------------
def keyboard(key, x, y):
    if key == b'\x1b':  # Esc
        glutLeaveMainLoop()
        return
    if key == b'r':
        reset()
        return
    if key in (b'o', b'O'):
        # toggle pause
        global paused, paused_at, total_pause
        if not paused:
            paused = True # going into pause
            paused_at = time.time()
        else:
            # resuming from pause
            if paused_at is not None:
                total_pause += time.time() - paused_at
                paused_at = None
            paused = False
        return
    if key in (b'h', b'H'):
        global show_help
        show_help = not show_help
        return
    if key in (b'x', b'X'):
        global wireframe_mode
        wireframe_mode = not wireframe_mode
        return
    if key in (b't', b'T'):
        global hud_theme
        hud_theme = (hud_theme + 1) % 2
        return
    if key in (b'l', b'L'):
        # toggle replay
        global replay_mode, replay_index
        if replay_mode:
            replay_mode = False
            replay_index = 0
        else:
            if replay_samples:
                replay_mode = True
                paused = False
                replay_index = 0
        return
    # customization and weather hotkeys
    global car_model_index, car_color_index, spoiler_enabled, decals_enabled, weather_mode
    if key in (b'm', b'M'):
        car_model_index = (car_model_index + 1) % len(car_models)
        return
    if key in (b'c', b'C'):
        car_color_index = (car_color_index + 1) % len(car_colors)
        return
    if key in (b'p', b'P'):
        spoiler_enabled = not spoiler_enabled
        return
    if key in (b'd', b'D'):
        decals_enabled = not decals_enabled
        return
    if key in (b'w', b'W'):
        modes = ["clear", "rain", "fog", "snow"]
        weather_mode = modes[(modes.index(weather_mode) + 1) % len(modes)]
        print("Weather:", weather_mode)
        return
    # Track nitro key (press)
    if key in (b'n', b'N'):
        keys_down.add(b'n')
        return

    

    # --- Movement fallback with WASD (only after countdown) ---
    if race_started:
        if key in (b'a', b'A'):
            keys_down.add(b'left')
        elif key in (b'd', b'D'):
            keys_down.add(b'right')
        elif key in (b'w', b'W'):
            keys_down.add(b'up')
        elif key in (b's', b'S'):
            keys_down.add(b'down')
    if race_finished:
        return




def keyboard_up(key, x, y):
    # Release nitro key
    if key in (b'n', b'N'):
        keys_down.discard(b'n')
    # --- Release WASD movement keys ---
    if key in (b'a', b'A'): keys_down.discard(b'left')
    if key in (b'd', b'D'): keys_down.discard(b'right')
    if key in (b'w', b'W'): keys_down.discard(b'up')
    if key in (b's', b'S'): keys_down.discard(b'down')


def special(key, x, y):
    # During countdown, block inputs
    if not race_started:
        return
    if key == GLUT_KEY_LEFT:
        keys_down.add(b'left')
    elif key == GLUT_KEY_RIGHT:
        keys_down.add(b'right')
    elif key == GLUT_KEY_UP:
        keys_down.add(b'up')
    elif key == GLUT_KEY_DOWN:
        keys_down.add(b'down')


def special_up(key, x, y):
    if key == GLUT_KEY_LEFT:
        keys_down.discard(b'left')
    elif key == GLUT_KEY_RIGHT:
        keys_down.discard(b'right')
    elif key == GLUT_KEY_UP:
        keys_down.discard(b'up')
    elif key == GLUT_KEY_DOWN:
        keys_down.discard(b'down')


# ------------------------ Init/Reset --------------------
def init_gl():
    glClearColor(0.5, 0.75, 0.95, 1.0)
    glEnable(GL_DEPTH_TEST)
    glDisable(GL_BLEND)
    glDisable(GL_FOG)


def reset():
    global car_s, car_speed, car_yaw_offset, laps, best_lap, lap_start_time, car_offset, health, next_checkpoint_index, ai_cars, race_started, countdown_start_time, race_start_time, lap_times, collision_flash, camera_shake,race_finished, winner, finish_time,lives, last_checkpoint_s,total_pause, paused_at, paused
    total_pause = 0.0
    paused_at = None
    paused = False
    race_finished = False
    winner = None
    finish_time = None
    car_s = 0.0
    car_speed = 0.0
    car_yaw_offset = 0.0
    car_offset = 0.0
    laps = 0
    best_lap = None
    lap_start_time = None
    health = 100.0
    lap_times = []
    next_checkpoint_index = 1
    lives = MAX_LIVES
    last_checkpoint_s = 0.0

    for obs in obstacles:
        obs["hit"] = False
    collision_flash = 0.0
    camera_shake = 0.0
    # Initialize AI cars: start slightly BEHIND the line and in lanes
    ai_cars = []
    lanes = [-3.5, -1.8, 0.0, 1.8, 3.5]  # left -> right
    GRID_ROWS = 2                         # rows behind the line (0 = same line)
    ROW_SPACING_S = 0.0                   # 0 => same s as player (on the line)

    for i in range(NUM_AI):
       row = i // len(lanes)            # 0,1,...
       col = i % len(lanes)
       s0 = (0.02 * (i + 1)) % 1.0  # a bit ahead of the line
       off = lanes[col]

       base_speed = 48.0 + 2.0 * math.sin(i * 1.7)
       color = (
          0.2 + 0.6 * ((i * 97) % 5) / 4.0,
          0.2 + 0.6 * ((i * 53) % 5) / 4.0,
          0.2 + 0.6 * ((i * 23) % 5) / 4.0,
       )
       react = 0.2 + 0.3 * ((i * 73) % 7) / 6.0
       acc_scale = 0.65 + 0.30 * ((i * 37) % 5) / 4.0

       ai_cars.append({
           "hit_cd": 0.0,
           "s": s0,
           "offset": off,
           "speed": 0.0,
           "base_speed": base_speed,
           "color": color,
           "laps": 0,
           "reaction": react,
           "acc": ACC_BASE * acc_scale,
           "mistake_timer": 0.0,
           "mistake_cooldown": 4.0 + (i % 5),
           "target_offset": off,
    })




def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGBA | GLUT_DEPTH)
    glutInitWindowSize(WIN_W, WIN_H)
    glutInitWindowPosition(100, 60)
    glutCreateWindow(b"MVP 3D Racing Prototype")

    init_gl()
    build_track()
    reset()
    load_best_lap()

    
    glutDisplayFunc(display)
    glutReshapeFunc(reshape)
    glutKeyboardFunc(keyboard)
    glutKeyboardUpFunc(keyboard_up)
    glutSpecialFunc(special)
    glutSpecialUpFunc(special_up)
    glutIdleFunc(lambda: glutPostRedisplay())

    glutMainLoop()


if __name__ == "__main__":
    main()
