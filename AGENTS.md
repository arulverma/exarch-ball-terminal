# Repository guidance

## Product boundaries

- Preserve the terminal-first experience.
- Keep procedural waves mirrored, with two or three baseline openings per half and the difficulty's extra openings. Keep each opening three or four projectile widths wide.
- Treat `context.md` as the product-intent source of truth.
- Treat `DESIGN.md` as the architecture source of truth.

## Engineering boundaries

- Keep domain logic free of `curses` dependencies.
- Validate changes to movement, waves, timing, and collisions through manual terminal playtesting. Record the steps and observed behavior. Skip automated test suites.
- Avoid new runtime dependencies unless the standard library is demonstrably insufficient.

## Commit messages

Use this exact three-part structure:

```text
Simple title explanation

Short clear description about what changed and why.

Testing:
- Exact command or manual check performed
```

## Code review rules

- Flag wave layouts with a missing reflection, an incorrect opening count for the difficulty, or an opening outside the three-to-four-projectile width.
- Flag gameplay logic placed directly in rendering code to keep the rules separate from drawing.
- Flag collision changes that can deduct multiple lives from one ball step without an explicit design decision.

