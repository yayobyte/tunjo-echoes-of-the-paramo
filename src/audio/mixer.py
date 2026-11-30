"""
AudioManager: the only part of the game that touches pygame.mixer.

The rest of the game asks for sounds by NAME (src/audio/sfx.py), and each
screen says which music it wants (a `music` attribute: the play scene
gives its room's Tiled `music` property, the menus "menu"). It never waits
for a sound to finish: the mixer plays in the background.

Output: 44100 Hz, signed 16-bit, stereo, 512-sample buffer (about 11.6 ms
of audio per block). Requested with pre_init() before pygame.init().

Channels (16 voices, all reserved, so pygame never picks one on its own):
    0        outcome sounds (death, boss defeated, the end): stops every
             other effect first, so the result is always heard
    1        Tunjo's own sounds (hurt, heal, pickup, rest): the newest
             replaces the previous one
    2..13    everything else. A free channel is taken; when all are busy,
             an "action" sound may take over one playing a "detail" sound
             (gold, a landing, a menu tick); otherwise it's skipped. At most
             MAX_COPIES of one sound overlap, and the same sound can't
             restart within MIN_GAP s (five nuggets at once = one tinkle).
    14, 15   music, so two tracks can crossfade (below)

Music and crossfading: pygame.mixer.music streams only ONE track at a
time, so it can't overlap two. Music is played instead as Sound objects on
the two music channels: the new track fades in on one while the old one
fades out on the other (CROSSFADE seconds). The cost is memory: a Sound is
decoded in full, 44100 x 2 channels x 2 bytes = 176 KB per second of
music (a 2-minute loop is about 21 MB). At most two tracks are held: the
old one is dropped as soon as its fade ends. The F3 overlay shows the MB.
Tracks are found by name in assets/audio/music/ (<name>.ogg, .wav, .mp3 or
.flac); a missing track is silence, with one notice in the terminal.

Volumes: effective = master/10 x (music or SFX)/10, from the Options
screen, applied at once.

Ducking: a sound longer than DUCK_MIN seconds (the musical stingers in
assets/audio/sfx/: an ability gained, the condor freed, the end) would
clash with the music, so while one plays the music is lowered to
DUCK_LEVEL of its volume. The level eases down and back up at DUCK_SPEED
per second (no step), updated once per frame in update().

Works muted: if there is no audio device, the mixer doesn't start and
every method does nothing (the F3 overlay says why). The game never
depends on a sound having played.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import time

import pygame

from src.audio.sfx import ACTION, DETAIL, OUTCOME, PLAYER, SOUNDS
from src.audio.synth import render
from src.core.config import GAME_ROOT
from src.persistence.settings import VOLUME_STEPS

AUDIO_DIR = GAME_ROOT / "assets" / "audio"
MUSIC_DIR = AUDIO_DIR / "music"
SFX_DIR = AUDIO_DIR / "sfx"
EXTENSIONS = (".ogg", ".wav", ".mp3", ".flac")

FREQUENCY, SAMPLE_SIZE, OUTPUTS, BUFFER = 44100, -16, 2, 512
NUM_CHANNELS = 16
OUTCOME_CHANNEL, PLAYER_CHANNEL = 0, 1
COMMON = range(2, 14)
MUSIC_CHANNELS = (14, 15)
CROSSFADE = 1.6          # s
MAX_COPIES = 2
MIN_GAP = 0.04           # s
DUCK_MIN = 1.5           # s: effects longer than this lower the music while they play
DUCK_LEVEL = 0.35        # music volume factor while ducked
DUCK_SPEED = 3.0         # volume factor change per second (0.35 <-> 1 in about 0.2 s)


def pre_init():
    """Request the mixer format; call before pygame.init()."""
    pygame.mixer.pre_init(FREQUENCY, SAMPLE_SIZE, OUTPUTS, BUFFER)


def find_file(folder, name):
    """folder/name.<ext> for the first supported extension that exists."""
    for ext in EXTENSIONS:
        path = folder / f"{name}{ext}"
        if path.is_file():
            return path
    return None


class AudioManager:
    """Sound effects with a voice policy, and crossfaded music."""

    def __init__(self, settings):
        """Start the mixer if possible and prepare every sound effect once."""
        self.enabled = False
        self.reason = ""
        self.sounds = {}                     # name -> (priority, Sound)
        self.files = self.synthesized = 0
        self.build_ms = 0.0
        self.playing = {}                    # channel index -> sound name
        self.last_start = {}
        self.music_name = None
        self.music_slot = 0                  # which of MUSIC_CHANNELS is current
        self.tracks = [None, None]           # (name, Sound) per music channel
        self.missing = set()                 # music names with no file (warned once)
        self.music_volume = self.sfx_volume = 0.0
        self.long_sounds = set()             # effect names that duck the music
        self.duck = 1.0                      # current music volume factor
        self.duck_until = 0.0                # perf_counter time the ducking ends
        self.last_update = time.perf_counter()
        self.fade_until = 0.0                # perf_counter time the crossfade ends
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init()
        except pygame.error as error:
            self.reason = str(error)
        mixer = pygame.mixer.get_init()
        if mixer is None:
            self.reason = self.reason or "no audio device"
            print(f"[audio] muted: {self.reason}", flush=True)
        else:
            self.enabled = True
            pygame.mixer.set_num_channels(NUM_CHANNELS)
            pygame.mixer.set_reserved(NUM_CHANNELS)
            self.channels = [pygame.mixer.Channel(i) for i in range(NUM_CHANNELS)]
            self.format = mixer
            started = time.perf_counter()
            for name, (priority, voices) in SOUNDS.items():
                sound = self._load_effect(name, voices)
                if sound is not None:
                    self.sounds[name] = (priority, sound)
                    if sound.get_length() > DUCK_MIN:
                        self.long_sounds.add(name)
            self.build_ms = (time.perf_counter() - started) * 1000
        self.apply_settings(settings)

    def _load_effect(self, name, voices):
        """A recorded file from assets/audio/sfx/ if present, else the synth."""
        path = find_file(SFX_DIR, name)
        if path:
            try:
                sound = pygame.mixer.Sound(str(path))
                self.files += 1
                return sound
            except pygame.error as error:
                print(f"[audio] {path.name}: {error}; using the synthesized sound", flush=True)
        rate, size, channels = self.format
        if size != SAMPLE_SIZE:                  # the synth writes signed 16-bit only
            return None
        self.synthesized += 1
        return pygame.mixer.Sound(buffer=render(voices, rate, channels))

    # -- settings ----------------------------------------------------------------

    def apply_settings(self, settings):
        """Volumes from the Options screen (0..10 steps), applied now."""
        master = settings.master_volume / VOLUME_STEPS
        self.sfx_volume = master * settings.sfx_volume / VOLUME_STEPS
        self.music_volume = master * settings.music_volume / VOLUME_STEPS
        if self.enabled:
            self.channels[MUSIC_CHANNELS[self.music_slot]].set_volume(
                self.music_volume * self.duck)

    # -- sound effects -----------------------------------------------------------

    def play(self, name):
        """Play a sound effect by name, following the voice policy."""
        if not self.enabled or name not in self.sounds or self.sfx_volume <= 0:
            return
        now = time.perf_counter()
        if now - self.last_start.get(name, -1.0) < MIN_GAP:
            return
        priority, sound = self.sounds[name]
        index = self._pick_channel(name, priority)
        if index is None:
            return
        channel = self.channels[index]
        channel.set_volume(self.sfx_volume)
        channel.play(sound)
        self.playing[index] = name
        self.last_start[name] = now
        if name in self.long_sounds:             # a stinger: lower the music meanwhile
            self.duck_until = max(self.duck_until, now + sound.get_length())

    def _pick_channel(self, name, priority):
        """The channel index for a new sound, or None to skip it."""
        if priority == OUTCOME:
            for index in (PLAYER_CHANNEL, *COMMON):
                self.channels[index].stop()
            return OUTCOME_CHANNEL
        if priority == PLAYER:
            return PLAYER_CHANNEL
        busy = [i for i in COMMON if self.channels[i].get_busy()]
        if sum(1 for i in busy if self.playing.get(i) == name) >= MAX_COPIES:
            return None
        for index in COMMON:
            if index not in busy:
                return index
        if priority >= ACTION:                   # take over a detail sound
            for index in busy:
                if SOUNDS.get(self.playing.get(index), (DETAIL,))[0] == DETAIL:
                    self.channels[index].stop()
                    return index
        return None

    # -- music ---------------------------------------------------------------------

    def update(self, music=None):
        """Once per frame: switch music if the screen asks for another track,
        ease the ducking, and drop the old track once its fade-out has ended."""
        if not self.enabled:
            return
        now = time.perf_counter()
        dt, self.last_update = now - self.last_update, now
        target = DUCK_LEVEL if now < self.duck_until else 1.0
        if self.duck != target:
            step = DUCK_SPEED * dt
            self.duck = (max(target, self.duck - step) if self.duck > target
                         else min(target, self.duck + step))
        # SDL's fade-in drives the channel volume itself, so the music volume
        # is only set once the crossfade has ended; from then on it follows
        # the ducking (and corrects a fade that ended at the undocked level).
        if now >= self.fade_until:
            channel = self.channels[MUSIC_CHANNELS[self.music_slot]]
            wanted = self.music_volume * self.duck
            if abs(channel.get_volume() - wanted) > 0.01:
                channel.set_volume(wanted)
        if music is not None and music != self.music_name:
            self.set_music(music)
        old = 1 - self.music_slot
        if self.tracks[old] and not self.channels[MUSIC_CHANNELS[old]].get_busy():
            self.tracks[old] = None              # freed: only the current track stays

    def set_music(self, name):
        """Crossfade to the track called name (silence if it has no file)."""
        self.music_name = name
        fade_ms = int(CROSSFADE * 1000)
        self.fade_until = time.perf_counter() + CROSSFADE
        old = self.music_slot
        new = 1 - old
        self.channels[MUSIC_CHANNELS[old]].fadeout(fade_ms)
        reuse = self.tracks[new] if self.tracks[new] and self.tracks[new][0] == name else None
        self.music_slot = new
        if reuse is None:
            path = find_file(MUSIC_DIR, name)
            if path is None:
                if name not in self.missing:
                    self.missing.add(name)
                    print(f"[audio] no music file for '{name}' in assets/audio/music/; "
                          f"silent there", flush=True)
                self.tracks[new] = None
                return
            try:
                reuse = (name, pygame.mixer.Sound(str(path)))
            except pygame.error as error:
                print(f"[audio] {path.name}: {error}", flush=True)
                self.tracks[new] = None
                return
        self.tracks[new] = reuse
        channel = self.channels[MUSIC_CHANNELS[new]]
        channel.stop()
        channel.set_volume(self.music_volume * self.duck)    # the fade-in rises to this
        channel.play(reuse[1], loops=-1, fade_ms=fade_ms)

    # -- overlay -----------------------------------------------------------------------

    def describe(self):
        """One line for the F3 overlay."""
        if not self.enabled:
            return f"audio: muted ({self.reason})"
        rate, _, outputs = self.format
        held = [t for t in self.tracks if t]
        mb = sum(t[1].get_length() * rate * outputs * 2 for t in held) / 1e6
        busy = sum(1 for c in self.channels[:MUSIC_CHANNELS[0]] if c.get_busy())
        current = self.tracks[self.music_slot]
        music = (f"{self.music_name}" if current else
                 f"{self.music_name} (no file)" if self.music_name else "none")
        duck = f" ducked {self.duck:.2f}" if self.duck < 1 else ""
        return (f"audio: music={music}{duck} [{len(held)} held, {mb:.1f} MB]  "
                f"sfx {busy}/{MUSIC_CHANNELS[0]} busy, {self.files} files + "
                f"{self.synthesized} synth ({self.build_ms:.0f} ms)")
