"""All 2D overlay: crosshair, HUD fields, the exact control line and threat
legend, transient combat messages, the state banner, and the damage hit cue.

Every label is created once and only ever has its text/colour updated, so a
reset never spawns duplicate HUD nodes. Combat messages auto-clear on a timer
and sit above the centered crosshair so they never cover it or the incoming
attack shapes in the middle of the screen.
"""

from direct.gui.OnscreenText import OnscreenText
from panda3d.core import TextNode, CardMaker, TransparencyAttrib, NodePath

import theme as T
import geom


class Hud:
    def __init__(self, app):
        self.app = app
        a2d = app.aspect2d

        def label(pos, scale, color, align):
            return OnscreenText(text="", pos=pos, scale=scale, fg=color,
                                align=align, parent=a2d, mayChange=True)

        # top-left combat state
        self.hp_text = label((-1.72, 0.90), 0.07, T.COL_HUD, TextNode.ALeft)
        self.round_text = label((-1.72, 0.81), 0.055, T.COL_HUD, TextNode.ALeft)
        self.living_text = label((-1.72, 0.73), 0.055, T.COL_HUD, TextNode.ALeft)
        self.parry_text = label((-1.72, 0.65), 0.055, T.COL_HUD, TextNode.ALeft)
        self.dash_text = label((-1.72, 0.57), 0.055, T.COL_HUD, TextNode.ALeft)

        # threat legend, top-right, one colour per category (shape is the real cue)
        self.legend_lines = [
            label((1.72, 0.90), 0.055, T.COL_CYAN, TextNode.ARight),
            label((1.72, 0.82), 0.055, T.COL_MAGENTA, TextNode.ARight),
            label((1.72, 0.74), 0.055, T.COL_ORANGE, TextNode.ARight),
        ]
        for ln, txt in zip(self.legend_lines, T.LEGEND):
            ln.setText(txt)

        # control line, bottom center
        self.control_text = label((0.0, -0.93), 0.05, T.COL_HUD_DIM, TextNode.ACenter)
        self.control_text.setText(T.CONTROL_LINE)

        # messages, stacked above the crosshair (never over center)
        self.combat_text = label((0.0, 0.46), 0.09, T.COL_MSG, TextNode.ACenter)
        self.warn_text = label((0.0, 0.31), 0.085, T.COL_WARN, TextNode.ACenter)
        self.state_text = label((0.0, 0.12), 0.10, T.COL_HUD, TextNode.ACenter)

        # crosshair at exact screen center
        self.crosshair = geom.make_crosshair("crosshair", T.COL_CROSSHAIR)
        self.crosshair.reparentTo(a2d)

        # full-screen red hit cue in render2d (covers the whole frame)
        cm = CardMaker("hitcue")
        cm.setFrame(-1, 1, -1, 1)
        cm.setColor(T.COL_HIT_FLASH[0], T.COL_HIT_FLASH[1], T.COL_HIT_FLASH[2], 1.0)
        self.hitcue = NodePath(cm.generate())
        self.hitcue.reparentTo(app.render2d)
        self.hitcue.setTransparency(TransparencyAttrib.MAlpha)
        self.hitcue.setBin("fixed", 0)
        self.hitcue.setColorScale(1, 1, 1, 0.0)

        self._combat_t = 0.0
        self._cue_t = 0.0
        self._hit_t = 0.0
        self._fire_t = 0.0

    # ----------------------------------------------------------------- events
    def combat_msg(self, text):
        self.combat_text.setText(text)
        self._combat_t = T.COMBAT_MSG_TIME

    def set_state_msg(self, text):
        self.state_text.setText(text)

    def on_fire(self):
        self._fire_t = 0.05

    def on_hit(self):
        self._hit_t = 0.15

    def on_damage(self):
        self._cue_t = T.HIT_CUE_TIME

    # ----------------------------------------------------------------- per frame
    def update(self, dt):
        app = self.app
        player = app.player
        em = app.enemy_mgr

        self.hp_text.setText("HP: {}".format(max(0, player.hp)))
        idx = app.round_mgr.index
        self.round_text.setText("ROUND {}: {}".format(idx + 1, T.ROUND_NAMES[idx]))
        self.living_text.setText("ENEMIES: {}".format(em.living_count()))

        p_rem = player.parry_active + player.parry_cd
        self.parry_text.setText("PARRY: READY" if p_rem <= 0.0 else "PARRY: {:.1f}".format(p_rem))
        d_rem = player.dash_active + player.dash_cd
        self.dash_text.setText("DASH: READY" if d_rem <= 0.0 else "DASH: {:.1f}".format(d_rem))

        # warning message only while a zone is actually warning during play
        if app.round_mgr.state == "playing" and app.proj_mgr.has_active_warning():
            self.warn_text.setText(T.MSG_UNBLOCKABLE)
        else:
            self.warn_text.setText("")

        # transient combat message timer
        if self._combat_t > 0.0:
            self._combat_t -= dt
            if self._combat_t <= 0.0:
                self.combat_text.setText("")

        # red damage cue fade
        if self._cue_t > 0.0:
            self._cue_t -= dt
            self.hitcue.setColorScale(1, 1, 1, 0.42 * max(0.0, self._cue_t) / T.HIT_CUE_TIME)

        # crosshair feedback (hit marker / fire pulse)
        if self._hit_t > 0.0:
            self._hit_t -= dt
        if self._fire_t > 0.0:
            self._fire_t -= dt
        if self._hit_t > 0.0:
            self.crosshair.setColor(1.0, 0.5, 0.2, 1.0)
            self.crosshair.setScale(1.4)
        elif self._fire_t > 0.0:
            self.crosshair.setColor(T.COL_CROSSHAIR)
            self.crosshair.setScale(1.2)
        else:
            self.crosshair.setColor(T.COL_CROSSHAIR)
            self.crosshair.setScale(1.0)

    def reset(self):
        self.combat_text.setText("")
        self.warn_text.setText("")
        self.state_text.setText("")
        self._combat_t = 0.0
        self._cue_t = 0.0
        self._hit_t = 0.0
        self._fire_t = 0.0
        self.hitcue.setColorScale(1, 1, 1, 0.0)
        self.crosshair.setColor(T.COL_CROSSHAIR)
        self.crosshair.setScale(1.0)
