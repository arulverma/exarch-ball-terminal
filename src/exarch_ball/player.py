"""Player creation and bounded movement."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from math import hypot
from typing import Iterable

from .model import Arena, Position


PLAYER_SPEED = 20.0  # Character widths of screen distance per second.
MAX_PLAYER_SPEED = 1.5
STAR_SPEED_BOOST = 0.05


class Direction(Enum):
    UP = (-1, 0)
    RIGHT = (0, 1)
    DOWN = (1, 0)
    LEFT = (0, -1)


@dataclass
class Player:
    position: Position
    stars_collected: int = 0

    @classmethod
    def centered(cls, arena: Arena) -> "Player":
        return cls(position=arena.center)

    def fit_to(self, previous: Arena, arena: Arena) -> None:
        row_fraction = (self.position.row - previous.min_row) / (previous.max_row - previous.min_row)
        column_fraction = (self.position.column - previous.min_column) / (
            previous.max_column - previous.min_column
        )
        self.position = arena.clamp_sprite(Position(
            arena.min_row + row_fraction * (arena.max_row - arena.min_row),
            arena.min_column + column_fraction * (arena.max_column - arena.min_column),
        ))

    def move(self, row_delta: float, column_delta: float, arena: Arena) -> None:
        self.position = arena.clamp_sprite(self.position.translated(row_delta, column_delta))

    def speed_multiplier(self, wall_speed: float) -> float:
        return min(MAX_PLAYER_SPEED, round(wall_speed + self.stars_collected * STAR_SPEED_BOOST, 2))

    def move_in(self, directions: Iterable[Direction], distance: float, arena: Arena) -> None:
        row, column = 0, 0
        for direction in directions:
            row += direction.value[0]
            column += direction.value[1]
        magnitude = hypot(row, column)
        if magnitude:
            step = distance / magnitude
            self.move(row * step * arena.row_scale, column * step, arena)
