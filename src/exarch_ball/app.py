"""Interactive curses application and lightweight game orchestration."""

from __future__ import annotations

import argparse
import curses
import random
import sys
import time

from .collectibles import FIRST_STAR_DELAY, STAR_PICKUP_RADIUS, spawn_star
from .effects import HIT_STOP, HitSound, Protection
from .keyboard import Keyboard, request_cell_size, request_key_events, restore_key_events
from .leaderboard import Score, load_leaderboard, record_score
from .model import Arena, GameMode, Position
from .player import PLAYER_SPEED, Direction, Player
from .render import (
    RUN_PANEL_WIDTH, configure_colors, render_leaderboards, render_message, render_mode_menu,
    render_run_panel, render_window,
)
from .waves import MIN_WALL_LENGTH, Side, WallSpawnPolicy, Wave, WaveFactory


MIN_HEIGHT = MIN_WALL_LENGTH + 2
MIN_WIDTH = 30
BALL_SPEED = 1 / 0.12  # Character widths per second, in either screen direction.
SPAWN_INTERVAL_RANGE = (3.0, 5.0)
GAP_SPEED_STEP = 0.25
FRAME_DELAY = 0.012
MAX_FRAME_TIME = 0.025
MAXIMIZE_WINDOW = "\x1b[9;1t"
PANEL_GAP = 2
MODE_KEYS = {"h": GameMode.HIGH_SCORE, "t": GameMode.SURVIVAL}


def run(screen: curses.window) -> None:
    curses.curs_set(0)
    screen.keypad(False)  # Keep the raw arrow sequences, including release events.
    screen.nodelay(True)
    configure_colors()
    keyboard = Keyboard()
    sound = HitSound()
    request_key_events()
    try:
        while (mode := choose_mode(screen, keyboard)) is not None:
            keyboard.clear_held()
            if not play(screen, keyboard, sound, mode):
                break
            sound.stop()
    finally:
        sound.stop()
        restore_key_events()


def choose_mode(screen: curses.window, keyboard: Keyboard) -> GameMode | None:
    while True:
        render_mode_menu(screen)
        keyboard.read(screen)
        if keyboard.quit_requested:
            return None
        for key in keyboard.keys_pressed:
            if key in MODE_KEYS:
                return MODE_KEYS[key]
            if key == "l":
                if not show_leaderboards(screen, keyboard):
                    return None
                break
        time.sleep(0.05)


def show_leaderboards(
    screen: curses.window, keyboard: Keyboard, *, completed: tuple[GameMode, Score] | None = None,
) -> bool:
    boards = {}
    for mode in GameMode:
        if completed is not None and mode is completed[0]:
            boards[mode] = record_score(completed[1], mode)
        else:
            boards[mode] = load_leaderboard(mode)

    while True:
        render_leaderboards(screen, boards, completed=completed)
        keyboard.read(screen)
        if keyboard.quit_requested:
            return False
        if "b" in keyboard.keys_pressed:
            return True
        time.sleep(0.05)


def play(screen: curses.window, keyboard: Keyboard, sound: HitSound, mode: GameMode) -> bool:
    rng = random.Random()
    factory = WaveFactory(rng=rng)
    spawn_policy = WallSpawnPolicy(mode=mode, rng=rng)
    arena: Arena | None = None
    viewport: curses.window | None = None
    run_panel: curses.window | None = None
    terminal_size = None
    player: Player | None = None
    waves: list[Wave] = []
    last_sides: list[Side] = []
    walls_spawned = 0
    wall_speed = 1.0
    star: Position | None = None
    lives = 3
    protection: Protection | None = None
    started = False

    game_time = 0.0
    survival_time = 0.0
    next_spawn_at = game_time
    last_frame_at = time.monotonic()

    while lives > 0 or protection is not None:
        keyboard.read(screen)
        if lives > 0 and keyboard.quit_requested:
            return False

        now = time.monotonic()
        frame_start = last_frame_at
        last_frame_at = now
        if protection is not None and now >= protection.ends_at:
            protection = None
        if lives == 0 and protection is None:
            break

        height, width = screen.getmaxyx()
        terminal_resized = (height, width) != terminal_size
        if terminal_resized:
            terminal_size = (height, width)
            request_cell_size()
        panel_space = RUN_PANEL_WIDTH + PANEL_GAP
        arena_with_panel = _square_arena(height, width - panel_space, keyboard.row_scale)
        resized_arena = arena_with_panel or _square_arena(height, width, keyboard.row_scale)
        if resized_arena is None:
            viewport = None
            keyboard.clear_held()
            render_message(screen, "Enlarge the terminal to fit the square arena or press q")
            time.sleep(0.1)
            continue

        if viewport is None or terminal_resized or resized_arena != arena:
            if player is None or arena is None:
                player = Player.centered(resized_arena)
            else:
                player.fit_to(arena, resized_arena)
            arena = resized_arena
            if star is not None:
                star = spawn_star(arena, player.position, rng)
            screen.erase()
            screen.refresh()
            group_width = arena.width + (panel_space if arena_with_panel else 0)
            top, left = (height - arena.height) // 2, (width - group_width) // 2
            viewport = screen.derwin(arena.height, arena.width, top, left)
            run_panel = (
                screen.derwin(arena.height, RUN_PANEL_WIDTH, top, left + arena.width + PANEL_GAP)
                if arena_with_panel else None
            )
            # Refit the last preview without awarding progress for a resize.
            waves = [
                factory.create(arena, staged_at=game_time, side=side, extra_gaps=_extra_gaps(wall_speed))
                for side in last_sides
            ]
            if last_sides:
                next_spawn_at = game_time + rng.uniform(*SPAWN_INTERVAL_RANGE) / wall_speed
            frame_start = now

        chords = keyboard.brief_chords or [keyboard.held]
        if not started and (any(chords) or keyboard.taps or " " in keyboard.keys_pressed):
            started = True
            frame_start = now

        frozen = protection is not None and now < protection.freeze_until
        if started and lives > 0 and not frozen:
            if protection is not None:
                frame_start = max(frame_start, protection.freeze_until)
            active_elapsed = now - frame_start
            survival_time += active_elapsed
            elapsed = min(active_elapsed, MAX_FRAME_TIME)
            game_time += elapsed
            if game_time >= next_spawn_at:
                batch_size = spawn_policy.wall_count(_wall_speed(walls_spawned + 1))
                last_sides = rng.sample(tuple(Side), batch_size)
                walls_spawned += len(last_sides)
                wall_speed = _wall_speed(walls_spawned)
                waves.extend(
                    factory.create(arena, staged_at=game_time, side=side, extra_gaps=_extra_gaps(wall_speed))
                    for side in last_sides
                )
                next_spawn_at = game_time + rng.uniform(*SPAWN_INTERVAL_RANGE) / wall_speed

            player_speed = player.speed_multiplier(wall_speed)
            if mode.uses_stars and star is None and game_time >= FIRST_STAR_DELAY:
                star = spawn_star(arena, player.position, rng)

            hit, collected = _advance_frame(
                arena, player, waves, chords, keyboard.taps,
                game_time, elapsed,
                wall_speed=wall_speed, player_speed=player_speed, star=star,
                vulnerable=protection is None,
            )
            if hit:
                lives -= 1
                protection = Protection(now, hit_stop=HIT_STOP)
                sound.play()
            elif collected:
                player.stars_collected += 1
                spawn_policy.on_star_collected()
                protection = Protection(now)
                star = spawn_star(arena, player.position, rng)
            waves = [wave for wave in waves if wave.balls]

        score = Score(player.stars_collected, int(survival_time * 1000))
        render_window(
            viewport, arena, player, waves, lives,
            hold_controls=keyboard.reports_releases,
            player_visible=protection is None or protection.player_visible(now),
            walls_spawned=walls_spawned,
            wall_speed=wall_speed,
            player_speed=player.speed_multiplier(wall_speed),
            star=star,
            mode=mode,
            ready=not started,
            compact_score=score if run_panel is None else None,
        )
        if run_panel is not None:
            render_run_panel(run_panel, score, mode)
        curses.doupdate()
        time.sleep(FRAME_DELAY)

    score = Score(player.stars_collected, int(survival_time * 1000))
    # Input during the final hit should not dismiss the results screen.
    keyboard.quit_requested = False
    return show_leaderboards(screen, keyboard, completed=(mode, score))


def _square_arena(rows: int, columns: int, row_scale: float) -> Arena | None:
    height = min(rows, round(columns * row_scale))
    width = min(columns, round(height / row_scale))
    if height < MIN_HEIGHT or width < MIN_WIDTH:
        return None
    return Arena(height=height, width=width, row_scale=row_scale)


def _wall_speed(walls_spawned: int) -> float:
    if walls_spawned < 10:
        return 1.0
    return min(11 + (walls_spawned - 10) // 5, 15) / 10


def _extra_gaps(wall_speed: float) -> int:
    return int((wall_speed - 1.0) / GAP_SPEED_STEP)


def _advance_frame(
    arena: Arena,
    player: Player,
    waves: list[Wave],
    chords: list[set[Direction]],
    taps: list[tuple[Direction, ...]],
    game_time: float,
    elapsed: float,
    *,
    wall_speed: float,
    player_speed: float,
    star: Position | None,
    vulnerable: bool,
) -> tuple[bool, bool]:
    for wave in waves:
        wave.release_if_ready(game_time)

    collected = False
    chord_distance = PLAYER_SPEED * player_speed * elapsed / len(chords)
    moves = [(directions, chord_distance) for directions in chords]
    moves.extend((set(directions), player_speed) for directions in taps)
    for directions, distance in moves:
        player.move_in(directions, distance, arena)
        if star is not None and arena.distance_squared(player.position, star) <= STAR_PICKUP_RADIUS ** 2:
            collected = True
        if vulnerable and not collected and _resolve_collisions(waves, player, arena):
            return True, False

    for wave in waves:
        travel_time = max(0.0, min(elapsed, game_time - wave.release_at))
        wave.advance(arena, travel_time * BALL_SPEED * wall_speed)
    hit = vulnerable and not collected and _resolve_collisions(waves, player, arena)
    return hit, collected


def _resolve_collisions(waves: list[Wave], player: Player, arena: Arena) -> bool:
    collided = False
    for wave in waves:
        collided = wave.hit(player.position, arena) or collided
    return collided


def main() -> None:
    parser = argparse.ArgumentParser(description="Play Exarch Ball in your terminal.")
    parser.add_argument(
        "--windowed", action="store_true", help="keep the terminal's current window size"
    )
    args = parser.parse_args()

    if not args.windowed and sys.stdin.isatty() and sys.stdout.isatty():
        # Terminal emulators can ignore window operations. Curses uses the actual size.
        sys.stdout.write(MAXIMIZE_WINDOW)
        sys.stdout.flush()
    curses.wrapper(run)


if __name__ == "__main__":
    main()

