"""Local records for completed runs."""

from __future__ import annotations

from dataclasses import dataclass
import fcntl
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from .model import GameMode


LEADERBOARD_LIMIT = 10


@dataclass(frozen=True)
class Score:
    stars: int
    elapsed_ms: int


def format_time(elapsed_ms: int) -> str:
    seconds, milliseconds = divmod(elapsed_ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes:02d}:{seconds:02d}.{milliseconds:03d}"


def leaderboard_path(mode: GameMode = GameMode.HIGH_SCORE) -> Path:
    filename = "leaderboard.json" if mode.uses_stars else "survival-leaderboard.json"
    data_home = Path(os.environ.get("XDG_DATA_HOME", ""))
    if data_home.is_absolute():
        return data_home / "exarch-ball" / filename
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Exarch Ball" / filename
    return Path.home() / ".local" / "share" / "exarch-ball" / filename


def record_score(
    score: Score, mode: GameMode = GameMode.HIGH_SCORE
) -> tuple[list[Score], bool]:
    path = leaderboard_path(mode)
    ranked = [score]
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.with_suffix(".lock").open("a") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            ranked = _top_scores([*_read_scores(path, mode), score], mode)
            _write_scores(path, ranked, mode)
    except (OSError, ValueError):
        return ranked, False
    return ranked, True


def load_leaderboard(mode: GameMode) -> tuple[list[Score], bool]:
    """Read the rankings without creating or changing a score file."""
    try:
        return _top_scores(_read_scores(leaderboard_path(mode), mode), mode), True
    except (OSError, ValueError):
        return [], False


def _top_scores(scores: list[Score], mode: GameMode) -> list[Score]:
    return sorted(
        scores,
        key=lambda entry: (entry.stars if mode.uses_stars else 0, entry.elapsed_ms),
        reverse=True,
    )[:LEADERBOARD_LIMIT]


def _read_scores(path: Path, mode: GameMode) -> list[Score]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    if not isinstance(data, list):
        raise ValueError("leaderboard must contain a list of scores")

    scores = []
    for entry in data:
        if not isinstance(entry, dict):
            raise ValueError("invalid leaderboard entry")
        stars = entry.get("stars") if mode.uses_stars else 0
        elapsed_ms = entry.get("elapsed_ms")
        if type(stars) is not int or type(elapsed_ms) is not int or min(stars, elapsed_ms) < 0:
            raise ValueError("score values must be nonnegative integers")
        scores.append(Score(stars, elapsed_ms))
    return scores


def _write_scores(path: Path, scores: list[Score], mode: GameMode) -> None:
    temporary = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, prefix=".leaderboard-", delete=False
        ) as file:
            temporary = Path(file.name)
            entries = [{"elapsed_ms": score.elapsed_ms} for score in scores]
            if mode.uses_stars:
                for entry, score in zip(entries, scores):
                    entry["stars"] = score.stars
            json.dump(entries, file, indent=2)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
