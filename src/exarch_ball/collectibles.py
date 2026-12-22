"""Placement and pickup rules for speed stars."""

from __future__ import annotations

import random
from math import ceil, floor

from .model import Arena, Position


FIRST_STAR_DELAY = 6.0
STAR_PICKUP_RADIUS = 0.9


def spawn_star(arena: Arena, player: Position, rng: random.Random) -> Position:
    row_radius = (arena.max_row - arena.min_row) / 4
    column_radius = (arena.max_column - arena.min_column) / 4
    center = arena.center
    while True:
        position = Position(
            rng.randint(ceil(center.row - row_radius), floor(center.row + row_radius)),
            rng.randint(ceil(center.column - column_radius), floor(center.column + column_radius)),
        )
        if arena.distance_squared(position, player) > 2.5 ** 2:
            return position
