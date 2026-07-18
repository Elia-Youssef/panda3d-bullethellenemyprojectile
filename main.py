"""First-Person Bullet Response Arena - a compact Panda3D bullet-hell FPS.

Launch:  python main.py

One infinite-ammo hitscan rifle and three readable enemy attack categories, each
needing a different defensive response (parry the cyan fan, dash the magenta wall,
move out of the orange zone) across four rounds, behind a fixed HUD with explicit
defeat / victory / reset states. Every visual is generated from Panda3D primitives,
flat colors and built-in text; no external models, textures, sounds, or fonts.

Controls:
    WASD          move on the floor
    Mouse         look (yaw + clamped pitch)
    LMB           fire the rifle (10 HP / hit, max once / 0.25 s)
    E             parry (0.20 s window, 0.80 s cooldown) - reflects cyan orbs
    Left Shift    dash (~6 units / 0.22 s, 1.20 s cooldown) - i-frames vs the magenta wall
    R             reset the whole encounter to round one
    Esc           quit
"""

import os

from panda3d.core import (
    loadPrcFile, Filename, ConfigVariableString, ClockObject,
    WindowProperties, TextNode, TransparencyAttrib,
)

# Load Config.prc (title / size / null audio) before the window opens.
_HERE = os.path.dirname(os.path.abspath(__file__))
_PRC = os.path.join(_HERE, "Config.prc")
if os.path.exists(_PRC):
    loadPrcFile(Filename.fromOsSpecific(_PRC))

from direct.showbase.ShowBase import ShowBase

import theme as T
import geom
from player import Player
from projectiles import ProjectileManager
from enemies import EnemyManager
from hud import Hud
from rounds import RoundManager


def _is_headless():
    return ConfigVariableString("window-type", "onscreen").getValue() == "offscreen"


class BulletArena(ShowBase):
    def __init__(self):
        super().__init__()
        self.headless = _is_headless()

        self.setBackgroundColor(*T.COL_BACKGROUND)
        self.disableMouse()                     # we drive the camera ourselves
        self.camLens.setFov(70)
        self.camLens.setNear(0.1)
        if not self.headless:
            props = WindowProperties()
            props.setCursorHidden(True)
            self.win.requestProperties(props)

        self._build_arena()

        # subsystems (all reference this app; created once, never duplicated)
        self.hud = Hud(self)
        self.proj_mgr = ProjectileManager(self)
        self.enemy_mgr = EnemyManager(self)
        self.player = Player(self)
        self.round_mgr = RoundManager(self)

        self._bind_inputs()
        self.clock = ClockObject.getGlobalClock()
        self.taskMgr.add(self._update, "main-update")

        self.round_mgr.start_round(0)

    # ----------------------------------------------------------------- world
    def _build_arena(self):
        floor = geom.make_floor("floor", T.ARENA_HALF_X, T.ARENA_MIN_Y, T.ARENA_MAX_Y, T.COL_FLOOR)
        floor.reparentTo(self.render)
        grid = geom.make_grid("grid", T.ARENA_HALF_X, T.ARENA_MIN_Y, T.ARENA_MAX_Y, T.COL_GRID, 2.0)
        grid.reparentTo(self.render)
        walls = geom.make_walls("walls", T.ARENA_HALF_X, T.ARENA_MIN_Y, T.ARENA_MAX_Y,
                                T.WALL_HEIGHT, T.WALL_THICK, T.COL_WALL)
        walls.reparentTo(self.render)
        self._build_pad(T.PARRY_PAD, T.COL_PARRY_PAD, T.LABEL_PARRY)
        self._build_pad(T.DASH_PAD, T.COL_DASH_PAD, T.LABEL_DASH)
        self._build_pad(T.UNBLOCK_PAD, T.COL_UNBLOCK_PAD, T.LABEL_UNBLOCK)

    def _build_pad(self, pos, color, label):
        disc = geom.make_disc("pad", T.PAD_RADIUS, color, 36, 0.015)
        disc.reparentTo(self.render)
        disc.setPos(pos[0], pos[1], 0)
        ring = geom.make_ring("pad-ring", T.PAD_RADIUS, color, 40, 0.12, 0.02)
        ring.reparentTo(self.render)
        ring.setPos(pos[0], pos[1], 0)
        # low billboarded pad label so every pad is identified, enemy present or not
        tn = TextNode("pad-label")
        tn.setText(label)
        tn.setAlign(TextNode.ACenter)
        tn.setTextColor(0.9, 0.94, 1.0, 1.0)
        tn.setCardColor(0.0, 0.0, 0.0, 0.45)
        tn.setCardAsMargin(0.2, 0.2, 0.1, 0.1)
        np = self.render.attachNewNode("pad-label-node")
        np.setPos(pos[0], pos[1], 0.7)
        np.setBillboardAxis()
        np.setTransparency(TransparencyAttrib.MAlpha)
        np.setLightOff()
        np.setBin("fixed", 10)
        np.setDepthWrite(False)
        lbl = np.attachNewNode(tn)
        lbl.setScale(0.55)

    # ----------------------------------------------------------------- input
    def _bind_inputs(self):
        for key in ("w", "a", "s", "d"):
            self.accept(key, self.player.set_key, [key, True])
            self.accept(key + "-up", self.player.set_key, [key, False])
        self.accept("mouse1", self.player.set_key, ["fire", True])
        self.accept("mouse1-up", self.player.set_key, ["fire", False])
        self.accept("e", self.player.start_parry)
        self.accept("lshift", self.player.start_dash)
        self.accept("shift", self.player.start_dash)
        self.accept("r", self.round_mgr.full_reset)
        self.accept("escape", self.userExit)

    # ----------------------------------------------------------------- frame
    def _update(self, task):
        dt = self.clock.getDt()
        if dt > T.DT_CLAMP:
            dt = T.DT_CLAMP
        self.round_mgr.update(dt)
        self.hud.update(dt)
        return task.cont


def main():
    BulletArena().run()


if __name__ == "__main__":
    main()
