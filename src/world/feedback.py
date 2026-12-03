"""
Feedback cues: what each gameplay moment sounds and feels like.

The rules (Tunjo, the enemies, the room) never touch the mixer or the
camera. They only report what happened, as cue names:
    Player.events   jump, double_jump, land, attack, pogo, hurt, heal
    ctx.cues        spit, volley, slam, condor_cry (enemies, the boss)
    RoomEntities    enemy_hit, enemy_die, boss_hit, boss_defeated, wall_hit,
                    wall_break, parry, gold, pickup
    PlayScene       door, rest, death, finish
After each physics step the play scene looks every cue up here once and
applies it: a sound (src/audio/), screen shake trauma (src/fx/shake.py)
and a hit-stop (the world freezes for a few hundredths of a second, so a
hit has weight). Changing how the game feels means editing this table.

A cue reported several times in one step (five gold nuggets at once)
plays its sound once per report, but the mixer limits how many copies of
one sound overlap (src/audio/mixer.py).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Cue:
    """sound: a name from src/audio/sfx.py (or None); shake: trauma to add
    (0..1); hitstop: seconds the world freezes."""

    sound: str = None
    shake: float = 0.0
    hitstop: float = 0.0


CUES = {
    # Tunjo
    "jump": Cue("jump"),
    "double_jump": Cue("double_jump"),
    "land": Cue("land"),
    "step": Cue("step"),
    "step_alt": Cue("step_alt"),
    "attack": Cue("slash"),
    "pogo": Cue("pogo", 0.08, 0.03),
    "hurt": Cue("hurt", 0.45, 0.09),
    "heal": Cue("heal"),
    "death": Cue("death", 0.35),
    # Hitting things
    "enemy_hit": Cue("hit", 0.10, 0.045),
    "enemy_die": Cue("enemy_die", 0.22, 0.07),
    "boss_hit": Cue("boss_hit", 0.14, 0.05),
    "boss_defeated": Cue("boss_defeated", 0.8, 0.25),
    "wall_hit": Cue("wall_hit", 0.12, 0.03),
    "wall_break": Cue("wall_break", 0.4, 0.05),
    "seal_break": Cue("seal_break", 0.9, 0.12),      # the Fog Seal giving way: a big moment
    "parry": Cue("parry", 0.06, 0.03),
    # Enemies and the boss
    "spit": Cue("spit"),
    "volley": Cue("volley"),
    "slam": Cue("slam", 0.6, 0.06),
    "condor_cry": Cue("condor_cry", 0.3),
    # The world
    "gold": Cue("gold"),
    "pickup": Cue("pickup"),
    "rest": Cue("rest"),
    "door": Cue("door"),
    "gust": Cue("gust"),
    "finish": Cue("finish"),
}
