"""
Sprite animation driven by sprite-sheet JSON, with code-drawn placeholders
as the fallback.

Every animated character (Tunjo, the enemies, the condor) is an
AnimationSet: named animations ("idle", "run", "walk"...), each a list of
frames with a duration, and a loop or play-once flag. The game only ever
asks for an animation by NAME and the time since it started:

    anims.draw(surface, "run", t, facing, foot_point, camera_offset)

Where the frames come from:
    assets/sprites/<entity>/<entity>.json   written by tools/pack_sheets.py,
    (+ the sheet PNG it names)              from the Tripo -> Blender renders
If that file is missing or damaged, the entity's code-drawn placeholder is
used instead (with a message in the terminal, never a crash). Both give the
same AnimationSet, so swapping placeholder for real art needs zero code
changes: drop the packed sheet in its folder and launch.

Sheet JSON (format "tunjo-sheet/1"):
    {"image": "tunjo.png", "facing": 1,        # 1: drawn facing right, -1: left
     "anchor": [ax, ay],                       # the feet, in frame pixels
     "hitbox": [x, y, w, h],                   # informational (see below)
     "animations": {"idle": {"loop": true,
                             "frames": [{"x": 0, "y": 0, "w": 48, "h": 64,
                                         "duration": 0.083}, ...]}, ...}}
The anchor is the point of the frame drawn at the entity's feet: the
bottom-center of its collision box. The game keeps its own collision boxes
(tuned for play), so the sheet's hitbox is only reported in the overlay.

Missing animations: a sheet may not have every animation the game asks
for (a beginner's Tripo export might only have idle and run). FALLBACKS
says what to show instead ("fall" -> "jump" -> "idle"), and the first
animation of the set is the last resort.

Memory: frames are subsurfaces of one sheet image (no copies). The mirrored
(left-facing) and white hit-flash frames are built once at load. Squash and
stretch uses a few fixed scale levels, each scaled frame built the first
time it is needed and then kept, so nothing is scaled per frame.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import json

import pygame

from src.core.config import GAME_ROOT

SPRITES_DIR = GAME_ROOT / "assets" / "sprites"
SHEET_FORMAT = "tunjo-sheet/1"
SQUASH_LEVELS = 4          # scale levels on each side of 1.0
SQUASH_STEP = 0.07         # height change per level (level 4 = +28 %)

# When an animation is missing, show the next one in its chain.
FALLBACKS = {
    "run": "idle", "jump": "idle", "fall": "jump", "double_jump": "jump",
    "heal": "idle", "hurt": "idle", "dead": "hurt",
    "attack_side": "attack", "attack_up": "attack", "attack_down": "attack",
    "attack": "idle",
    "walk": "idle", "dive": "fly", "puff": "sit",
    "perch_p2": "perch", "fly_p2": "fly", "perch_free": "perch", "fly_free": "fly",
}


class Animation:
    """One named animation: frame indices, their durations, loop or once."""

    __slots__ = ("frames", "durations", "loop", "total")

    def __init__(self, frames, durations, loop):
        """frames: indices into the set's frame list; durations in seconds."""
        self.frames = frames
        self.durations = [max(0.001, d) for d in durations]
        self.loop = loop
        self.total = sum(self.durations)

    def index(self, t):
        """The frame index shown t seconds after the animation started.

        Looping animations wrap around (t mod total); play-once ones hold
        their last frame."""
        if self.loop:
            t %= self.total
        for frame, duration in zip(self.frames, self.durations):
            if t < duration:
                return frame
            t -= duration
        return self.frames[-1]


class AnimationSet:
    """All the animations of one entity, ready to draw in both facings."""

    def __init__(self, name, frames, anchors, animations, source):
        """frames: right-facing Surfaces; anchors: (ax, ay) per frame;
        animations: {name: Animation}; source: "sheet" or "placeholder"."""
        if not animations:
            raise ValueError("no animations")
        self.name = name
        self.source = source
        self.animations = animations
        self.default = next(iter(animations))
        self.frames = {1: frames, -1: [pygame.transform.flip(f, True, False) for f in frames]}
        self.flash = {1: [white_silhouette(f) for f in frames]}
        self.flash[-1] = [pygame.transform.flip(f, True, False) for f in self.flash[1]]
        self.anchors = {1: anchors,
                        -1: [(f.get_width() - ax, ay) for f, (ax, ay) in zip(frames, anchors)]}
        self.resolved = {}
        self.scaled = {}           # (index, facing, flash, level) -> (Surface, anchor)

    def resolve(self, name):
        """The animation to show for a requested name (see FALLBACKS)."""
        if name not in self.resolved:
            found = name
            while found is not None and found not in self.animations:
                found = FALLBACKS.get(found)
            self.resolved[name] = self.animations[found or self.default]
        return self.resolved[name]

    def duration(self, name):
        """Length in seconds of one pass of an animation."""
        return self.resolve(name).total

    def draw(self, surface, name, t, facing, foot, offset, flash=False, squash=0):
        """Blit the frame of `name` at time t with its anchor on foot = (x, y).

        squash: an integer level, + taller and thinner, - shorter and wider."""
        index = self.resolve(name).index(t)
        facing = 1 if facing >= 0 else -1
        if squash:
            image, (ax, ay) = self._squashed(index, facing, flash, squash)
        else:
            image = (self.flash if flash else self.frames)[facing][index]
            ax, ay = self.anchors[facing][index]
        surface.blit(image, (round(foot[0] - ax - offset[0]), round(foot[1] - ay - offset[1])))

    def _squashed(self, index, facing, flash, level):
        """A frame scaled for squash and stretch, built once per level.

        The area is kept (sx = 1 / sy), so a stretched jump looks thinner
        and a squashed landing wider. The anchor scales with the frame, so
        the feet stay on the ground."""
        level = max(-SQUASH_LEVELS, min(SQUASH_LEVELS, level))
        key = (index, facing, flash, level)
        if key not in self.scaled:
            image = (self.flash if flash else self.frames)[facing][index]
            ax, ay = self.anchors[facing][index]
            sy = 1 + level * SQUASH_STEP
            sx = 1 / sy
            w, h = image.get_size()
            size = (max(1, round(w * sx)), max(1, round(h * sy)))
            self.scaled[key] = (pygame.transform.scale(image, size), (ax * sx, ay * sy))
        return self.scaled[key]

    def describe(self):
        """Short text for the F3 overlay, e.g. "tunjo: sheet (24 frames)"."""
        return f"{self.name}: {self.source} ({len(self.frames[1])} frames)"


def white_silhouette(surface):
    """Same shape, solid white: the hit flash."""
    mask = pygame.mask.from_surface(surface)
    return mask.to_surface(setcolor=(255, 255, 255, 235), unsetcolor=(0, 0, 0, 0)).convert_alpha()


def from_frames(name, animations, anchor=None):
    """Build an AnimationSet from Surfaces drawn in code (placeholders).

    animations: {name: (list of Surfaces, seconds per frame, loop)}, all
    facing right. anchor: (ax, ay) for every frame, or None for the
    bottom-center of each frame. A Surface used by several animations is
    stored once."""
    frames, anchors, index_of, result = [], [], {}, {}
    for anim_name, (surfaces, seconds, loop) in animations.items():
        indices = []
        for s in surfaces:
            if id(s) not in index_of:
                index_of[id(s)] = len(frames)
                frames.append(s.convert_alpha())
                anchors.append(anchor or (s.get_width() / 2, s.get_height()))
            indices.append(index_of[id(s)])
        result[anim_name] = Animation(indices, [seconds] * len(indices), loop)
    return AnimationSet(name, frames, anchors, result, "placeholder")


def from_sheet(name, path):
    """Build an AnimationSet from a packed sheet's JSON file (see the module
    docstring). Raises on a bad file; load_animations() catches it."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("format") != SHEET_FORMAT:
        raise ValueError(f"format is {data.get('format')!r}, expected {SHEET_FORMAT!r}")
    sheet = pygame.image.load(str(path.parent / data["image"])).convert_alpha()
    mirrored = data.get("facing", 1) == -1        # drawn facing left: flip to the right
    default_anchor = data["anchor"]
    fps = float(data.get("fps", 12))
    frames, anchors, animations = [], [], {}
    for anim_name, anim in data["animations"].items():
        indices, durations = [], []
        for f in anim["frames"]:
            rect = pygame.Rect(int(f["x"]), int(f["y"]), int(f["w"]), int(f["h"]))
            image = sheet.subsurface(rect)        # ValueError if outside the sheet
            ax, ay = f.get("anchor", default_anchor)
            if mirrored:
                image = pygame.transform.flip(image, True, False)
                ax = rect.width - ax
            indices.append(len(frames))
            frames.append(image)
            anchors.append((float(ax), float(ay)))
            durations.append(float(f.get("duration", 1 / fps)))
        if indices:
            animations[anim_name] = Animation(indices, durations, bool(anim.get("loop", True)))
    anims = AnimationSet(name, frames, anchors, animations, "sheet")
    anims.hitbox = data.get("hitbox")
    return anims


def load_animations(name, placeholder):
    """The entity's packed sheet if there is a valid one, else placeholder().

    name: the folder and file name under assets/sprites/ (e.g. "tunjo").
    placeholder: a function that draws the code-made AnimationSet."""
    path = SPRITES_DIR / name / f"{name}.json"
    if path.is_file():
        try:
            return from_sheet(name, path)
        except (OSError, ValueError, KeyError, TypeError, pygame.error) as error:
            print(f"[sprites] {path.relative_to(GAME_ROOT)}: {error}. "
                  f"Using the code-drawn placeholder.", flush=True)
    return placeholder()
