"""First-person player controller: look, move, dash, parry, and the rifle.

All timing is driven by the per-frame dt that main passes in, never by frame
counts, so cooldowns, the parry window and dash travel stay consistent from 30
to 144 FPS. The dash moves an exact ~6 world units by capping the final frame's
travel to the dash time that remains.
"""

import math

from panda3d.core import Vec3, NodePath, LineSegs

import theme as T
import geom


def _clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


class Player:
    def __init__(self, app):
        self.app = app
        # movement / look state
        self.x = T.PLAYER_START_X
        self.y = T.PLAYER_START_Y
        self.heading = T.PLAYER_START_HEADING
        self.pitch = T.PLAYER_START_PITCH
        self.hp = T.PLAYER_MAX_HP
        # input state (set once in main, mutated by key events)
        self.keys = {"w": False, "a": False, "s": False, "d": False, "fire": False}
        # cooldown timers (seconds remaining)
        self.dash_active = 0.0
        self.dash_cd = 0.0
        self.dash_dir = (0.0, 1.0)
        self.parry_active = 0.0
        self.parry_cd = 0.0
        self.parry_consumed = False         # one reflection per parry activation
        self.fire_cd = 0.0
        # mouse capture bookkeeping
        self._had_mouse = False
        # reusable feedback nodes
        self._tracer = None
        self._tracer_t = 0.0
        self._muzzle = geom.make_uv_sphere("muzzle", 0.06, T.COL_CHARGE, 8, 6)
        self._muzzle.reparentTo(app.camera)
        self._muzzle.setPos(0.18, 0.9, -0.18)
        self._muzzle.setLightOff()
        self._muzzle.hide()
        self._muzzle_t = 0.0

    # ----------------------------------------------------------------- reset
    def reset(self):
        self.x = T.PLAYER_START_X
        self.y = T.PLAYER_START_Y
        self.heading = T.PLAYER_START_HEADING
        self.pitch = T.PLAYER_START_PITCH
        self.hp = T.PLAYER_MAX_HP
        self.dash_active = 0.0
        self.dash_cd = 0.0
        self.dash_dir = (0.0, 1.0)
        self.parry_active = 0.0
        self.parry_cd = 0.0
        self.parry_consumed = False
        self.fire_cd = 0.0
        for k in self.keys:
            self.keys[k] = False
        self._clear_tracer()
        self._muzzle.hide()
        self._muzzle_t = 0.0
        self._had_mouse = False
        self.apply_camera()

    # ----------------------------------------------------------------- input
    def set_key(self, key, value):
        if key in self.keys:
            self.keys[key] = value

    def clear_movement_keys(self):
        for k in ("w", "a", "s", "d", "fire"):
            self.keys[k] = False

    @property
    def dash_ready(self):
        return self.dash_active <= 0.0 and self.dash_cd <= 0.0

    @property
    def parry_ready(self):
        return self.parry_active <= 0.0 and self.parry_cd <= 0.0

    @property
    def is_dashing(self):
        return self.dash_active > 0.0

    @property
    def is_parrying(self):
        return self.parry_active > 0.0

    def _can_act(self):
        round_mgr = getattr(self.app, "round_mgr", None)
        return round_mgr is None or round_mgr.state == "playing"

    def start_dash(self):
        if not self._can_act():
            return
        if not self.dash_ready:
            return
        self.dash_dir = self._move_dir(fallback_forward=True)
        self.dash_active = T.DASH_DURATION

    def start_parry(self):
        if not self._can_act():
            return
        if not self.parry_ready:
            return
        self.parry_active = T.PARRY_WINDOW
        self.parry_consumed = False

    # ----------------------------------------------------------------- helpers
    def _forward(self):
        h = math.radians(self.heading)
        return (-math.sin(h), math.cos(h))

    def _right(self):
        h = math.radians(self.heading)
        return (math.cos(h), math.sin(h))

    def _move_dir(self, fallback_forward=False):
        fx, fy = self._forward()
        rx, ry = self._right()
        dx = dy = 0.0
        if self.keys["w"]:
            dx += fx; dy += fy
        if self.keys["s"]:
            dx -= fx; dy -= fy
        if self.keys["d"]:
            dx += rx; dy += ry
        if self.keys["a"]:
            dx -= rx; dy -= ry
        mag = math.hypot(dx, dy)
        if mag > 1e-6:
            return (dx / mag, dy / mag)
        if fallback_forward:
            return (fx, fy)
        return (0.0, 0.0)

    def _apply_move(self, dx, dy):
        self.x = _clamp(self.x + dx, -T.BOUND_X, T.BOUND_X)
        self.y = _clamp(self.y + dy, T.BOUND_MIN_Y, T.BOUND_MAX_Y)

    # ----------------------------------------------------------------- per frame
    def update(self, dt, tick_defense=True):
        self._mouse_look()
        # movement: dash overrides normal walking
        if self.dash_active > 0.0:
            step = min(dt, self.dash_active)          # exact ~6 u over the dash time
            self._apply_move(self.dash_dir[0] * T.DASH_SPEED * step,
                             self.dash_dir[1] * T.DASH_SPEED * step)
        else:
            dx, dy = self._move_dir()
            self._apply_move(dx * T.MOVE_SPEED * dt, dy * T.MOVE_SPEED * dt)

        self._tick_timers(dt, tick_defense)
        self.apply_camera()

    def tick_defense(self, dt):
        self._tick_defense_timers(dt)

    def _tick_defense_timers(self, dt):
        # _EPS absorbs float residue so a window that should be N frames long is
        # never stretched to N+1 by a ~1e-17 leftover (keeps timing frame-stable).
        eps = 1e-9
        # dash window then cooldown
        if self.dash_active > 0.0:
            self.dash_active -= dt
            if self.dash_active <= eps:
                self.dash_active = 0.0
                self.dash_cd = T.DASH_COOLDOWN
        elif self.dash_cd > 0.0:
            self.dash_cd = max(0.0, self.dash_cd - dt)
        # parry window then cooldown
        if self.parry_active > 0.0:
            self.parry_active -= dt
            if self.parry_active <= eps:
                self.parry_active = 0.0
                self.parry_cd = T.PARRY_COOLDOWN
        elif self.parry_cd > 0.0:
            self.parry_cd = max(0.0, self.parry_cd - dt)

    def _tick_timers(self, dt, tick_defense=True):
        if tick_defense:
            self._tick_defense_timers(dt)
        # rifle: gated auto-fire while LMB held
        if self.fire_cd > 0.0:
            self.fire_cd = max(0.0, self.fire_cd - dt)
        if self.keys["fire"] and self.fire_cd <= 0.0:
            self._fire()
            self.fire_cd = T.RIFLE_INTERVAL
        # feedback timers
        if self._tracer_t > 0.0:
            self._tracer_t -= dt
            if self._tracer_t <= 0.0:
                self._clear_tracer()
        if self._muzzle_t > 0.0:
            self._muzzle_t -= dt
            if self._muzzle_t <= 0.0:
                self._muzzle.hide()

    def _mouse_look(self):
        app = self.app
        if app.headless:
            return
        if not app.mouseWatcherNode.hasMouse():
            # lost focus: drop held inputs so nothing is stuck on refocus
            self.clear_movement_keys()
            self._had_mouse = False
            return
        win = app.win
        cx = win.getXSize() // 2
        cy = win.getYSize() // 2
        md = win.getPointer(0)
        x, y = md.getX(), md.getY()
        if not self._had_mouse:
            win.movePointer(0, cx, cy)        # recenter, skip the first (large) delta
            self._had_mouse = True
            return
        if win.movePointer(0, cx, cy):
            self.heading = (self.heading - (x - cx) * T.MOUSE_SENS) % 360.0
            self.pitch = _clamp(self.pitch - (y - cy) * T.MOUSE_SENS,
                                -T.PITCH_LIMIT, T.PITCH_LIMIT)

    def apply_camera(self):
        self.app.camera.setPos(self.x, self.y, T.EYE_HEIGHT)
        self.app.camera.setHpr(self.heading, self.pitch, 0)

    # ----------------------------------------------------------------- rifle
    def _fire(self):
        app = self.app
        origin = app.camera.getPos(app.render)
        fwd = app.render.getRelativeVector(app.camera, Vec3(0, 1, 0))
        fwd.normalize()
        best_t = T.RIFLE_RANGE
        best_enemy = None
        for e in app.enemy_mgr.living():
            c = Vec3(e.x, e.y, T.ENEMY_CENTER_Z)
            oc = c - origin
            t = oc.dot(fwd)
            if t < 0 or t > T.RIFLE_RANGE:
                continue
            closest = origin + fwd * t
            if (closest - c).length() <= e.hit_radius and t < best_t:
                best_t = t
                best_enemy = e
        endpoint = origin + fwd * best_t
        self._show_tracer(origin + Vec3(0, 0, -0.12), endpoint)
        self._muzzle.show()
        self._muzzle_t = T.TRACER_TIME
        app.hud.on_fire()
        if best_enemy is not None:
            best_enemy.take_rifle_damage(T.RIFLE_DAMAGE)
            app.hud.on_hit()

    def _show_tracer(self, a, b):
        self._clear_tracer()
        ls = LineSegs("tracer")
        ls.setColor(1.0, 0.95, 0.6, 1.0)
        ls.setThickness(2.0)
        ls.moveTo(a)
        ls.drawTo(b)
        self._tracer = NodePath(ls.create())
        self._tracer.reparentTo(self.app.render)
        self._tracer.setLightOff()
        self._tracer_t = T.TRACER_TIME

    def _clear_tracer(self):
        if self._tracer is not None:
            self._tracer.removeNode()
            self._tracer = None
        self._tracer_t = 0.0

    # ----------------------------------------------------------------- damage
    def take_damage(self, amount):
        self.hp = max(0, self.hp - amount)
        self.app.hud.on_damage()
