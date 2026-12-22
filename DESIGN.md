# Technical design

## Design goals

1. Keep movement and wave rules separate from input and drawing.
2. Make wave fairness an explicit invariant rather than a rendering accident.
3. Keep the main loop readable enough to tune during playtesting.
4. Prefer standard-library tools until the prototype proves it needs more.

## Runtime flow

```text
keyboard input -> player movement -> clocks and wave state -> collisions -> render frame
```

The application loop is the coordinator. It reads a key, advances time-dependent wave state, resolves collisions, and asks the renderer to redraw the latest model. Model modules never call `curses`.

The mode menu selects which scoring and collectible rules the shared loop uses. A ready state holds both gameplay clocks at zero. The first movement input or Space starts wall scheduling and enables simulation.

## Coordinate system

`Position(row, column)` is the shared coordinate type. The terminal border occupies row `0`, row `height - 1`, column `0`, and column `width - 1`. All player and ball positions must remain inside that border while active.

Sprites have continuous row and column coordinates measured from their top-left corner. The player stays within the border. Rendering samples each one-character sprite on a two-by-four dot grid, and collisions use the continuous positions.

## Window rendering

`render_window()` redraws one complete frame:

1. clear the previous frame;
2. draw a border;
3. draw every active ball;
4. draw the player last so its location remains legible;
5. draw lives and controls in the top border;
6. refresh the terminal.

Rendering is stateless. The model remains authoritative.

The launcher sends a maximize request unless started with `--windowed`. The game centers the square viewport and its run panel. If a playable square and panel cannot fit side by side, the star count and clock move to the top border. It waits if the viewport would be smaller than 30 columns or 18 rows. After a resize, it keeps the lives counter and the player's relative position, then stages a fresh wave sized to the new edge.

## Player component

The player moves at a base speed of 20 character widths per second on screen. Vertical travel accounts for character height and diagonals are normalized to the same speed as straight travel. Releasing the final arrow stops movement on the next update.

The keyboard adapter requests press and release events for both arrows and text keys. It tracks each key independently and combines the directions that are held, so releasing one key leaves other keys active. A press and release received in the same poll still contributes its brief chord to that update. It clears held keys on terminal focus loss. Terminals that report only presses support one-key diagonals and combine perpendicular taps received together.

The movement multiplier follows wall speed in both modes. High Score adds 0.05× per collected star, capped at 1.5×. Its stars spawn within the middle half of the arena on each axis, clear of the player's immediate position. The first star appears six seconds into play. Each pickup replaces the star in the same update, including at the speed cap. Survival skips star spawning and uses only wall speed.

## Ball-wave component

`WaveFactory` receives a random number generator. For each wave it:

1. chooses or accepts a side;
2. enumerates every playable coordinate on that edge;
3. divides the first half into two or three baseline bands, depending on the edge length;
4. places one random opening three or four projectile widths wide in each band and reflects it onto the other half. At 1.3× and 1.4× it also cuts a central opening. At 1.5× it adds one band to each half instead. A ball separates neighboring openings;
5. creates a ball at every remaining edge coordinate;
6. records a release time two seconds after staging.

The generated `Wave` owns its balls and state. After release, projectiles move inward by a distance proportional to elapsed time. The terminal reports its character width and height. Vertical travel and spacing between balls in side walls both use the width-to-height ratio so the balls are evenly spaced on screen. The fallback assumes a character is twice as tall as it is wide. Balls that leave the arena are removed.

## Timing model

The prototype uses three clocks:

- spawn interval: a random 3.0–5.0 seconds divided by the current difficulty multiplier;
- stage duration: 2.0 seconds;
- ball travel: one projectile width per 0.12 seconds at 1.0×, scaled by the same multiplier.

The multiplier is 1.0× through wall nine, 1.1× at wall ten, and increases by 0.1× every five walls until 1.5× at wall 30. It applies to every moving wall. The shared loop asks `WallSpawnPolicy` for one or two walls using the speed tier the next wall would reach, so wall 20 can already be part of a pair. A pair uses two distinct sides and both walls count toward difficulty. A resize re-stages the last batch without changing its size, wall count, multiplier, or pairing odds.

Survival always pairs walls from 1.3× onward. High Score starts at 30% on that same spawn and rolls once per new batch. Its per-run policy adds a fresh random 10–20 percentage points for each star collected after the unlock, clamping to 80%. A later pickup when already at 80% sets the chance to 100%.

`time.monotonic()` drives the game clock. Spawn and release times pause during hit stop.

The survival clock accumulates active elapsed time independently of the simulation's per-frame time limit. It pauses during hit stop and while waiting for a playable window, then freezes on the final hit. The run panel and leaderboard use the same integer milliseconds.

## Collision model

The loop compares continuous positions in screen units before and after advancing the balls. A star pickup takes precedence over a projectile at the same position in the same move. A hit costs one life, removes colliding balls, freezes the simulation clock for 150 ms, and then blinks the player twice. Picking up a star starts or refreshes the same 750 ms of invincibility and blinks the player while the simulation continues. The hit sound starts independently of the game clock. Staged walls serve as a preview.

## Manual validation

Use the [README playtest](README.md#manual-playtest) to check movement, wave placement and timing, and collision behavior in a real terminal. Record which directions and wave sides you saw, whether the openings were easy to read, and the steps to reproduce any issues.

## Score storage

The game records a score once the run ends. The existing High Score file ranks stars and elapsed milliseconds in descending order. The Survival file records and ranks elapsed milliseconds only. Both keep ten entries and use the same file-lock and atomic-write code. The combined board reads both files from the start menu and shows the completed run at game over. It uses one rank column and displays placeholders for missing times.

