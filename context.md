# Project context

## Why this exists

This project turns the memorable "ball game" pattern from the Searing Exarch encounter in *Path of Exile* into a focused terminal game. The goal is not to reproduce the full encounter. It is to isolate the readable, tense movement challenge: identify gaps in incoming walls and move a small character through them.

The project also serves as a portfolio example of incremental game development. Document the intent, keep rules separate from rendering, play each change in the terminal, and make small reviewable commits.

## Player experience

The player controls a green triangle with the arrow keys. A red wall of balls can appear along the top, right, bottom, or left edge of the terminal. The wall is visible before it moves, giving the player time to find an opening. Contact with a released ball costs one life. The run ends after three lives are lost.

The challenge should come from reading overlapping walls and planning a route ahead of time. Wide openings give the player room to steer through.

## Core rules

- The player starts near the center of the arena.
- The player chooses High Score or Survival before each run. The arena and clock wait for a movement input or Space.
- The player moves with held arrows or WASD and stops on release. Two perpendicular directions move diagonally at the same speed as straight travel. Terminals that only report presses use taps and have dedicated diagonal keys.
- A wave originates from exactly one of the four sides.
- Every wave has mirrored openings three or four projectile widths wide. New walls gain one extra opening at 1.3× and two at 1.5×.
- A wave is staged on its edge for two seconds before release.
- New waves start three to five seconds apart. Wall speed and spawn frequency increase together at walls 10, 15, 20, 25, and 30, from 1.1× to 1.5×.
- Starting at 1.3×, Survival always spawns two walls. High Score starts with a 30% chance per spawn, then each star collected after the unlock adds a random 10–20 percentage points up to 80%. The next star after reaching 80% makes pairs guaranteed. Paired walls come from distinct sides and both count toward the next speed increase.
- The player speeds up with the walls. In High Score, each gold star adds 0.05× to player speed, up to 1.5×, and grants 750 ms of invincibility for a well-timed dodge. Stars appear within the central half of the arena.
- Each collected star is replaced immediately, including once player speed caps.
- Released balls travel perpendicular to their spawning edge.
- A collision costs one of three lives and triggers a short freeze, two blinks, and an impact sound. The player is invincible during the effect.
- The game ends when no lives remain. Each mode keeps its own local top ten. High Score ranks stars with survival time as the tiebreaker. Survival ranks by time.

## Initial scope

The first playtest focuses on two systems:

1. Player creation, bounded movement, and rendering.
2. Wave creation, guaranteed gaps, staging, release, and rendering.

## Current design decisions

- Python 3.9+ and standard-library `curses` keep the first version small.
- Pure domain objects own positions and movement; `curses` owns only input and drawing.
- Rows increase downward and columns increase to the right.
- The arena border is not playable space.
- The square arena and run panel are centered in the terminal. The panel shows stars and survival time to the millisecond. A resize keeps the player's lives and gives them a fresh wall preview.
- Wall staging has a fixed two-second preview. The time between spawns shrinks with difficulty, so released walls can stay active while new walls stage.
- The repository begins private and can become public after a coherent playable milestone.

## Questions to resolve through iteration

- Should the player be green, blue, or selectable?
- Does continuous movement give enough control to line up a dodge and stop inside a gap?
- Does a wave release exactly two seconds after staging, or only when the next wave appears?
- Do the wider openings feel readable when several walls overlap?
- How readable are the gaps when two walls spawn together at higher speeds?
- Are Unicode glyphs (`▲`, `●`) reliable enough, or should ASCII fallbacks be configurable?

## Definition of the first playable milestone

- The game starts from a documented command.
- Arrow keys move the player and cannot move it through the border.
- Waves appear from all four possible sides over repeated runs.
- Every generated wave has wide, mirrored openings that are easy to spot.
- Staged waves visibly pause before moving.
- A collision removes one life and three collisions end the run.
- A human playtest checks movement, waves, and lives and records any issues.
