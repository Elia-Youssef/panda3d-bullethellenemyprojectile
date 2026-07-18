"""Attack objects: cyan volley, magenta wall, orange zone, and reflected orbs.

Every object has a bounded lifetime (removed on impact, timeout, leaving the
arena, owner death, round change, reset, defeat or victory) and single-hit
bookkeeping so one volley / wall / detonation can damage the player only once.
The manager owns all attack nodes; clear() tears every one of them down, which
is what the round transitions and the R reset call.
"""

import math

from panda3d.core import TransparencyAttrib

import theme as T
import geom


def _dist(ax, ay, bx, by):
    return math.hypot(ax - bx, ay - by)


# --------------------------------------------------------------------- cyan orb
class CyanOrb:
    def __init__(self, mgr, volley, source, x, y, vx, vy):
        self.mgr = mgr
        self.volley = volley            # shared dict: {"hit": bool} for once-per-volley damage
        self.source = source            # firing enemy (reflection target)
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.reflected = False
        self.dead = False
        self.age = 0.0
        self.np = mgr.cyan_template.copyTo(mgr.app.render)
        self.np.setPos(x, y, T.CYAN_HEIGHT)
        self.np.setLightOff()

    def reflect(self):
        self.reflected = True
        e = self.source
        tx = e.x if e is not None else self.x
        ty = e.y if e is not None else (self.y + 1.0)
        dx, dy = tx - self.x, ty - self.y
        mag = math.hypot(dx, dy) or 1.0
        speed = T.CYAN_SPEED * 1.4
        self.vx, self.vy = dx / mag * speed, dy / mag * speed
        self.np.setColor(1.0, 1.0, 0.7, 1.0)
        self.np.setScale(1.25)

    def update(self, dt):
        if self.dead:
            return
        self.age += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.np.setPos(self.x, self.y, T.CYAN_HEIGHT)
        if (self.age > T.CYAN_LIFETIME or abs(self.x) > T.ARENA_HALF_X + 1.0 or
                self.y < T.ARENA_MIN_Y - 1.0 or self.y > T.ARENA_MAX_Y + 1.0):
            self.kill()

    def kill(self):
        if not self.dead:
            self.dead = True
            self.np.removeNode()


# --------------------------------------------------------------------- magenta wall
class MagentaWall:
    def __init__(self, mgr, source):
        self.mgr = mgr
        self.source = source
        self.y = T.MAGENTA_SPAWN_Y
        self.charge_t = T.MAGENTA_CHARGE
        self.charging = True
        self.moving = False
        self.consumed = False
        self.dead = False
        self.root = mgr.app.render.attachNewNode("magenta-wall")
        self.bars = []
        span = T.MAGENTA_SPAN
        n = T.MAGENTA_COUNT
        for i in range(n):
            cx = -T.ARENA_HALF_X + span * (i + 0.5) / n
            bar = mgr.magenta_template.copyTo(self.root)
            bar.setPos(cx, 0, 0)
            self.bars.append(bar)
        self.root.setTransparency(TransparencyAttrib.MAlpha)
        self.root.setPos(0, self.y, 0)
        self.root.setLightOff()
        self._set_alpha(0.45)        # dim while forming

    def _set_alpha(self, a):
        self.root.setColorScale(1, 1, 1, a)

    def update(self, dt):
        if self.dead:
            return
        if self.charging:
            self.charge_t -= dt
            # pulse so the forming wall is unmistakable
            pulse = 0.45 + 0.4 * (0.5 + 0.5 * math.sin(self.charge_t * 18.0))
            self._set_alpha(pulse)
            if self.charge_t <= 0.0:
                self.charging = False
                self.moving = True
                self._set_alpha(1.0)
            return
        if self.moving:
            self.y -= T.MAGENTA_SPEED * dt
            self.root.setPos(0, self.y, 0)
            if self.y < T.MAGENTA_END_Y:
                self.kill()

    def kill(self):
        if not self.dead:
            self.dead = True
            self.root.removeNode()
            self.bars = []


# --------------------------------------------------------------------- orange zone
class OrangeZone:
    def __init__(self, mgr, source, x, y):
        self.mgr = mgr
        self.source = source
        self.x, self.y = x, y          # locked to the sampled floor position
        self.warn_t = T.ORANGE_WARNING_TIME
        self.warning = True
        self.exploding = False
        self.explode_t = 0.0
        self.just_detonated = False
        self.dead = False
        self.root = mgr.app.render.attachNewNode("orange-zone")
        self.root.setPos(x, y, 0)
        self.disc = geom.make_disc("orange-fill", T.ORANGE_RADIUS, T.COL_ORANGE, 44, 0.02)
        self.disc.reparentTo(self.root)
        self.disc.setTransparency(TransparencyAttrib.MAlpha)
        self.disc.setColorScale(1, 1, 1, 0.22)
        self.ring = geom.make_ring("orange-ring", T.ORANGE_RADIUS, T.COL_ORANGE, 52, 0.16, 0.03)
        self.ring.reparentTo(self.root)
        self.ring.setTransparency(TransparencyAttrib.MAlpha)
        self.root.setLightOff()

    def update(self, dt):
        if self.dead:
            return
        if self.warning:
            self.warn_t -= dt
            frac = 1.0 - max(0.0, self.warn_t) / T.ORANGE_WARNING_TIME
            self.disc.setColorScale(1, 1, 1, 0.18 + 0.45 * frac)   # fills up as it nears detonation
            if self.warn_t <= 0.0:
                self.warning = False
                self.exploding = True
                self.explode_t = T.ORANGE_DETONATE_FLASH
                self.just_detonated = True
                self.disc.setColorScale(1, 1, 1, 0.85)
            return
        if self.exploding:
            self.explode_t -= dt
            if self.explode_t <= 0.0:
                self.kill()

    def kill(self):
        if not self.dead:
            self.dead = True
            self.root.removeNode()


# --------------------------------------------------------------------- manager
class ProjectileManager:
    def __init__(self, app):
        self.app = app
        self.cyan = []
        self.magenta = []
        self.orange = []
        # geometry templates (built once, copied per instance)
        self.cyan_template = geom.make_uv_sphere("cyan-orb", T.CYAN_RADIUS, T.COL_CYAN, 14, 9)
        self.cyan_template.setLightOff()
        self.magenta_template = geom.make_bar(
            "magenta-bar", T.MAGENTA_BAR_WIDTH, T.MAGENTA_BAR_HEIGHT, T.MAGENTA_BAR_DEPTH, T.COL_MAGENTA)
        self.magenta_template.setLightOff()

    # ----------------------------------------------------------------- spawns
    def spawn_cyan_volley(self, source):
        px, py = self.app.player.x, self.app.player.y
        bx, by = px - source.x, py - source.y
        mag = math.hypot(bx, by)
        # degenerate case (player exactly on the enemy): aim toward the player
        # start area (-Y) so the fan always has motion and cannot freeze in place.
        base = (bx / mag, by / mag) if mag > 1e-6 else (0.0, -1.0)
        volley = {"hit": False}
        half = (T.CYAN_COUNT - 1) / 2.0
        for i in range(T.CYAN_COUNT):
            ang = math.radians((i - half) * T.CYAN_FAN_STEP_DEG)
            ca, sa = math.cos(ang), math.sin(ang)
            dx = base[0] * ca - base[1] * sa
            dy = base[0] * sa + base[1] * ca
            orb = CyanOrb(self, volley, source, source.x, source.y,
                          dx * T.CYAN_SPEED, dy * T.CYAN_SPEED)
            self.cyan.append(orb)

    def spawn_magenta_wall(self, source):
        self.magenta.append(MagentaWall(self, source))

    def spawn_orange_zone(self, source):
        px, py = self.app.player.x, self.app.player.y
        self.orange.append(OrangeZone(self, source, px, py))

    def has_active_warning(self):
        return any(z.warning for z in self.orange)

    # ----------------------------------------------------------------- per frame
    def update(self, dt):
        for orb in self.cyan:
            orb.update(dt)
        for wall in self.magenta:
            wall.update(dt)
        for z in self.orange:
            z.update(dt)
        self.cyan = [o for o in self.cyan if not o.dead]
        self.magenta = [w for w in self.magenta if not w.dead]
        self.orange = [z for z in self.orange if not z.dead]

    def resolve(self):
        """Collision + single-hit resolution against the player and source enemies."""
        player = self.app.player
        hud = self.app.hud
        px, py = player.x, player.y

        # --- cyan orbs: parry-reflect, volley damage, reflected-hit-source
        for orb in self.cyan:
            if orb.dead:
                continue
            if orb.reflected:
                e = orb.source
                if e is not None and e.alive and _dist(orb.x, orb.y, e.x, e.y) <= e.hit_radius:
                    e.take_reflected_damage(T.REFLECT_DAMAGE)
                    orb.kill()
                continue
            d = _dist(orb.x, orb.y, px, py)
            if player.is_parrying and not player.parry_consumed and d <= T.PARRY_REFLECT_RADIUS:
                # one reflection per parry activation (no 35x7 stacking), and the
                # whole volley is neutralised so its other orbs cannot also damage.
                orb.reflect()
                orb.volley["hit"] = True
                player.parry_consumed = True
                hud.combat_msg(T.MSG_PARRIED)
                continue
            if d <= T.CYAN_DAMAGE_RADIUS:
                if not orb.volley["hit"]:
                    orb.volley["hit"] = True
                    player.take_damage(T.CYAN_DAMAGE)
                orb.kill()

        # --- magenta walls: dash evade vs 20 HP, parry never stops them
        for wall in self.magenta:
            if wall.consumed or wall.charging or not wall.moving:
                continue
            if abs(py - wall.y) <= (T.MAGENTA_WALL_THICK * 0.5 + T.PLAYER_RADIUS):
                wall.consumed = True
                if player.is_dashing:
                    hud.combat_msg(T.MSG_DASH_EVADE)
                else:
                    player.take_damage(T.MAGENTA_DAMAGE)
                    if player.is_parrying:
                        hud.combat_msg(T.MSG_CANNOT_PARRY)

        # --- orange detonation: 30 HP if still inside, ignores parry and dash
        for z in self.orange:
            if z.just_detonated:
                z.just_detonated = False
                if _dist(px, py, z.x, z.y) <= T.ORANGE_RADIUS:
                    player.take_damage(T.ORANGE_DAMAGE)
                    if player.is_parrying:
                        hud.combat_msg(T.MSG_CANNOT_PARRY)

    def drop_source(self, enemy):
        """Remove transient attacks owned by a defeated enemy."""
        for orb in self.cyan:
            if orb.source is enemy:
                orb.kill()
        for wall in self.magenta:
            if wall.source is enemy:
                wall.kill()
        for z in self.orange:
            if z.source is enemy:
                z.kill()
        self.cyan = [o for o in self.cyan if not o.dead]
        self.magenta = [w for w in self.magenta if not w.dead]
        self.orange = [z for z in self.orange if not z.dead]

    def clear(self):
        for orb in self.cyan:
            orb.kill()
        for wall in self.magenta:
            wall.kill()
        for z in self.orange:
            z.kill()
        self.cyan = []
        self.magenta = []
        self.orange = []
