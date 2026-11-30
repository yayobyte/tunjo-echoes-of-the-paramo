"""
Progress of the current run: everything that outlives a room.

The save slot (src/persistence/save_slot.py) stores it when Tunjo rests
and reads it back for Continue, which is why it holds plain sets, numbers
and strings only. `killed` is not saved: resting clears it anyway.

Keys of collected or broken things are "<room>:<object name or index>",
so the same pile of gold is never counted twice.

Score at the end of the slice (GDD 4.2, initial values):
    score = 10 * gold + 500 (condor freed) + max(0, 1800 - seconds)
            - 100 * deaths,   never below 0

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from dataclasses import dataclass, field

START_HP = 5
START_GOURDS = 2


@dataclass
class Progress:
    """Run state shared by the play scene, the rooms and (later) the save."""

    gold: int = 0
    deaths: int = 0
    time: float = 0.0
    max_hp: int = START_HP
    max_gourds: int = START_GOURDS
    abilities: set = field(default_factory=set)    # "double_jump"
    items: set = field(default_factory=set)        # "golden_heart"
    collected: set = field(default_factory=set)    # gold piles taken
    broken: set = field(default_factory=set)       # breakable walls opened
    bosses: set = field(default_factory=set)       # "stone_condor"
    killed: set = field(default_factory=set)       # enemies dead until next rest
    visited: set = field(default_factory=set)      # rooms seen (the map screen)
    last_altar: tuple = None                       # (room_id, altar name)
    finished: bool = False

    def rest(self, room_id, altar_name):
        """Resting at an altar: new respawn point; defeated enemies return."""
        self.last_altar = (room_id, altar_name)
        self.killed.clear()

    def score(self):
        """Final score of the run (see the module docstring)."""
        condor = 500 if "stone_condor" in self.bosses else 0
        value = 10 * self.gold + condor + max(0, 1800 - int(self.time)) - 100 * self.deaths
        return max(0, value)
