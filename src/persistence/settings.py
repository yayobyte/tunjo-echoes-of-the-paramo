"""
Player settings: volumes, fullscreen and screen shake (settings.json).

Each field is validated on its own: a bad value only resets that field to
its default, so one hand-edited mistake doesn't wipe the other settings.
Volumes are steps 0..10. They are stored now; the audio mixer uses them in
Phase 5, and screen shake arrives with the other "juice" in Phase 5.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from dataclasses import asdict, dataclass, fields

from src.persistence.storage import data_dir, read_json, write_json_atomic

FILE_NAME = "settings.json"
VOLUME_STEPS = 10


@dataclass
class Settings:
    """Everything the Options screen changes."""

    master_volume: int = 8
    music_volume: int = 7
    sfx_volume: int = 8
    fullscreen: bool = True
    screen_shake: bool = True

    def save(self):
        """Write settings.json atomically. Returns an error message or None."""
        return write_json_atomic(data_dir() / FILE_NAME, asdict(self))


def load_settings():
    """(Settings, message or None). Never raises: damaged data -> defaults."""
    data, error = read_json(data_dir() / FILE_NAME)
    settings = Settings()
    if data is None:
        return settings, error
    if not isinstance(data, dict):
        return settings, f"{FILE_NAME} has the wrong shape; using defaults"
    for field in fields(Settings):
        value = data.get(field.name)
        if field.type is bool and isinstance(value, bool):
            setattr(settings, field.name, value)
        elif (field.type is int and isinstance(value, int) and not isinstance(value, bool)
              and 0 <= value <= VOLUME_STEPS):
            setattr(settings, field.name, value)
    return settings, None
