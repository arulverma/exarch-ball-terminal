# Exarch Ball: Terminal Survival

A small terminal survival game inspired by the ball phase of the Searing Exarch encounter in *Path of Exile*. Move a colored triangle through procedurally generated walls of incoming balls, find the gaps, and survive three hits.

This is an independent fan project created for learning and fun. It is not affiliated with or endorsed by Grinding Gear Games.

## Project status

The first milestone is a deliberately small vertical slice:

- render a bordered terminal arena;
- create and move a player triangle with the arrow keys;
- generate a wall of red balls from any arena edge;
- place mirrored openings and add more as difficulty rises;
- make each opening three or four projectile widths wide;
- stage a wall for two seconds before it moves inward.

The game includes three lives, collision feedback, and a local leaderboard.

## Controls

| Key | Action |
| --- | --- |
| Arrow keys or WASD | Hold to move, release to stop. Hold two directions to move diagonally. |
| `7`, `9`, `1`, `3` | Move up-left, up-right, down-left, or down-right with one key |
| `q` | Quit |

## Run locally

Open Terminal and change to the repository folder. Run the game directly from source with Python 3.9+ on macOS or Linux. The game uses the standard-library `curses` module.

```bash
PYTHONPATH=src python3 -m exarch_ball
```

Choose **H** for High Score or **T** for Survival. After you choose a mode, the arena waits at `00:00.000`. Move or press Space to start the clock and spawn the first wall.

Press **L** on the start menu to view both leaderboards. Press **B** to go back.

The game asks the terminal to maximize on launch and centers a square arena next to the run panel. Pass `--windowed` to keep the current window size. The game moves the star count and clock into the top border when the terminal is too narrow for the panel.

For independent held directions, use a terminal that reports key releases through the [Kitty keyboard protocol](https://sw.kovidgoyal.net/kitty/keyboard-protocol/), such as a compatible iTerm2 profile. Look for **Hold arrows** or **Hold** in the HUD. In iTerm2, enable **Apps can change how keys are reported** under **Settings → Profiles → Keys → General**. In **Taps** mode, the terminal reports individual presses and repeats. The diagonal number keys give you all four diagonals in that mode.

The triangle and balls use compact, one-character sprites at every window size. Sub-cell dots show movement between character positions. The arena uses the terminal's character proportions to match horizontal and vertical travel speeds and space side-wall projectiles more closely.

A hit freezes play for 150 ms, then the player blinks twice. The player is invincible throughout the freeze and both blinks. The hit cue plays on macOS through `afplay` or through `ffplay` where installed.

Waves start with one wall every three to five seconds. The bottom border shows the wall count and speed multiplier.

| Walls spawned | Wall speed | Survival | High Score | Extra openings per wall |
| --- | --- | --- | --- | --- |
| 1–9 | 1.0× | One wall | One wall | 0 |
| 10–14 | 1.1× | One wall | One wall | 0 |
| 15–19 | 1.2× | One wall | One wall | 0 |
| 20–24 | 1.3× | Two walls | One or two walls | 1 |
| 25–29 | 1.4× | Two walls | One or two walls | 1 |
| 30+ | 1.5× | Two walls | One or two walls | 2 |

The spawn delay is divided by the multiplier. Paired walls appear together on different sides and each counts toward the next threshold. Every new wall still previews for two seconds.

In High Score, the spawn that reaches 1.3× has a 30% chance of bringing in two walls. Each star collected after that unlock adds a random 10–20 percentage points, up to 80%. The star after reaching 80% pushes the chance to 100% for the rest of the run. Earlier stars don't affect these odds.

Player speed follows wall speed in both modes. In High Score, the first gold star appears after six seconds of play somewhere in the central half of the arena. Each pickup immediately spawns a new star, grants 750 ms of invincibility, and adds 0.05× to your speed up to 1.5×. Stars keep counting toward your score at the speed cap. The player blinks twice while walls keep moving. Survival uses only the wall-based speed increases. Look for **You** on the bottom border to see your current multiplier.

## Local leaderboard

Both modes show elapsed time in `MM:SS.mmm`. High Score also shows stars collected. The clock pauses during hit stop or while the arena is too small to play, and stops when the last life is lost.

Game over shows the current run above both leaderboards. Each shows ranks 1–10 and uses `--:--:--` for missing times. Press **B** to return to the start menu or **Q** to quit. High Score ranks stars first and uses longer survival to break ties. Survival ranks by longest time alone. Quitting an active run leaves both leaderboards as they were.

The game stores `leaderboard.json` for High Score and `survival-leaderboard.json` for Survival. On macOS, both files are in `~/Library/Application Support/Exarch Ball`. On Linux, they are in `~/.local/share/exarch-ball`. An absolute `XDG_DATA_HOME` puts both in its `exarch-ball` subdirectory.

## Manual playtest

1. With **Hold arrows** visible, hold Down and tap Right. Look for a brief down-right strafe followed by straight down travel. Try holding each of the four diagonal combinations, then release one arrow while keeping the other down.
2. Watch red walls form on different edges. Each opening spans three or four projectile widths. Check for a bonus center opening at 1.3× and 1.4×, and two extra mirrored openings at 1.5×.
3. Try dodging through a gap, then deliberately take a hit. Look for one life lost, a brief freeze, and two blinks, and listen for the impact sound. Try crossing another ball during the blinks. Take three hits to reach the game-over leaderboard. Check that movement keys leave it open, then press **B** to return to the start menu.
4. Launch the game again and press `q` during play to check that it returns to the terminal prompt.
5. Launch with `--windowed`. Resize the terminal and check that the arena stays square and centered. Shrink it until the resize message appears, then enlarge it again. The game should resume with the same lives and stage a fresh wave.
6. Watch the speed readout as walls accumulate. In Survival, check that every spawn from 1.3× onward brings two walls on different sides. In High Score, reach 1.3× and watch several spawns without collecting stars, then collect six more stars to guarantee the chance has reached 100% regardless of the rolls. Check that pairs become guaranteed and that the multiplier stays at 1.5× from wall 30 onward in both modes.
7. Steer onto a gold star as a wall approaches. Check that a new star appears immediately, **You** increases by 0.05×, and you can pass through projectiles during the brief blink window. At 1.5×, check that stars keep appearing and speed stays capped.
8. Choose a mode and wait several seconds before moving. Check that the clock stays at zero and no wall appears. Finish runs in both modes and check that each result lands on the corresponding board, using stars only in High Score. Narrow the window to check the compact HUD.
9. Press **L** on the start menu. Check that both boards show ranks 1–10 and that missing times appear as `--:--:--`. Press **B** to go back and check that browsing leaves saved scores unchanged.

Record what happened, what you expected, and how to repeat anything that felt off. Include the terminal size if it affected what you saw.

## Architecture

| Area | Module | Responsibility |
| --- | --- | --- |
| Arena model | `model.py` | Coordinates, bounds, and clamping |
| Character | `player.py` | Player creation and movement |
| Keyboard | `keyboard.py` | Arrow presses, releases, and legacy terminal input |
| Ball waves | `waves.py` | Random gap generation, staging, release, and travel |
| Speed stars | `collectibles.py` | Inner-arena placement and pickup distance |
| Window rendering | `render.py` | Draw the arena, player, balls, and status text |
| Game loop | `app.py` | Keyboard input, clocks, collisions, and orchestration |
| Leaderboard | `leaderboard.py` | Local score storage and ranking |

See [context.md](context.md) for product intent and current decisions, and [DESIGN.md](DESIGN.md) for the technical design.

## Roadmap

1. Validate player feel and procedural wave fairness.
2. Tune wave timing, movement speed, and collision feedback.
3. Polish presentation, accessibility options, and release packaging.
