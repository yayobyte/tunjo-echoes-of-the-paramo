"""
Top-10 high scores (scores.json).

Each entry: name, score, time (s), gold, deaths, condor freed, date.
Order: higher score first; on a tie, the faster run first.

A run is stored once only: the results screen hands over a RunRecord, and
submit() refuses a record that was already submitted (pressing Confirm
twice, or coming back to the screen, can't add a duplicate).

Loading drops any entry that doesn't validate and keeps the rest, so one
bad line in a hand-edited file doesn't erase the table.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from dataclasses import dataclass, field
from datetime import date

from src.persistence.storage import data_dir, read_json, write_json_atomic

FILE_NAME = "scores.json"
TABLE_SIZE = 10
NAME_MAX = 10


@dataclass
class RunRecord:
    """One finished run, waiting for a name."""

    score: int
    time: int
    gold: int
    deaths: int
    condor: bool
    day: str = field(default_factory=lambda: date.today().isoformat())
    submitted: bool = False


def valid_entry(entry):
    """True if a loaded entry has every field with a sane type."""
    if not isinstance(entry, dict):
        return False
    numbers = ("score", "time", "gold", "deaths")
    return (isinstance(entry.get("name"), str) and 0 < len(entry["name"]) <= NAME_MAX
            and all(isinstance(entry.get(k), int) and not isinstance(entry.get(k), bool)
                    and entry[k] >= 0 for k in numbers)
            and isinstance(entry.get("condor"), bool)
            and isinstance(entry.get("date"), str))


def sort_key(entry):
    """Higher score first, then the shorter time."""
    return -entry["score"], entry["time"]


class HighScores:
    """The table in memory plus its file."""

    def __init__(self):
        """Load the table (an empty one if missing or damaged)."""
        self.path = data_dir() / FILE_NAME
        self.entries = []
        self.message = None
        data, error = read_json(self.path)
        if error:
            self.message = error
        elif data is not None:
            if isinstance(data, list):
                self.entries = sorted((e for e in data if valid_entry(e)), key=sort_key)
                self.entries = self.entries[:TABLE_SIZE]
            else:
                self.message = f"{FILE_NAME} has the wrong shape; starting a new table"

    def qualifies(self, score):
        """True if a run with this score would enter the table."""
        return len(self.entries) < TABLE_SIZE or score > self.entries[-1]["score"]

    def submit(self, name, record):
        """Add the run once. Returns (rank 0-based or None, error message or None)."""
        if record.submitted:
            return None, None
        record.submitted = True
        entry = {"name": name[:NAME_MAX], "score": record.score, "time": record.time,
                 "gold": record.gold, "deaths": record.deaths, "condor": record.condor,
                 "date": record.day}
        self.entries.append(entry)
        self.entries.sort(key=sort_key)
        rank = self.entries.index(entry)
        self.entries = self.entries[:TABLE_SIZE]
        error = write_json_atomic(self.path, self.entries)
        return (rank if rank < TABLE_SIZE else None), error
