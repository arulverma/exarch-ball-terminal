"""Temporary player protection and hit audio."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from shutil import which
import subprocess


HIT_STOP = 0.15
BLINK_INTERVAL = 0.15
HIT_SOUND = Path(__file__).with_name("assets") / "universfield-horror-hit-443980.mp3"


@dataclass(frozen=True)
class Protection:
    started_at: float
    hit_stop: float = 0.0

    @property
    def freeze_until(self) -> float:
        return self.started_at + self.hit_stop

    @property
    def ends_at(self) -> float:
        return self.started_at + HIT_STOP + 4 * BLINK_INTERVAL

    def player_visible(self, now: float) -> bool:
        since_freeze = now - self.freeze_until
        return (
            since_freeze < 0
            or since_freeze >= 4 * BLINK_INTERVAL
            or int(since_freeze / BLINK_INTERVAL) % 2 == 1
        )


class HitSound:
    def __init__(self) -> None:
        self.command: list[str] = []
        self.process: subprocess.Popen | None = None
        if HIT_SOUND.is_file():
            if command := which("afplay"):
                self.command = [command, str(HIT_SOUND)]
            elif command := which("ffplay"):
                self.command = [command, "-nodisp", "-autoexit", "-loglevel", "error", str(HIT_SOUND)]

    def play(self) -> None:
        if not self.command:
            return
        self.stop()
        try:
            self.process = subprocess.Popen(
                self.command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            self.command = []

    def stop(self) -> None:
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
        self.process = None
