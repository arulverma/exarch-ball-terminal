# Code review action items

Fix the two leaderboard fairness issues first. The remaining items cover display, performance, and maintainability. Validate changes by playing in a terminal and record what you observe. No automated test suite is planned.

To run the manual checks from the repository root:

```sh
PYTHONPATH=src python3 -m exarch_ball --windowed
```

## Leaderboard fairness

- [ ] **P2 — Keep resizing from clearing hazards in a ranked run.** The resize branch in [app.py](src/exarch_ball/app.py#L142) discards active walls, restages the last batch with a fresh two-second preview, and leaves the run's elapsed time and lives intact. A two-column resize cleared a released wall during the review. Decide how to preserve wall progress across a resize, or how to handle ranking if the run cannot be preserved fairly.
  - **Manual check:** Start Survival, wait for a wall to enter the arena, then resize repeatedly while keeping the arena playable. Also shrink below the playable minimum and restore the window. Confirm that resizing cannot repeatedly clear hazards while the same ranked run keeps accumulating time.
- [ ] **P2 — Keep ranked time in step with the simulation.** The game credits the full frame interval to the score but caps the simulation step at 25 ms in [app.py](src/exarch_ball/app.py#L174). In a deliberate stall, the HUD advanced 367 ms while the simulation advanced 25 ms. Define how to handle slow frames so the leaderboard doesn't credit time the player didn't have to survive.
  - **Manual check:** Introduce a brief stall during a run and compare the timer with wall movement and release timing. Confirm that the stall cannot add unplayed ranked time, that movement doesn't jump, and that the displayed time still matches the saved result.

## Display and performance

- [ ] **P3 — Keep all ten leaderboard ranks accessible.** The shared screen renderer in [render.py](src/exarch_ball/render.py#L200) drops rows that don't fit. A 12-row terminal showed ranks 1–5, while a 24-row terminal showed all ten. Add a way to reach the remaining ranks or make it clear when the window must be enlarged.
  - **Manual check:** Open both boards with **L** in a 12-row terminal, then enlarge it to 24 rows. Repeat at game over. Confirm ranks 1–10 are accessible and the back and quit controls remain usable.
- [ ] **P3 — Measure projectile work before optimizing it.** [waves.py](src/exarch_ball/waves.py#L55) recreates every moving ball and rebuilds its collision list even on a miss. The [frame update](src/exarch_ball/app.py#L269) can also check an unmoving player twice. Projectile movement and sprite rendering led CPU use in a large-arena profile, but the review did not establish a noticeable slowdown at ordinary sizes. If playtesting shows frame drops, try skipping redundant checks and rejecting distant walls before scanning individual balls.
  - **Manual check:** Play at normal and large terminal sizes through the paired-wall tiers. Compare responsiveness before and after any optimization, and check that projectiles still hit, clear the arena, and leave visible gaps as expected.

## Maintainability

- [ ] **P3 — Separate run timing and state from terminal layout as the loop evolves.** [play()](src/exarch_ball/app.py#L92) currently owns layout, input, clocks, spawning, hit effects, and drawing. Use the fairness fixes as an opportunity to separate those responsibilities while keeping one shared gameplay loop for both modes.
  - **Manual check:** Play both modes from the ready screen through game over. Confirm that High Score still offers stars, Survival remains time-only, and each mode saves to its own leaderboard.
