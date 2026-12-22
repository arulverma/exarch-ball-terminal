"""Curses rendering kept separate from gameplay rules."""

from __future__ import annotations

import curses
from functools import lru_cache
from textwrap import wrap
from typing import Iterable

from .leaderboard import LEADERBOARD_LIMIT, Score, format_time
from .model import Arena, GameMode, Position
from .player import Player
from .waves import Wave


PLAYER_COLOR_PAIR = 1
BALL_COLOR_PAIR = 2
STAR_COLOR_PAIR = 3
RUN_PANEL_WIDTH = 18
BRAILLE_BITS = ((1, 8), (2, 16), (4, 32), (64, 128))
PLAYER_DOTS = ((0, 0), (1, 0), (2, 0), (2, 1), (3, 0), (3, 1))
BALL_DOTS = ((1, 0), (1, 1), (2, 0), (2, 1))


def configure_colors() -> None:
    if not curses.has_colors():
        return
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(PLAYER_COLOR_PAIR, curses.COLOR_GREEN, -1)
    curses.init_pair(BALL_COLOR_PAIR, curses.COLOR_RED, -1)
    curses.init_pair(STAR_COLOR_PAIR, curses.COLOR_YELLOW, -1)


def render_window(
    screen: curses.window,
    arena: Arena,
    player: Player,
    waves: Iterable[Wave],
    lives: int,
    *,
    hold_controls: bool,
    player_visible: bool,
    walls_spawned: int,
    wall_speed: float,
    player_speed: float,
    star: Position | None,
    mode: GameMode,
    ready: bool,
    compact_score: Score | None = None,
) -> None:
    """Draw one complete frame from the current model state."""

    screen.erase()
    screen.border()

    ball_style = (
        curses.color_pair(BALL_COLOR_PAIR) | curses.A_BOLD
        if curses.has_colors()
        else curses.A_BOLD
    )
    player_style = (
        curses.color_pair(PLAYER_COLOR_PAIR) | curses.A_BOLD
        if curses.has_colors()
        else curses.A_BOLD
    )

    if star is not None:
        star_style = curses.color_pair(STAR_COLOR_PAIR) if curses.has_colors() else 0
        _safe_addstr(screen, int(star.row), int(star.column), "✦", star_style | curses.A_BOLD)

    ball_cells: dict[tuple[int, int], int] = {}
    for wave in waves:
        for ball in wave.balls:
            for row, column, bits in _sprite_cells(arena, ball.position, triangle=False):
                cell = (row, column)
                ball_cells[cell] = ball_cells.get(cell, 0) | bits

    for (row, column), bits in ball_cells.items():
        _safe_addstr(screen, row, column, chr(0x2800 | bits), ball_style)
    if player_visible:
        for row, column, bits in _sprite_cells(arena, player.position, triangle=True):
            _safe_addstr(screen, row, column, chr(0x2800 | bits), player_style)
    player_status = f" You {player_speed:.2f}x "
    player_column = arena.width - len(player_status) - 2
    difficulty = f" Walls {walls_spawned} {wall_speed:.1f}x "
    if 2 + len(difficulty) > player_column:
        difficulty = f" W{walls_spawned} {wall_speed:.1f}x "
    _safe_addstr(screen, arena.height - 1, 2, difficulty, curses.A_BOLD)
    _safe_addstr(screen, arena.height - 1, player_column, player_status, curses.A_BOLD)
    _render_top_border(screen, arena.width, lives, hold_controls, mode, compact_score)
    if ready:
        for row, text in (
            (arena.height - 5, f"{mode.value} ready"),
            (arena.height - 3, "Move or press Space to start"),
        ):
            _safe_addstr(screen, row, (arena.width - len(text)) // 2, text, curses.A_BOLD)
    screen.noutrefresh()


def _render_top_border(
    screen: curses.window, width: int, lives: int, hold_controls: bool,
    mode: GameMode, score: Score | None,
) -> None:
    status = f" Lives: {lives} "
    movement = "Hold arrows" if hold_controls else "Arrow taps"
    compact = "Hold" if hold_controls else "Taps"
    if score is not None:
        stars = f"*{score.stars} " if mode.uses_stars else ""
        stats = f" {stars}{format_time(score.elapsed_ms)} "
        stats_column = width - len(stats) - 2
        controls = f" {compact} | q "
        if 2 + len(status) + len(controls) > stats_column:
            status, controls = f" L{lives} ", f" {compact} "
        _safe_addstr(screen, 0, 2, status, curses.A_BOLD)
        _safe_addstr(screen, 0, 2 + len(status), controls, 0)
        _safe_addstr(screen, 0, stats_column, stats, curses.A_BOLD)
        return

    _safe_addstr(screen, 0, 2, status, curses.A_BOLD)
    for controls in (f" {movement} | q: quit ", f" {compact} | q "):
        controls_column = width - len(controls) - 2
        if controls_column >= 2 + len(status):
            _safe_addstr(screen, 0, controls_column, controls, 0)
            break


def render_run_panel(screen: curses.window, score: Score, mode: GameMode) -> None:
    screen.erase()
    screen.border()
    _safe_addstr(screen, 2, 2, mode.value, curses.A_BOLD)
    if mode.uses_stars:
        gold = curses.color_pair(STAR_COLOR_PAIR) if curses.has_colors() else 0
        _safe_addstr(screen, 4, 2, "Stars", 0)
        _safe_addstr(screen, 5, 2, str(score.stars), gold | curses.A_BOLD)
    time_row = 7 if mode.uses_stars else 4
    _safe_addstr(screen, time_row, 2, "Time", 0)
    _safe_addstr(screen, time_row + 1, 2, format_time(score.elapsed_ms), curses.A_BOLD)
    screen.noutrefresh()


def render_mode_menu(screen: curses.window) -> None:
    _render_screen(
        screen,
        [
            "Choose a mode",
            "",
            "H  High Score - collect stars",
            "T  Survival - play for time",
            "",
            "L  Leaderboards",
        ],
        "q  Quit",
        bold_rows=(0, 2, 5),
    )


def render_leaderboards(
    screen: curses.window, boards: dict[GameMode, tuple[list[Score], bool]],
    *, completed: tuple[GameMode, Score] | None = None,
) -> None:
    high_scores, _ = boards[GameMode.HIGH_SCORE]
    survival_scores, _ = boards[GameMode.SURVIVAL]
    empty_time = "--:--:--"
    time_width = max([9, *(len(format_time(s.elapsed_ms)) for s in high_scores + survival_scores)])
    star_width = max([2, *(len(str(s.stars)) for s in high_scores)])
    high_width = star_width + 1 + time_width
    unavailable = [mode.value for mode, (_, available) in boards.items() if not available]
    notice = f"{unavailable[0]} unavailable" if len(unavailable) == 1 else ""
    if len(unavailable) == 2:
        notice = "Saved scores unavailable"

    if completed is None:
        body = ["Local leaderboards", notice]
    else:
        mode, score = completed
        star_label = "star" if score.stars == 1 else "stars"
        stars = f"{score.stars} {star_label}  " if mode.uses_stars else ""
        if not boards[mode][1]:
            notice = "This run could not be saved"
        body = [f"Game over - {mode.value}", f"This run  {stars}{format_time(score.elapsed_ms)}", notice]
    heading = len(body)
    body.extend((
        f"   {'High Score':^{high_width}}  {'Survival':^{time_width}}",
        f"{'#':>2} {'*':>{star_width}} {'Time':>{time_width}}  {'Time':>{time_width}}",
    ))
    for index in range(LEADERBOARD_LIMIT):
        high = high_scores[index] if index < len(high_scores) else None
        survival = survival_scores[index] if index < len(survival_scores) else None
        high_time = format_time(high.elapsed_ms) if high is not None else empty_time
        survival_time = format_time(survival.elapsed_ms) if survival is not None else empty_time
        stars = str(high.stars) if high is not None else "-"
        body.append(
            f"{index + 1:>2} {stars:>{star_width}} {high_time:>{time_width}}  "
            f"{survival_time:>{time_width}}"
        )
    _render_screen(screen, body, "B  Back to menu  |  q  Quit", bold_rows=(0, heading, heading + 1))


def _render_screen(
    screen: curses.window, body: list[str], footer: str, *, bold_rows: tuple[int, ...]
) -> None:
    height, width = screen.getmaxyx()
    bordered = height >= 3 and width >= 3
    margin = int(bordered)
    visible = body[:max(0, height - 2 * margin - 1)] + [footer]
    table_width = min(width - 2 * margin, max(map(len, visible)))
    left = (width - table_width) // 2
    top = max(margin, (height - len(visible)) // 2)
    screen.erase()
    if bordered:
        screen.border()
    for offset, line in enumerate(visible):
        style = curses.A_BOLD if offset in bold_rows else 0
        _safe_addstr(screen, top + offset, left, line[:table_width], style)
    screen.refresh()


def _sprite_cells(
    arena: Arena, position: Position, *, triangle: bool
) -> Iterable[tuple[int, int, int]]:
    row, row_offset = divmod(round(position.row * 4), 4)
    column, column_offset = divmod(round(position.column * 2), 2)
    for dy, dx, bits in _sprite_pattern(triangle, row_offset, column_offset):
        if arena.contains(Position(row + dy, column + dx)):
            yield row + dy, column + dx, bits


@lru_cache(maxsize=16)
def _sprite_pattern(
    triangle: bool, row_offset: int, column_offset: int
) -> tuple[tuple[int, int, int], ...]:
    """Pack a sprite into a grid of two-by-four-dot Braille characters."""
    cells: dict[tuple[int, int], int] = {}
    for y, x in PLAYER_DOTS if triangle else BALL_DOTS:
        row, dot_row = divmod(row_offset + y, 4)
        column, dot_column = divmod(column_offset + x, 2)
        cell = (row, column)
        cells[cell] = cells.get(cell, 0) | BRAILLE_BITS[dot_row][dot_column]
    return tuple((row, column, bits) for (row, column), bits in cells.items())


def render_message(screen: curses.window, message: str) -> None:
    height, width = screen.getmaxyx()
    bordered = height >= 3 and width >= 3
    margin = 1 if bordered else 0
    lines = wrap(message, width - 2 * margin)[:height - 2 * margin]
    first_row = (height - len(lines)) // 2
    screen.erase()
    if bordered:
        screen.border()
    for row, text in enumerate(lines, start=first_row):
        _safe_addstr(screen, row, (width - len(text)) // 2, text, curses.A_BOLD)
    screen.refresh()


def _safe_addstr(
    screen: curses.window,
    row: int,
    column: int,
    text: str,
    style: int,
) -> None:
    try:
        screen.addstr(row, column, text, style)
    except curses.error:
        # A resize can invalidate coordinates between model update and drawing.
        pass

