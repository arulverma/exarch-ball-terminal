# Contributing

## Working style

- Keep game rules independent from terminal rendering.
- Play changed behavior in the terminal and record the steps and results. Use the manual playtest in the README as a starting point.
- Update `context.md` when product intent or a major rule changes.
- Update `DESIGN.md` when module boundaries, timing, or architecture changes.
- Prefer small commits that express one coherent outcome.

## Commit message format

Every commit uses three sections separated by blank lines:

```text
Simple title explanation

Short clear description about what changed and why.

Testing:
- Exact command or manual check performed
- Additional verification performed
```

Example:

```text
Add gaps to incoming walls

Leave wide, mirrored openings in each wall so the player has room to steer through.

Testing:
- Launched with `PYTHONPATH=src python3 -m exarch_ball` and counted the gaps in five waves.
- Moved through a gap in a wall from the top and confirmed the lives counter stayed at three.
```

The title should be imperative, specific, and short. The description should explain both the change and the reason. The testing section must name what actually ran; use `Not run (reason)` when testing was not possible.

