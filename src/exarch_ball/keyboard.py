"""Read arrow presses and releases from the terminal when available."""

from __future__ import annotations

import re
import sys
import time
from dataclasses import dataclass, field

from .player import Direction


ARROWS = {
    "A": (Direction.UP,),
    "B": (Direction.DOWN,),
    "C": (Direction.RIGHT,),
    "D": (Direction.LEFT,),
}
LETTER_KEYS = {
    "w": (Direction.UP,),
    "s": (Direction.DOWN,),
    "d": (Direction.RIGHT,),
    "a": (Direction.LEFT,),
    "7": (Direction.UP, Direction.LEFT),
    "9": (Direction.UP, Direction.RIGHT),
    "1": (Direction.DOWN, Direction.LEFT),
    "3": (Direction.DOWN, Direction.RIGHT),
}
ARROW_REPORT = re.compile(r"(?:1|1?;[0-9]*(?::([123]))?)?([ABCD])")
KEY_REPORT = re.compile(r"([0-9]+)(?:;([0-9]+)(?::([123]))?)?u")
FLAGS_REPORT = re.compile(r"\?(\d+)u")
CELL_SIZE_REPORT = re.compile(r"6;([1-9][0-9]*);([1-9][0-9]*)t")


@dataclass
class Keyboard:
    taps: list[tuple[Direction, ...]] = field(default_factory=list)
    brief_chords: list[set[Direction]] = field(default_factory=list)
    keys_pressed: list[str] = field(default_factory=list)
    reports_releases: bool = False
    row_scale: float = 0.5
    quit_requested: bool = False
    _held_keys: dict[str, tuple[Direction, ...]] = field(default_factory=dict)
    _new_presses: dict[str, set[Direction]] = field(default_factory=dict)
    _sequence: str = ""
    _last_byte_at: float = 0.0

    @property
    def held(self) -> set[Direction]:
        return {direction for directions in self._held_keys.values() for direction in directions}

    def clear_held(self) -> None:
        self._held_keys.clear()
        self._new_presses.clear()
        self.brief_chords.clear()

    def read(self, screen) -> None:
        self.taps.clear()
        self.brief_chords.clear()
        self._new_presses.clear()
        self.keys_pressed.clear()
        now = time.monotonic()
        if now - self._last_byte_at > 0.15:
            self._sequence = ""
        while (key := screen.getch()) != -1:
            if 0 <= key <= 127:
                self._read_byte(chr(key))
                self._last_byte_at = now

    def _read_byte(self, char: str) -> None:
        if char == "\x1b":
            self._sequence = char
        elif self._sequence == "\x1b" and char in "[O":
            self._sequence += char
        elif self._sequence.startswith(("\x1b[", "\x1bO")):
            self._sequence += char
            if "@" <= char <= "~":
                self._read_sequence(self._sequence[2:])
                self._sequence = ""
            elif len(self._sequence) > 32:
                self._sequence = ""
        else:
            self._sequence = ""
            self.keys_pressed.append(char.lower())
            self.quit_requested |= char in ("q", "Q", "\x03")
            if directions := LETTER_KEYS.get(char.lower()):
                # Plain text has no release event, even if arrow reporting is enabled.
                self._queue_tap(directions)

    def _read_sequence(self, sequence: str) -> None:
        if sequence == "O":
            self.clear_held()
            return
        if flags := FLAGS_REPORT.fullmatch(sequence):
            self.reports_releases = bool(int(flags[1]) & 2)
            if not self.reports_releases:
                self.clear_held()
        elif size := CELL_SIZE_REPORT.fullmatch(sequence):
            ratio = int(size[2]) / int(size[1])
            if 0.25 <= ratio <= 2.0:
                self.row_scale = ratio
        elif arrow := ARROW_REPORT.fullmatch(sequence):
            event, key = arrow.groups()
            self._move_key(key, ARROWS[key], event)
        elif report := KEY_REPORT.fullmatch(sequence):
            code, modifiers, event = report.groups()
            key_code = int(code)
            key = chr(key_code).lower() if key_code < 128 else ""
            if event != "3":
                if key:
                    self.keys_pressed.append(key)
                self.quit_requested |= key == "q" or (
                    key == "c" and bool((int(modifiers or 1) - 1) & 4)
                )
            if directions := LETTER_KEYS.get(key):
                self._move_key(key, directions, event)

    def _move_key(
        self, key: str, directions: tuple[Direction, ...], event: str | None
    ) -> None:
        if event is not None:
            self.reports_releases = True
        if event == "3":
            chord = self._new_presses.pop(key, None)
            if chord and (not self.brief_chords or self.brief_chords[-1] != chord):
                self.brief_chords.append(chord)
            self._held_keys.pop(key, None)
        else:
            if self.reports_releases:
                if key not in self._held_keys:
                    self._held_keys[key] = directions
                    chord = self.held
                    self._new_presses[key] = chord
                    for pressed in self._new_presses:
                        self._new_presses[pressed] = chord
            else:
                self._queue_tap(directions)

    def _queue_tap(self, directions: tuple[Direction, ...]) -> None:
        held = self.held
        if held:
            self.taps.append(tuple(held.union(directions)))
        elif self.taps and len(directions) == len(self.taps[-1]) == 1 and (
            bool(directions[0].value[0]) != bool(self.taps[-1][0].value[0])
        ):
            self.taps[-1] += directions
        else:
            self.taps.append(directions)


def request_key_events() -> None:
    # Request press/release events for both arrows and text keys like WASD.
    sys.stdout.write("\x1b[>11u\x1b[?u\x1b[?1004h")
    sys.stdout.flush()


def restore_key_events() -> None:
    sys.stdout.write("\x1b[?1004l\x1b[<1u")
    sys.stdout.flush()


def request_cell_size() -> None:
    sys.stdout.write("\x1b[16t")
    sys.stdout.flush()
