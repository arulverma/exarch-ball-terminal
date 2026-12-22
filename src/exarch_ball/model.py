"""Shared geometry for the game arena."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class GameMode(Enum):
    HIGH_SCORE = "High Score"
    SURVIVAL = "Survival"

    @property
    def uses_stars(self) -> bool:
        return self is GameMode.HIGH_SCORE


@dataclass(frozen=True)
class Position:
    """A point in arena space, measured in terminal rows and columns."""

    row: float
    column: float

    def translated(self, row_delta: float, column_delta: float) -> "Position":
        return Position(self.row + row_delta, self.column + column_delta)


@dataclass(frozen=True)
class Arena:
    """Playable dimensions inside a terminal window border."""

    height: int
    width: int
    row_scale: float = 0.5

    def __post_init__(self) -> None:
        if self.height < 7 or self.width < 9:
            raise ValueError("arena must be at least 7 rows by 9 columns")

    @property
    def min_row(self) -> int:
        return 1

    @property
    def max_row(self) -> int:
        return self.height - 2

    @property
    def min_column(self) -> int:
        return 1

    @property
    def max_column(self) -> int:
        return self.width - 2

    @property
    def center(self) -> Position:
        return Position((self.height - 1) / 2, (self.width - 1) / 2)

    def clamp_sprite(self, position: Position) -> Position:
        return Position(
            min(max(position.row, self.min_row), self.max_row),
            min(max(position.column, self.min_column), self.max_column),
        )

    def distance_squared(self, first: Position, second: Position) -> float:
        return ((first.row - second.row) / self.row_scale) ** 2 + (first.column - second.column) ** 2

    def sprite_visible(self, position: Position) -> bool:
        return (
            self.min_row - 1 < position.row < self.max_row + 1
            and self.min_column - 1 < position.column < self.max_column + 1
        )

    def contains(self, position: Position) -> bool:
        return (
            self.min_row <= position.row <= self.max_row
            and self.min_column <= position.column <= self.max_column
        )
