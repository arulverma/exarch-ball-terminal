"""Procedural ball-wall generation and movement."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from math import floor
import random

from .model import Arena, GameMode, Position


MIN_GAP_WIDTH = 3
MAX_GAP_WIDTH = 4
MIN_GAPS_PER_HALF = 2
MAX_GAPS_PER_HALF = 3
# Reserve a ball after each opening so adjacent bands and mirrored halves stay distinct.
MIN_BAND_WIDTH = MIN_GAP_WIDTH + 1
MIN_WALL_LENGTH = 2 * MIN_GAPS_PER_HALF * MIN_BAND_WIDTH
PAIRED_WALL_SPEED = 1.3
INITIAL_PAIR_CHANCE = 30
PAIR_CHANCE_CAP = 80
PAIR_CHANCE_INCREMENT = (10, 20)


@dataclass
class WallSpawnPolicy:
    """Choose the number of walls in each batch and track High Score odds."""

    mode: GameMode
    rng: random.Random
    _pair_chance: int | None = field(default=None, init=False)

    def wall_count(self, next_wall_speed: float) -> int:
        if next_wall_speed < PAIRED_WALL_SPEED:
            return 1
        if self.mode is GameMode.SURVIVAL:
            return 2

        if self._pair_chance is None:
            self._pair_chance = INITIAL_PAIR_CHANCE
        return 2 if self.rng.randrange(100) < self._pair_chance else 1

    def on_star_collected(self) -> None:
        if self._pair_chance is None:
            return
        if self._pair_chance == PAIR_CHANCE_CAP:
            self._pair_chance = 100
        elif self._pair_chance < PAIR_CHANCE_CAP:
            self._pair_chance = min(
                PAIR_CHANCE_CAP, self._pair_chance + self.rng.randint(*PAIR_CHANCE_INCREMENT)
            )


class Side(Enum):
    TOP = (1, 0)
    RIGHT = (0, -1)
    BOTTOM = (-1, 0)
    LEFT = (0, 1)

    @property
    def inward_delta(self) -> tuple[int, int]:
        return self.value


@dataclass(frozen=True)
class Ball:
    position: Position

    def moved(self, row_delta: float, column_delta: float) -> "Ball":
        return Ball(self.position.translated(row_delta, column_delta))


@dataclass
class Wave:
    side: Side
    balls: list[Ball]
    gaps: frozenset[float]
    staged_at: float
    release_at: float
    released: bool = False

    def release_if_ready(self, now: float) -> bool:
        if not self.released and now >= self.release_at:
            self.released = True
        return self.released

    def advance(self, arena: Arena, distance: float) -> None:
        if not self.released or not distance:
            return

        row_delta, column_delta = self.side.inward_delta
        moved = (
            ball.moved(row_delta * distance * arena.row_scale, column_delta * distance)
            for ball in self.balls
        )
        self.balls = [ball for ball in moved if arena.sprite_visible(ball.position)]

    def hit(self, player: Position, arena: Arena) -> bool:
        if not self.released:
            return False
        # Use the round footprint so transparent sprite corners do not count as hits.
        contact_distance_squared = 0.9 ** 2
        remaining = [
            ball for ball in self.balls
            if arena.distance_squared(ball.position, player) >= contact_distance_squared
        ]
        collided = len(remaining) != len(self.balls)
        self.balls = remaining
        return collided


@dataclass
class WaveFactory:
    rng: random.Random = field(default_factory=random.Random)
    stage_duration: float = 2.0

    def create(
        self,
        arena: Arena,
        staged_at: float,
        *,
        side: Side | None = None,
        gap_count: int | None = None,
        extra_gaps: int = 0,
    ) -> Wave:
        chosen_side = side if side is not None else self.rng.choice(tuple(Side))
        edge_coordinates = self._edge_coordinates(arena, chosen_side)

        gaps = self._mirrored_gaps(edge_coordinates, gap_count, extra_gaps)
        balls = [
            Ball(self._position_for(arena, chosen_side, coordinate))
            for coordinate in edge_coordinates
            if coordinate not in gaps
        ]
        return Wave(
            side=chosen_side,
            balls=balls,
            gaps=gaps,
            staged_at=staged_at,
            release_at=staged_at + self.stage_duration,
        )

    def _mirrored_gaps(
        self, coordinates: list[float], gap_count: int | None, extra_gaps: int
    ) -> frozenset[float]:
        if extra_gaps not in (0, 1, 2):
            raise ValueError("a wall supports zero, one, or two extra openings")

        slots = len(coordinates)
        center_width = 0
        if extra_gaps == 1:
            # Match parity so the central gap mirrors onto itself.
            center_width = MIN_GAP_WIDTH if slots % 2 else MAX_GAP_WIDTH

        half_length = (slots - center_width) // 2
        added_per_half = extra_gaps // 2
        # Reserve space for the top-tier pair when selecting the baseline gap count.
        baseline_max = max(MIN_GAPS_PER_HALF, slots // 2 // MIN_BAND_WIDTH - 1)
        max_count = min(MAX_GAPS_PER_HALF, baseline_max, half_length // MIN_BAND_WIDTH - added_per_half)
        if max_count < MIN_GAPS_PER_HALF:
            raise ValueError("arena edge is too short for mirrored openings")
        if gap_count is None:
            gap_count = self.rng.randint(MIN_GAPS_PER_HALF, max_count)
        if not MIN_GAPS_PER_HALF <= gap_count <= max_count:
            raise ValueError(
                f"this edge supports {MIN_GAPS_PER_HALF} to {max_count} openings per half"
            )

        gaps = set(coordinates[half_length:half_length + center_width])
        gap_count += added_per_half
        for band in range(gap_count):
            start = band * half_length // gap_count
            end = (band + 1) * half_length // gap_count
            width = self.rng.randint(MIN_GAP_WIDTH, min(MAX_GAP_WIDTH, end - start - 1))
            first_open_cell = self.rng.randint(start, end - width - 1)
            for index in range(first_open_cell, first_open_cell + width):
                gaps.update((coordinates[index], coordinates[-1 - index]))
        return frozenset(gaps)

    @staticmethod
    def _edge_coordinates(arena: Arena, side: Side) -> list[float]:
        if side in (Side.TOP, Side.BOTTOM):
            return [float(column) for column in range(arena.min_column, arena.max_column + 1)]

        # Side walls travel along X. Their balls are stacked along the taller character rows.
        span = arena.max_row - arena.min_row
        intervals = floor(span / arena.row_scale)
        first = arena.min_row + (span - intervals * arena.row_scale) / 2
        return [first + step * arena.row_scale for step in range(intervals + 1)]

    @staticmethod
    def _position_for(arena: Arena, side: Side, coordinate: float) -> Position:
        if side is Side.TOP:
            return Position(arena.min_row, coordinate)
        if side is Side.BOTTOM:
            return Position(arena.max_row, coordinate)
        if side is Side.LEFT:
            return Position(coordinate, arena.min_column)
        return Position(coordinate, arena.max_column)
