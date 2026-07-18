"""Four-round state machine and the single reset path.

States: "playing" (combat runs), "round_complete" (ROUND COMPLETE banner before
the next round), "defeated" and "victory" (frozen end states that wait for R).
start_round() is the one place that clears the previous round's attacks, restores
the player to 100 HP / start pose / ready cooldowns, and spawns the round's units,
so both the between-round advance and the R reset reuse it and nothing duplicates.
"""

import theme as T


class RoundManager:
    def __init__(self, app):
        self.app = app
        self.index = 0
        self.state = "playing"
        self.transition_t = 0.0

    @property
    def last_round(self):
        return self.index >= len(T.ROUND_NAMES) - 1

    # ----------------------------------------------------------------- transitions
    def start_round(self, index):
        self.index = index
        self.state = "playing"
        self.transition_t = 0.0
        self.app.proj_mgr.clear()
        self.app.player.reset()
        self.app.enemy_mgr.spawn_for_round(index)
        self.app.hud.reset()

    def full_reset(self):
        """R from any state: rebuild the whole encounter from round one."""
        self.start_round(0)

    def advance(self):
        self.start_round(self.index + 1)

    # ----------------------------------------------------------------- per frame
    def update(self, dt):
        if self.state == "playing":
            self._update_playing(dt)
        elif self.state == "round_complete":
            self.transition_t -= dt
            if self.transition_t <= 0.0:
                self.advance()
        # "defeated" / "victory": frozen, waiting for R

    def _update_playing(self, dt):
        app = self.app
        if app.player.hp <= 0:
            self._enter_defeated()
            return

        app.player.update(dt, tick_defense=False)
        app.enemy_mgr.update(dt)
        app.proj_mgr.update(dt)
        app.proj_mgr.resolve()
        app.player.tick_defense(dt)

        if app.player.hp <= 0:
            self._enter_defeated()
            return

        if app.enemy_mgr.all_dead():
            if self.last_round:
                self._enter_victory()
            else:
                self._enter_round_complete()

    def _enter_round_complete(self):
        self.state = "round_complete"
        self.transition_t = T.ROUND_COMPLETE_DELAY
        self.app.proj_mgr.clear()
        self.app.hud.set_state_msg(T.MSG_ROUND_COMPLETE)

    def _enter_defeated(self):
        self.state = "defeated"
        self.app.proj_mgr.clear()
        self.app.hud.set_state_msg(T.MSG_DEFEATED)

    def _enter_victory(self):
        self.state = "victory"
        self.app.proj_mgr.clear()
        self.app.hud.set_state_msg(T.MSG_VICTORY)
