"""
The sound effect bank: every SFX name, its priority, and the placeholder
recipe the synthesizer (synth.py) renders when there's no recorded file.

Replacing a placeholder needs no code: put a file named after the sound in
assets/audio/sfx/ (e.g. assets/audio/sfx/jump.wav, or .ogg) and it is used
instead. List the file and its license in assets/CREDITS.md.

Priorities (the mixer's voice policy, src/audio/mixer.py):
    3  outcome   death, boss defeated, the end: its own channel, and it
                 silences the other effects
    2  player    Tunjo hurt, healed, an ability, a rest: its own channel,
                 the newest replaces the previous one
    1  action    hits, jumps, attacks, enemy attacks
    0  detail    gold, landings, menu ticks: skipped first when busy

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from src.audio.synth import Voice

OUTCOME, PLAYER, ACTION, DETAIL = 3, 2, 1, 0

SOUNDS = {
    # -- Tunjo -----------------------------------------------------------------
    "jump": (ACTION, [Voice("square", 240, slide=2.2, sustain=0.04, decay=0.08, duty=0.3,
                            volume=0.22)]),
    "double_jump": (ACTION, [Voice("square", 380, slide=2.6, sustain=0.03, decay=0.1,
                                   duty=0.25, arp_time=0.05, arp_ratio=1.5, volume=0.2),
                             Voice("noise", 7000, sustain=0.02, decay=0.12, smooth=0.3,
                                   volume=0.12)]),
    "land": (DETAIL, [Voice("noise", 900, slide=-2, sustain=0.01, decay=0.07, smooth=0.25,
                            volume=0.35)]),
    # Footsteps: two variants, alternated left/right while running (play_scene).
    "step": (DETAIL, [Voice("noise", 520, slide=-1.5, sustain=0.008, decay=0.05, smooth=0.55,
                            volume=0.16)]),
    "step_alt": (DETAIL, [Voice("noise", 600, slide=-1.7, sustain=0.008, decay=0.045,
                                smooth=0.55, volume=0.15)]),
    "slash": (ACTION, [Voice("noise", 5000, slide=-3, attack=0.01, sustain=0.02, decay=0.1,
                             smooth=0.45, volume=0.3)]),
    "pogo": (ACTION, [Voice("square", 520, slide=1.8, sustain=0.03, decay=0.08, duty=0.4,
                            volume=0.2)]),
    "hurt": (PLAYER, [Voice("saw", 320, slide=-2.5, sustain=0.06, decay=0.2, punch=0.6,
                            vib_depth=1.5, vib_rate=30, volume=0.32),
                      Voice("noise", 1800, sustain=0.03, decay=0.12, smooth=0.4,
                            volume=0.2)]),
    "heal": (PLAYER, [Voice("sine", 523, sustain=0.08, decay=0.12, volume=0.3),
                      Voice("sine", 659, delay=0.08, sustain=0.08, decay=0.14, volume=0.3),
                      Voice("sine", 784, delay=0.16, sustain=0.1, decay=0.3, volume=0.3)]),
    "death": (OUTCOME, [Voice("saw", 300, slide=-1.4, attack=0.02, sustain=0.3, decay=0.6,
                              vib_depth=0.8, vib_rate=6, smooth=0.3, volume=0.35)]),
    # -- hitting things ----------------------------------------------------------
    "hit": (ACTION, [Voice("square", 200, slide=-3, sustain=0.02, decay=0.07, punch=0.8,
                           duty=0.5, volume=0.28),
                     Voice("noise", 3000, sustain=0.01, decay=0.06, volume=0.18)]),
    "enemy_die": (ACTION, [Voice("noise", 1400, slide=-2.5, sustain=0.05, decay=0.28,
                                 smooth=0.35, volume=0.38),
                           Voice("square", 300, slide=-3.5, sustain=0.03, decay=0.15,
                                 volume=0.15)]),
    "boss_hit": (ACTION, [Voice("square", 140, slide=-2.5, sustain=0.03, decay=0.1, punch=0.8,
                                volume=0.3),
                          Voice("noise", 1500, sustain=0.02, decay=0.12, smooth=0.5,
                                volume=0.25)]),
    "boss_defeated": (OUTCOME, [Voice("noise", 600, slide=-1.5, sustain=0.2, decay=0.8,
                                      smooth=0.3, volume=0.4),
                                Voice("sine", 392, delay=0.6, sustain=0.12, decay=0.2,
                                      volume=0.3),
                                Voice("sine", 523, delay=0.76, sustain=0.12, decay=0.2,
                                      volume=0.3),
                                Voice("sine", 659, delay=0.92, sustain=0.2, decay=0.6,
                                      volume=0.3)]),
    "wall_hit": (ACTION, [Voice("noise", 700, slide=-1.5, sustain=0.02, decay=0.1,
                                smooth=0.4, volume=0.35)]),
    "wall_break": (ACTION, [Voice("noise", 500, slide=-1.8, sustain=0.08, decay=0.45,
                                  smooth=0.3, volume=0.45)]),
    "parry": (ACTION, [Voice("square", 1200, slide=-1.0, sustain=0.01, decay=0.06, duty=0.2,
                             volume=0.18)]),
    # -- enemies and the boss -----------------------------------------------------
    "spit": (ACTION, [Voice("sine", 180, slide=2.5, sustain=0.03, decay=0.07, volume=0.3)]),
    "volley": (ACTION, [Voice("noise", 6000, slide=-2, attack=0.03, sustain=0.05, decay=0.15,
                              smooth=0.35, volume=0.28)]),
    "slam": (ACTION, [Voice("noise", 260, slide=-1.2, sustain=0.1, decay=0.45, punch=0.8,
                            smooth=0.25, volume=0.5),
                      Voice("sine", 70, slide=-1, sustain=0.1, decay=0.3, volume=0.4)]),
    "condor_cry": (ACTION, [Voice("saw", 950, slide=-0.9, attack=0.04, sustain=0.3,
                                  decay=0.35, vib_depth=0.6, vib_rate=12, smooth=0.35,
                                  volume=0.28)]),
    # -- the world --------------------------------------------------------------------
    "gold": (DETAIL, [Voice("square", 1320, sustain=0.02, decay=0.05, duty=0.25,
                            arp_time=0.03, arp_ratio=1.335, volume=0.13)]),
    "pickup": (PLAYER, [Voice("square", 523, sustain=0.07, decay=0.05, duty=0.3, volume=0.2),
                        Voice("square", 659, delay=0.09, sustain=0.07, decay=0.05, duty=0.3,
                              volume=0.2),
                        Voice("square", 784, delay=0.18, sustain=0.07, decay=0.05, duty=0.3,
                              volume=0.2),
                        Voice("square", 1047, delay=0.27, sustain=0.12, decay=0.3, duty=0.3,
                              volume=0.2)]),
    "rest": (PLAYER, [Voice("sine", 392, attack=0.05, sustain=0.3, decay=0.6, volume=0.25),
                      Voice("sine", 587, delay=0.12, attack=0.05, sustain=0.3, decay=0.6,
                            volume=0.2),
                      Voice("sine", 784, delay=0.24, attack=0.05, sustain=0.3, decay=0.7,
                            volume=0.15)]),
    # The Fog Seal giving way: a long stone rumble with a rising gold shimmer.
    "seal_break": (OUTCOME, [Voice("noise", 320, slide=-1.0, attack=0.02, sustain=0.35,
                                   decay=1.1, smooth=0.7, punch=0.5, volume=0.5),
                             Voice("sine", 523, delay=0.35, attack=0.05, sustain=0.2,
                                   decay=0.8, arp_time=0.12, arp_ratio=1.25, volume=0.16),
                             Voice("sine", 1047, delay=0.6, attack=0.1, sustain=0.3,
                                   decay=1.0, volume=0.1)]),
    # The rising wind: a soft whoosh that swells and falls (an updraft entered).
    "gust": (DETAIL, [Voice("noise", 700, slide=1.2, attack=0.12, sustain=0.08, decay=0.3,
                            smooth=0.6, volume=0.22)]),
    "door": (DETAIL, [Voice("noise", 1200, slide=1, attack=0.08, sustain=0.04, decay=0.16,
                            smooth=0.15, volume=0.3)]),
    "finish": (OUTCOME, [Voice("sine", 523, sustain=0.15, decay=0.1, volume=0.28),
                         Voice("sine", 659, delay=0.18, sustain=0.15, decay=0.1, volume=0.28),
                         Voice("sine", 784, delay=0.36, sustain=0.15, decay=0.1, volume=0.28),
                         Voice("sine", 1047, delay=0.54, sustain=0.4, decay=0.9, volume=0.28)]),
    # -- menus ---------------------------------------------------------------------------
    "ui_move": (DETAIL, [Voice("square", 660, sustain=0.015, decay=0.03, duty=0.25,
                               volume=0.1)]),
    "ui_confirm": (DETAIL, [Voice("square", 880, sustain=0.03, decay=0.06, duty=0.25,
                                  arp_time=0.04, arp_ratio=1.5, volume=0.12)]),
    "ui_back": (DETAIL, [Voice("square", 520, slide=-1.5, sustain=0.03, decay=0.06,
                               duty=0.25, volume=0.12)]),
}
