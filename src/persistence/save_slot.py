"""
The single save slot (save.json).

Written when Tunjo rests at an altar; read by Continue, which restarts the
run at that altar with the saved progress (not at an exact position, and
the main menu says so). Deleted when a run reaches the temple gate.

Stored (GDD 4.2): last altar, abilities, max health, gourds, items, gold,
deaths, run time, collected gold piles, broken walls, beaten bosses and
visited rooms.

Validation: every field must have the right type and a sane value, and the
altar's room must still exist in world.json. Anything wrong means the save
is ignored (with a message in the main menu), never a crash.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from src.core.progress import Progress
from src.persistence.storage import data_dir, delete_file, read_json, write_json_atomic

FILE_NAME = "save.json"
VERSION = 1
SETS = ("abilities", "items", "collected", "broken", "bosses", "visited")


def progress_to_dict(progress):
    """Plain JSON-friendly dict of a Progress (sets become sorted lists)."""
    data = {"version": VERSION,
            "last_altar": list(progress.last_altar) if progress.last_altar else None,
            "gold": progress.gold, "deaths": progress.deaths,
            "time": round(progress.time, 2),
            "max_hp": progress.max_hp, "max_gourds": progress.max_gourds}
    for name in SETS:
        data[name] = sorted(getattr(progress, name))
    return data


def progress_from_dict(data, room_ids):
    """Progress from saved data, or raise ValueError saying what's wrong."""
    if not isinstance(data, dict) or data.get("version") != VERSION:
        raise ValueError("unknown save format")
    progress = Progress()
    for name, low, high in (("gold", 0, 10**6), ("deaths", 0, 10**6),
                            ("max_hp", 1, 20), ("max_gourds", 0, 10)):
        value = data.get(name)
        if not isinstance(value, int) or isinstance(value, bool) or not low <= value <= high:
            raise ValueError(f"bad value for {name}")
        setattr(progress, name, value)
    time = data.get("time")
    if not isinstance(time, (int, float)) or isinstance(time, bool) or not 0 <= time < 10**7:
        raise ValueError("bad value for time")
    progress.time = float(time)
    for name in SETS:
        values = data.get(name)
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            raise ValueError(f"bad list for {name}")
        setattr(progress, name, set(values))
    altar = data.get("last_altar")
    if altar is not None:
        if (not isinstance(altar, list) or len(altar) != 2
                or not all(isinstance(v, str) for v in altar) or altar[0] not in room_ids):
            raise ValueError("bad last altar")
        progress.last_altar = tuple(altar)
    return progress


class SaveSlot:
    """Load, write and delete the one save slot."""

    def __init__(self, room_ids):
        """room_ids: the rooms of world.json, to validate the saved altar."""
        self.path = data_dir() / FILE_NAME
        self.room_ids = set(room_ids)

    def exists(self):
        """True if a save file is there (it may still turn out invalid)."""
        return self.path.exists()

    def load(self):
        """(Progress or None, message or None)."""
        data, error = read_json(self.path)
        if data is None:
            return None, error
        try:
            return progress_from_dict(data, self.room_ids), None
        except ValueError as problem:
            return None, f"The saved game could not be read ({problem}); it was ignored"

    def save(self, progress):
        """Write the slot atomically. Returns an error message or None."""
        return write_json_atomic(self.path, progress_to_dict(progress))

    def delete(self):
        """Remove the slot (the run is over). Returns an error message or None."""
        return delete_file(self.path)
