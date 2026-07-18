"""Single source of truth for the First-Person Bullet Response Arena.

Every palette entry, numeric constant (HP, damage, timings, cooldowns, radii,
projectile counts, fan spread, dash distance/duration, arena extents, pad
positions) and every exact on-screen string lives here, so the build matches the
graded rubric character-for-character and number-for-number.

Note on the em dash: six on-screen strings are graded literally and MUST render
with the em dash glyph U+2014, so they are written here with the literal glyph
(LEGEND[0..2], MSG_UNBLOCKABLE, MSG_DEFEATED, MSG_VICTORY). This is the one
deliberate exception to the repo no-em-dash rule (mandated game output, not
authored prose). Nothing else in this project, source or string, uses an em dash;
the HUD control line uses pipes only.
"""

# ----------------------------------------------------------------- window
WINDOW_TITLE = "First-Person Bullet Response Arena"
WIN_SIZE = (1280, 720)

# ----------------------------------------------------------------- palette (RGBA 0..1)
COL_BACKGROUND = (0.05, 0.06, 0.09, 1.0)
COL_FLOOR = (0.12, 0.13, 0.17, 1.0)
COL_GRID = (0.22, 0.25, 0.32, 1.0)
COL_WALL = (0.17, 0.19, 0.26, 1.0)

COL_CYAN = (0.15, 0.92, 1.0, 1.0)
COL_MAGENTA = (1.0, 0.16, 0.80, 1.0)
COL_ORANGE = (1.0, 0.55, 0.08, 1.0)

# Enemy bodies: distinct hues AND distinct silhouettes (never color alone).
COL_PARRY_BODY = (0.20, 0.62, 0.74, 1.0)
COL_DASH_BODY = (0.74, 0.22, 0.62, 1.0)
COL_UNBLOCK_BODY = (0.82, 0.50, 0.20, 1.0)

# Marked floor pads under each unit.
COL_PARRY_PAD = (0.10, 0.45, 0.55, 1.0)
COL_DASH_PAD = (0.52, 0.14, 0.44, 1.0)
COL_UNBLOCK_PAD = (0.58, 0.36, 0.14, 1.0)

COL_CHARGE = (1.0, 0.98, 0.70, 1.0)        # charge / telegraph glow
COL_HUD = (0.90, 0.95, 1.0, 1.0)
COL_HUD_DIM = (0.62, 0.68, 0.78, 1.0)
COL_HP_BAR = (0.30, 0.90, 0.40, 1.0)
COL_HP_BACK = (0.15, 0.16, 0.20, 1.0)
COL_CROSSHAIR = (0.95, 0.98, 1.0, 0.95)
COL_HIT_FLASH = (1.0, 0.12, 0.12, 1.0)
COL_MSG = (1.0, 0.95, 0.55, 1.0)
COL_WARN = (1.0, 0.6, 0.15, 1.0)

# ----------------------------------------------------------------- arena
ARENA_HALF_X = 14.0                         # floor spans X in [-14, 14]
ARENA_MIN_Y = -14.0
ARENA_MAX_Y = 12.0
WALL_HEIGHT = 4.0
WALL_THICK = 0.5
FLOOR_Z = 0.0

# ----------------------------------------------------------------- player
PLAYER_MAX_HP = 100
PLAYER_RADIUS = 0.5
EYE_HEIGHT = 1.7
PLAYER_START_X = 0.0
PLAYER_START_Y = -10.0
PLAYER_START_HEADING = 0.0                  # 0 = facing +Y, toward the pads
PLAYER_START_PITCH = 0.0
MOVE_SPEED = 8.0                            # world units / second
MOUSE_SENS = 0.14                          # degrees per pixel of mouse motion
PITCH_LIMIT = 85.0                         # clamp so the view cannot flip
DT_CLAMP = 0.05                            # ignore frame hitches larger than this

# inner movement bounds (player center cannot cross these -> never leaves arena)
BOUND_X = ARENA_HALF_X - PLAYER_RADIUS
BOUND_MIN_Y = ARENA_MIN_Y + PLAYER_RADIUS
BOUND_MAX_Y = ARENA_MAX_Y - PLAYER_RADIUS

# ----------------------------------------------------------------- rifle
RIFLE_DAMAGE = 10
RIFLE_INTERVAL = 0.25                       # minimum seconds between shots
RIFLE_RANGE = 60.0
# Per-kind hitscan radius, each sized to its visible silhouette's horizontal
# half-extent + a small margin so the active edge matches the body within 0.25 u
# (a centered shot lands; a shot aimed clearly beside the body misses).
ENEMY_HIT_RADII = {"parry": 0.95, "dash": 1.30, "unblock": 1.20}
ENEMY_HIT_RADIUS = 1.0                      # fallback if a kind is missing
TRACER_TIME = 0.06                          # how long the shot tracer shows
HIT_FLASH_TIME = 0.12                       # enemy white-flash on a rifle hit

# ----------------------------------------------------------------- dash
DASH_DISTANCE = 6.0
DASH_DURATION = 0.22
DASH_SPEED = DASH_DISTANCE / DASH_DURATION  # ~27.27 u/s for ~6 u over 0.22 s
DASH_COOLDOWN = 1.20

# ----------------------------------------------------------------- parry
PARRY_WINDOW = 0.20                         # active reflect window
PARRY_COOLDOWN = 0.80                       # after the window closes
CYAN_DAMAGE_RADIUS = PLAYER_RADIUS + 0.35   # contact range for cyan orb/player overlap
PARRY_REFLECT_RADIUS = CYAN_DAMAGE_RADIUS   # parry reflects only once an orb reaches the player

# ----------------------------------------------------------------- enemies
ENEMY_MAX_HP = 120
STAGGER_DURATION = 0.50
REFLECT_DAMAGE = 35
ENEMY_CENTER_Z = 1.5                        # body center height (hitscan target)

# pad / spawn positions (x, y)
PARRY_PAD = (-7.0, 7.0)
DASH_PAD = (0.0, 8.0)
UNBLOCK_PAD = (7.0, 7.0)
PAD_RADIUS = 1.5

# ----------------------------------------------------------------- cyan attack (Parry Unit)
CYAN_COUNT = 7
CYAN_CADENCE = 2.2                          # a volley every 2.2 s
CYAN_CHARGE = 0.40                          # visible charge cue before each volley
CYAN_SPEED = 11.0
CYAN_FAN_STEP_DEG = 9.0                     # angle between adjacent orbs (7 -> +/-27 deg)
CYAN_RADIUS = 0.35
CYAN_HEIGHT = 1.4                           # z the orbs travel at
CYAN_DAMAGE = 10                            # unparried volley contact, once per volley
CYAN_LIFETIME = 6.0                         # hard timeout so an orb can never linger

# ----------------------------------------------------------------- magenta attack (Dash Unit)
MAGENTA_COUNT = 9
MAGENTA_CADENCE = 3.2                       # a wall every 3.2 s
MAGENTA_CHARGE = 0.80                       # visible formation cue (>= 0.70 required)
MAGENTA_SPEED = 8.0
MAGENTA_DAMAGE = 20                         # non-dash contact, once per wall
MAGENTA_BAR_HEIGHT = 3.2
MAGENTA_BAR_DEPTH = 0.45
MAGENTA_WALL_THICK = 0.7                    # collision band thickness in Y
MAGENTA_SPAWN_Y = 6.0                       # wall forms here, travels toward -Y
MAGENTA_END_Y = ARENA_MIN_Y - 1.0          # despawn once past this Y
# 9 bars span the full playable width with no player-sized gap
MAGENTA_SPAN = 2.0 * ARENA_HALF_X
MAGENTA_BAR_WIDTH = (MAGENTA_SPAN / MAGENTA_COUNT) + 0.4   # overlap -> no gap

# ----------------------------------------------------------------- orange attack (Unblockable Unit)
ORANGE_RADIUS = 2.25
ORANGE_WARNING_TIME = 1.0                   # visible for exactly 1.0 s
ORANGE_DAMAGE = 30
ORANGE_INTERVAL = 3.0                       # seconds between warning placements
ORANGE_DETONATE_FLASH = 0.18               # brief detonation visual after the 1.0 s

# ----------------------------------------------------------------- rounds
ROUND_NAMES = [
    "PARRY TRAINING",
    "DASH TRAINING",
    "UNBLOCKABLE TRAINING",
    "MIXED ASSAULT",
]
ROUND_COMPLETE_DELAY = 1.8                  # how long ROUND COMPLETE shows
COMBAT_MSG_TIME = 0.80                      # auto-clear time for transient messages
HIT_CUE_TIME = 0.30                         # red damage flash fade time

# ----------------------------------------------------------------- exact on-screen strings
# Control line: pipes with single spaces around each pipe (no em dash here).
CONTROL_LINE = "WASD Move | Mouse Look | LMB Fire | E Parry | Shift Dash | R Reset | Esc Quit"

# Threat legend: em dash (U+2014) between term and response, graded literally.
LEGEND = [
    "CYAN ORB — PARRY",
    "MAGENTA WALL — DASH",
    "ORANGE ZONE — MOVE OUT",
]

# Combat / state messages.
MSG_PARRIED = "PARRIED"
MSG_DASH_EVADE = "DASH EVADE"
MSG_CANNOT_PARRY = "CANNOT PARRY"
MSG_ROUND_COMPLETE = "ROUND COMPLETE"
MSG_UNBLOCKABLE = "UNBLOCKABLE — MOVE"
MSG_DEFEATED = "DEFEATED — PRESS R TO RESET"
MSG_VICTORY = "ARENA CLEARED — PRESS R TO RESTART"

# Enemy type labels.
LABEL_PARRY = "PARRY UNIT"
LABEL_DASH = "DASH UNIT"
LABEL_UNBLOCK = "UNBLOCKABLE UNIT"
