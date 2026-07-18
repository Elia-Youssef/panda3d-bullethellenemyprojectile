"""The three enemy units and the manager that spawns them per round.

Each unit has a visibly different primitive silhouette (Parry = upright diamond,
Dash = wide slab, Unblockable = cone), a billboarded type label, a numeric +
bar health indicator, a charge/telegraph glow, and a per-type attack scheduler.
Attacks are timed off the dt passed in, so cadence holds across frame rates.
A reflected cyan orb deals 35 HP and a 0.50 s stagger that pauses the unit.
"""

from panda3d.core import TextNode, CardMaker, TransparencyAttrib, NodePath

import theme as T
import geom


def _bar_card(name, width, height, color):
    """Left-anchored unit bar (x in [0, width]) in the local X-Z plane."""
    cm = CardMaker(name)
    cm.setFrame(0.0, width, -height * 0.5, height * 0.5)
    cm.setColor(color[0], color[1], color[2], color[3])
    return NodePath(cm.generate())


class Enemy:
    def __init__(self, app, kind, x, y):
        self.app = app
        self.kind = kind                 # "parry" | "dash" | "unblock"
        self.x, self.y = x, y
        self.hp = T.ENEMY_MAX_HP
        self.alive = True
        self.hit_radius = T.ENEMY_HIT_RADII.get(kind, T.ENEMY_HIT_RADIUS)
        self.cooldown = self._cadence()
        self.glow_t = 0.0
        self.stagger_t = 0.0
        self.flash_t = 0.0

        self.root = app.render.attachNewNode("enemy-" + kind)
        self.root.setPos(x, y, 0)
        self._build_body()
        self._build_header()
        self._build_glow()

    # ----------------------------------------------------------------- build
    def _cadence(self):
        if self.kind == "parry":
            return T.CYAN_CADENCE
        if self.kind == "dash":
            return T.MAGENTA_CADENCE
        return T.ORANGE_INTERVAL

    def _build_body(self):
        if self.kind == "parry":
            self.body = geom.make_octahedron("parry-body", 0.85, 0.85, 1.5, T.COL_PARRY_BODY)
            self.body.setZ(1.6)
            self.label_text = T.LABEL_PARRY
        elif self.kind == "dash":
            self.body = geom.make_box("dash-body", 2.4, 0.7, 2.4, T.COL_DASH_BODY)
            self.body.setZ(1.3)
            self.label_text = T.LABEL_DASH
        else:
            self.body = geom.make_cone("unblock-body", 1.1, 2.8, T.COL_UNBLOCK_BODY)
            self.body.setZ(0.0)
            self.label_text = T.LABEL_UNBLOCK
        self.body.reparentTo(self.root)
        self.body.setLightOff()

    def _build_header(self):
        self.header = self.root.attachNewNode("header")
        self.header.setPos(0, 0, 3.7)
        self.header.setBillboardAxis()
        self.header.setLightOff()
        self.header.setTransparency(TransparencyAttrib.MAlpha)
        self.header.setBin("fixed", 20)
        self.header.setDepthTest(False)
        self.header.setDepthWrite(False)

        tn = TextNode("type")
        tn.setText(self.label_text)
        tn.setAlign(TextNode.ACenter)
        tn.setTextColor(0.95, 0.97, 1.0, 1.0)
        tn.setCardColor(0.0, 0.0, 0.0, 0.55)
        tn.setCardAsMargin(0.25, 0.25, 0.12, 0.12)
        self.label_np = self.header.attachNewNode(tn)
        self.label_np.setScale(0.50)
        self.label_np.setPos(0, 0, 0.7)

        self.hpnum = TextNode("hpnum")
        self.hpnum.setAlign(TextNode.ACenter)
        self.hpnum.setTextColor(0.95, 0.97, 1.0, 1.0)
        self.hpnum_np = self.header.attachNewNode(self.hpnum)
        self.hpnum_np.setScale(0.42)
        self.hpnum_np.setPos(0, 0, -0.62)

        self._bar_w = 2.2
        back = _bar_card("hpback", self._bar_w, 0.32, T.COL_HP_BACK)
        back.reparentTo(self.header)
        back.setPos(-self._bar_w * 0.5, 0, 0)
        back.setTransparency(TransparencyAttrib.MAlpha)
        self.hp_front = _bar_card("hpfront", self._bar_w, 0.28, T.COL_HP_BAR)
        self.hp_front.reparentTo(self.header)
        self.hp_front.setPos(-self._bar_w * 0.5, 0, 0)
        self.hp_front.setY(-0.01)
        self._refresh_health()

    def _build_glow(self):
        self.glow = geom.make_uv_sphere("glow", 1.4, T.COL_CHARGE, 12, 8)
        self.glow.reparentTo(self.root)
        self.glow.setZ(1.5)
        self.glow.setLightOff()
        self.glow.setTransparency(TransparencyAttrib.MAlpha)
        self.glow.setColorScale(1, 1, 1, 0.0)

    # ----------------------------------------------------------------- health
    def _refresh_health(self):
        frac = max(0.0, self.hp / float(T.ENEMY_MAX_HP))
        self.hp_front.setSx(frac)
        self.hpnum.setText("{} / {}".format(max(0, self.hp), T.ENEMY_MAX_HP))

    def take_rifle_damage(self, amount):
        if not self.alive:
            return
        self.hp -= amount
        self.flash_t = T.HIT_FLASH_TIME
        self._refresh_health()
        if self.hp <= 0:
            self._die()

    def take_reflected_damage(self, amount):
        if not self.alive:
            return
        self.hp -= amount
        self.stagger_t = T.STAGGER_DURATION
        self._refresh_health()
        if self.hp <= 0:
            self._die()

    def _die(self):
        self.alive = False
        self.hp = 0
        self._refresh_health()
        self.glow.setColorScale(1, 1, 1, 0.0)
        self.body.setColorScale(0.32, 0.32, 0.36, 1.0)
        self.body.setSz(0.3)               # collapsed: unmistakable defeated state
        self.label_np.setColorScale(0.6, 0.6, 0.6, 1.0)
        self.app.proj_mgr.drop_source(self)

    # ----------------------------------------------------------------- per frame
    def update(self, dt):
        if not self.alive:
            return
        # rifle hit flash
        if self.flash_t > 0.0:
            self.flash_t -= dt
            f = 1.0 + 1.6 * max(0.0, self.flash_t) / T.HIT_FLASH_TIME
            self.body.setColorScale(f, f, f, 1.0)
            if self.flash_t <= 0.0:
                self.body.setColorScale(1, 1, 1, 1)

        if self.stagger_t > 0.0:
            self.stagger_t -= dt
            self.body.setR(12.0)            # visible interrupt
            self.glow.setColorScale(1, 1, 1, 0.0)
            if self.stagger_t <= 0.0:
                self.body.setR(0.0)
            return

        self.cooldown -= dt
        telegraph = False
        if self.kind == "parry":
            telegraph = self.cooldown <= T.CYAN_CHARGE
            if self.cooldown <= 0.0:
                self.app.proj_mgr.spawn_cyan_volley(self)
                self.cooldown = T.CYAN_CADENCE
        elif self.kind == "dash":
            if self.glow_t > 0.0:
                self.glow_t -= dt
            telegraph = self.glow_t > 0.0
            if self.cooldown <= 0.0:
                self.app.proj_mgr.spawn_magenta_wall(self)
                self.cooldown = T.MAGENTA_CADENCE
                self.glow_t = T.MAGENTA_CHARGE
                telegraph = True
        else:  # unblock
            if self.glow_t > 0.0:
                self.glow_t -= dt
            telegraph = self.glow_t > 0.0
            if self.cooldown <= 0.0:
                self.app.proj_mgr.spawn_orange_zone(self)
                self.cooldown = T.ORANGE_INTERVAL
                self.glow_t = T.ORANGE_WARNING_TIME
                telegraph = True

        self.glow.setColorScale(1, 1, 1, 0.45 if telegraph else 0.0)

    def destroy(self):
        self.root.removeNode()


class EnemyManager:
    # which unit kinds spawn in each round, and at which pad
    _PADS = {"parry": T.PARRY_PAD, "dash": T.DASH_PAD, "unblock": T.UNBLOCK_PAD}
    _ROUNDS = [["parry"], ["dash"], ["unblock"], ["parry", "dash", "unblock"]]

    def __init__(self, app):
        self.app = app
        self.enemies = []

    def spawn_for_round(self, index):
        self.clear()
        for kind in self._ROUNDS[index]:
            px, py = self._PADS[kind]
            self.enemies.append(Enemy(self.app, kind, px, py))

    def living(self):
        return [e for e in self.enemies if e.alive]

    def living_count(self):
        return sum(1 for e in self.enemies if e.alive)

    def all_dead(self):
        return self.living_count() == 0

    def update(self, dt):
        for e in self.enemies:
            e.update(dt)

    def clear(self):
        for e in self.enemies:
            e.destroy()
        self.enemies = []
