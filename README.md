# First-Person Bullet Response Arena

A compact first-person bullet-hell combat game built with Panda3D. Fight through
four escalating rounds with an infinite-ammo hitscan rifle while identifying and
countering three distinct attack patterns: parry cyan projectile fans, dash
through magenta walls, and move out of orange danger zones.

The game is an original, self-contained Panda3D project. All runtime visuals are
generated in code from procedural geometry, flat colors, and built-in text. It
does not load external models, textures, audio, fonts, animations, or network
resources.

![First-Person Bullet Response Arena gameplay](docs/images/arena-overview.png)

## Features

- First-person mouse look with clamped pitch and a centered crosshair.
- Delta-time-based movement, combat timing, cooldowns, and attack scheduling.
- Three readable enemy types with different labels, silhouettes, and attacks.
- Four-round progression from individual training encounters to mixed combat.
- Complete defeat, victory, round-transition, and full-reset states.
- Bounded projectile lifetimes and reset-safe task, input, enemy, and HUD design.
- Procedural presentation with no third-party runtime assets.

## Requirements

- Python 3.10 or newer
- Panda3D 1.10.13 or newer

The current development environment uses Python 3.13.3 and Panda3D 1.10.16.
`panda3d>=1.10.13` is the only non-standard runtime dependency.

## Installation

Clone the repository and enter its directory:

```bash
git clone https://github.com/Elia-Youssef/panda3d-bullethellenemyprojectile.git
cd panda3d-bullethellenemyprojectile
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Or activate it on macOS or Linux:

```bash
source .venv/bin/activate
```

Install the dependency:

```bash
python -m pip install -r requirements.txt
```

## Run

Launch from the directory containing `main.py`:

```bash
python main.py
```

The game opens at 1280x720 in `PARRY TRAINING`. The normal cursor is hidden
during play and the application uses a first-person camera only.

## Controls

| Input | Action |
|---|---|
| W, A, S, D | Move across the arena floor |
| Mouse | Aim with first-person yaw and clamped vertical pitch |
| Left Mouse Button | Fire the hitscan rifle |
| E | Activate parry |
| Left Shift | Perform a directional dash |
| R | Reset the complete encounter to round one |
| Esc | Exit cleanly |

Walking and dashing stop at the arena perimeter. A dash follows the current
movement input or uses the camera-forward direction when no movement key is
held.

## Player and weapon

- The player starts every round with 100 HP and does not regenerate health
  during the round.
- The rifle has infinite ammunition, deals 10 HP per valid centered hit, and
  fires no faster than once every 0.25 seconds.
- Missed shots do not change enemy health.
- There is no ammunition counter, reload, alternate fire, weapon switching, or
  weapon pickup system.
- Every enemy starts with 120 HP and displays its type and current health.
- An enemy at 0 HP stops attacking and enters a clearly defeated state.

## Defensive abilities

### Parry

Press E to open a 0.20-second parry window. After the active window closes, the
ability has a 0.80-second cooldown. Contact with a cyan orb during the active
window reflects one projectile toward its source, deals 35 HP to that enemy,
and causes a visible 0.50-second stagger. An empty or mistimed parry deals no
damage and creates no reflection.

### Dash

Press Left Shift to move approximately 6 world units over 0.22 seconds. The
ability then has a 1.20-second cooldown. Active dash immunity applies to the
magenta wall attack only. Dash movement can reposition the player away from an
orange zone, but it does not prevent orange damage if the player remains inside
the zone when it detonates.

## Enemy attack patterns

| Enemy | Attack | Timing | Player damage | Correct response |
|---|---|---:|---:|---|
| `PARRY UNIT` | Fan of 7 cyan spheres | 0.40 s charge, every 2.2 s | 10 HP once per volley | Parry a contacting orb |
| `DASH UNIT` | Wall of 9 magenta bars | 0.80 s formation, every 3.2 s | 20 HP once per wall | Dash through the wall |
| `UNBLOCKABLE UNIT` | Fixed orange zone with 2.25-unit radius | Exactly 1.0 s warning | 30 HP | Leave the marked area |

The attack classes do not rely on color alone. Cyan attacks are spherical,
magenta attacks form a wide wall, and orange attacks use a floor warning zone.
Each source enemy also has a distinct label and procedural silhouette.

## Screenshots

| Cyan projectile fan | Magenta wall |
|---|---|
| ![Cyan projectile fan approaching the player](docs/images/cyan-volley.png) | ![Magenta wall spanning the arena](docs/images/magenta-wall.png) |

| Orange warning zone | Defeat state |
|---|---|
| ![Orange warning zone locked to the arena floor](docs/images/orange-warning.png) | ![Defeat state waiting for a complete reset](docs/images/defeat.png) |

## Round progression

The encounter runs in this order:

1. `PARRY TRAINING`
2. `DASH TRAINING`
3. `UNBLOCKABLE TRAINING`
4. `MIXED ASSAULT`

The first three rounds teach one response at a time. `MIXED ASSAULT` spawns all
three enemy types, each operating independently. Defeating one enemy stops only
that enemy's future attacks.

After a non-final clear, the game displays a round-complete message before the
next encounter. A new round restores 100 HP, the original player position and
view, ready parry and dash states, and fresh attack timers. It also clears all
projectiles, telegraphs, warning zones, reflected shots, and temporary messages
from the previous round.

At 0 player HP, combat stops at a persistent defeat state and waits for R. When
all enemies in the final round are defeated, combat stops at a persistent
victory state and also waits for R.

R uses one complete reset path from normal play, a round transition, defeat, or
victory. It restores round one, player and enemy health, positions, view,
cooldowns, HUD state, and attack schedules after clearing active combat objects.

## Project structure

```text
main.py           Panda3D application, arena, input bindings, and update task
theme.py          Gameplay constants, palette, labels, and messages
geom.py           Procedural geometry builders
player.py         First-person movement, rifle, parry, and dash logic
projectiles.py    Cyan, magenta, orange, and reflected attack objects
enemies.py        Enemy visuals, health, scheduling, stagger, and defeat logic
rounds.py         Four-round state machine and complete reset path
hud.py            HUD fields, crosshair, combat messages, and hit feedback
Config.prc        Window title, resolution, and disabled audio backend
requirements.txt  Panda3D runtime dependency
README.md         Installation, gameplay, verification, and project notes
docs/images/      Curated public gameplay screenshots
```

## Automated verification

In the current development checkout, the QA harness is stored beside the
distributable project. Run these commands from the directory containing
`main.py`:

```bash
python -B ../tests/test_static.py
python -B ../tests/test_logic.py
python -B ../tests/smoke_launch.py
python -B ../tests/onscreen_run.py
```

The static suite checks configuration, dependencies, procedural-asset rules,
required values, text hygiene, and core wiring. The logic suite boots the real
application offscreen and exercises damage, cooldowns, attack timing, round
progression, end states, repeated resets, frame-rate independence, wall bounds,
and bounded scene-node growth. The smoke suite drives a complete encounter,
victory, defeat, and repeated resets. The onscreen check opens the real window
briefly and exits automatically.

The tests currently use the source-workspace layout. Before publishing them in a
flattened standalone repository, their project-path resolution must be adapted
to the public `tests/` layout.

## Manual stability checklist

1. Move into every wall and corner, then dash into each wall from straight and
   angled approaches. Confirm the player remains inside the arena.
2. Fire at and away from an enemy. Confirm 10 HP hits, harmless misses, visible
   feedback, and the 0.25-second firing interval.
3. Successfully and unsuccessfully parry cyan attacks.
4. Successfully dash through a magenta wall, then test normal and parrying
   contact.
5. Escape an orange zone with normal movement, then verify parry and dash do not
   block a detonation while still inside.
6. Complete all four rounds and verify the round-transition and victory states.
7. Reach defeat and confirm the game waits for R.
8. Reset repeatedly from normal play, a transition, defeat, and victory.
9. Press Esc and confirm the window closes without a traceback or lingering
   process.

## Assets and originality

All runtime geometry, interface elements, and text are generated by the source
code. The project contains no third-party runtime assets and does not reproduce
commercial game names, characters, locations, logos, or interface elements.

The task documentation names `First Person Bullet Arena.png` as a visual
reference only. That image is not included, imported, loaded, displayed, or used
as a runtime asset, and the arena and HUD are not traced from it. Reviewed
documentation screenshots are stored under `docs/images/`; they are not runtime
dependencies.

## Scope and limitations

This project intentionally focuses on one desktop first-person arena. It does
not include jumping, crouching, melee combat, additional weapons, ammunition,
reloads, pickups, inventory, upgrades, bosses, procedural levels, additional
enemy categories, multiplayer, save/load, dialogue, quests, narrative systems,
sound effects, or music.

## License

This project is available under the [MIT License](LICENSE).
