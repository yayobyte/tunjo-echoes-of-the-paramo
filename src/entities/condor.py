"""
The Stone Condor: the mini-boss of the Condor Nest (GDD 5.2).

States (a small state machine; `timer` counts down in each one):
    dormant   a stone statue on its perch until Tunjo comes close
    intro     shakes and glows: the fight is about to start (doors lock)
    idle      waits on its perch, then picks an attack
    rise      flies straight up to the swoop / slam height
    swoop     dives across the arena along a CUBIC BEZIER and rises to the
              other perch; its shadow on the floor warns where it passes
    land      settles on a perch
    aim       telegraph (wings up, glow), then fires a fan of stone
              feathers at Tunjo: 3 in phase 1, 5 in phase 2
    track     (phase 2) hovers above Tunjo, following him
    slam      (phase 2) stops, shivers, then crashes down; on impact two
              shockwaves slide along the floor (jump over them)
    stunned   (after a slam) sits on the floor: the best moment to hit it
    return    flies back to the nearest perch
    defeated  the stone cracks apart (ash bursts)
    freed     the freed, golden condor flies away; the feather is left

Swoop path, from perch A to perch B (dir = +1 if B is to the right):
    P0 = (xa, TOP)              P1 = (xa + dir*180, LOW)
    P2 = (xb - dir*180, LOW)    P3 = (xb, TOP)
B(t) is evaluated with Bernstein polynomials (src/raster/bezier.py).
Its lowest point, at t = 0.5, is y = TOP/4 + 3*LOW/4: with TOP = 120 and
LOW = 530 that's 427 px, so the condor's body passes just above the floor
(y = 456). A standing Tunjo is hit; a jumping one clears it.

Phase 2 starts at half health: brighter cracks, shorter waits, faster
swoops, five feathers, and the slam is added to the attack pool.

Animations: "perch" / "fly", with "_p2" (phase 2) and "_free" (freed)
variants; a sheet without the variants falls back to the plain ones.
Cues for sound and feel: "condor_cry" (the intro), "volley", "slam".

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import random
from math import atan2, cos, pi, radians, sin

from src.core.config import TILE
from src.entities.enemies import Enemy
from src.physics.tiles import ONEWAY, SOLID
from src.raster.bezier import bernstein

TOP = 120.0              # flying height (center y) for swoops and slams
LOW = 530.0              # Bezier control height that sets the dip
SLAM_HEIGHT = 110.0
WAKE_DISTANCE = 280.0    # px: close enough that the statue is on screen when it wakes


def floor_below(grid, x, y):
    """y of the first floor (solid or one-way tile top) at or below y."""
    tx = int(x // TILE)
    for ty in range(max(0, int(y // TILE)), grid.height):
        if grid.get(tx, ty) in (SOLID, ONEWAY):
            return ty * TILE
    return grid.height * TILE


def ease(t):
    """Smooth start and stop: 0..1 -> 0..1."""
    return 0.5 - 0.5 * cos(pi * min(1.0, max(0.0, t)))


class StoneCondor(Enemy):
    """The mini-boss. Its Tiled point is its right-hand perch (feet)."""

    max_hp = 20
    gold = 0
    sprite_key = "stone_condor"
    W, H = 64, 46

    def __init__(self, key, x, y, grid):
        """Perch on (x, y); the second perch mirrors it across the room."""
        super().__init__(key, x, y)
        room_w = grid.pixel_size[0]
        left_x = room_w - x
        # Search the mirrored perch's floor from just above the right perch's
        # height, so both perches are at the same level.
        self.perches = [(left_x, floor_below(grid, left_x, y - 2 * TILE) - self.H / 2),
                        (x, y - self.H / 2)]
        self.perch = 1
        self.x, self.y = self.perches[1]
        self.prev_x, self.prev_y = self.x, self.y
        self.state, self.timer = "dormant", 0.0
        self.time = 0.0
        self.path = None
        self.start = (self.x, self.y)
        self.target = (self.x, self.y)
        self.next_attack = None
        self.attacks_done = 0
        self.rng = random.Random(5)

    # -- geometry --------------------------------------------------------------

    def rect(self):
        """Hitbox centered on (x, y)."""
        return self.x - self.W / 2, self.y - self.H / 2, self.W, self.H

    def render_rect(self, alpha):
        """Interpolated rect."""
        x = self.prev_x + (self.x - self.prev_x) * alpha
        y = self.prev_y + (self.y - self.prev_y) * alpha
        return x - self.W / 2, y - self.H / 2, self.W, self.H

    def contact_rect(self):
        """Harmless while a statue and after defeat."""
        if self.state in ("dormant", "defeated", "freed"):
            return None
        return self.rect()

    @property
    def phase(self):
        """1 above half health, 2 below."""
        return 2 if self.hp <= self.max_hp // 2 else 1

    @property
    def engaged(self):
        """True while the fight is on (the room's doors are locked)."""
        return self.state not in ("dormant", "freed") and not (
            self.state == "defeated" and self.timer <= 0)

    @property
    def telegraphing(self):
        """True while it glows before an attack (the scene draws the glow)."""
        return self.state in ("intro", "aim") or (self.state == "slam" and self.timer > 0)

    # -- damage ------------------------------------------------------------------

    def hit(self, damage, from_x, ctx):
        """Hurt, but never while still a statue or already defeated."""
        if self.state in ("dormant", "defeated", "freed"):
            return False
        self.hp -= damage
        self.flash = 0.1
        if self.hp <= 0:
            self.hp = 0
            self.dead = True
            self.start = (self.x, self.y)        # the shake is centered here
            self.go("defeated", 1.6)
            ctx.events.append(("boss_defeated", self.key))
            return True
        return False

    # -- state machine -------------------------------------------------------------

    def go(self, state, timer=0.0):
        """Enter a state."""
        self.state, self.timer = state, timer

    def update(self, dt, ctx):
        """Advance the current state."""
        self.tick_flash(dt)
        self.prev_x, self.prev_y = self.x, self.y
        self.time += dt
        self.timer -= dt
        px, py = ctx.player.body.center
        fast = 0.7 if self.phase == 2 else 1.0
        state = self.state

        if state == "dormant":
            if abs(px - self.x) < WAKE_DISTANCE and ctx.player.body.on_ground:
                self.go("intro", 1.2)
                ctx.cues.append("condor_cry")
        elif state == "intro":
            self.x = self.perches[self.perch][0] + sin(self.time * 50) * 1.5
            if self.timer <= 0:
                self.x = self.perches[self.perch][0]
                self.go("idle", 0.6)
        elif state == "idle":
            self.facing = 1 if px > self.x else -1
            if self.timer <= 0:
                self.choose_attack()
        elif state == "rise":
            k = ease(1 - self.timer / self.rise_time)
            self.x = self.start[0] + (self.target[0] - self.start[0]) * k
            self.y = self.start[1] + (self.target[1] - self.start[1]) * k
            if self.timer <= 0:
                if self.next_attack == "swoop":
                    self.begin_swoop()
                else:
                    self.go("track", 0.9 * fast)
        elif state == "swoop":
            t = 1 - max(0.0, self.timer) / self.swoop_time
            self.x, self.y = bernstein(*self.path, t)
            self.facing = 1 if self.path[3][0] > self.path[0][0] else -1
            if self.timer <= 0:
                self.start, self.target = (self.x, self.y), self.perches[self.perch]
                self.go("land", 0.45)
        elif state in ("land", "return"):
            duration = 0.45 if state == "land" else 0.7
            k = ease(1 - self.timer / duration)
            self.x = self.start[0] + (self.target[0] - self.start[0]) * k
            self.y = self.start[1] + (self.target[1] - self.start[1]) * k
            if self.timer <= 0:
                self.x, self.y = self.target
                self.go("idle", 1.1 * fast)
        elif state == "aim":
            self.facing = 1 if px > self.x else -1
            if self.timer <= 0:
                self.fire_volley(ctx, px, py)
                self.go("idle", 1.0 * fast)
        elif state == "track":
            # Follow Tunjo's x at a capped speed, high above him.
            step = 300 * dt
            self.x += max(-step, min(step, px - self.x))
            self.facing = 1 if px > self.x else -1
            if self.timer <= 0:
                self.go("slam", 0.35)
        elif state == "slam":
            if self.timer > 0:
                self.x += sin(self.time * 60) * 1.2        # shiver: the telegraph
            else:
                self.y += 1000 * dt
                floor = floor_below(ctx.grid, self.x, self.y - self.H / 2)
                if self.y + self.H / 2 >= floor:
                    self.y = floor - self.H / 2
                    for direction in (-1, 1):
                        ctx.projectiles.spawn("shockwave", self.x + direction * 30,
                                              floor - 9, direction * 300, 0)
                    for _ in range(8):
                        ctx.particles.spawn("ash", self.x, floor - 4)
                    ctx.cues.append("slam")
                    self.go("stunned", 1.0)
        elif state == "stunned":
            if self.timer <= 0:
                self.perch = min((0, 1), key=lambda i: abs(self.perches[i][0] - self.x))
                self.start, self.target = (self.x, self.y), self.perches[self.perch]
                self.go("return", 0.7)
        elif state == "defeated":
            self.x = self.start[0] + sin(self.time * 70) * 2
            if int(self.time * 10) % 2 == 0:
                ctx.particles.spawn("ash", self.x + self.rng.uniform(-30, 30),
                                    self.y + self.rng.uniform(-20, 20))
            if self.timer <= 0:
                for _ in range(16):
                    ctx.particles.spawn("feather", self.x, self.y)
                self.go("freed", 3.0)
        elif state == "freed":
            self.x += 140 * dt
            self.y -= 170 * dt
            self.facing = 1

    def choose_attack(self):
        """Pick the next attack (never the same one three times in a row)."""
        pool = ["swoop", "volley"] + (["slam"] if self.phase == 2 else [])
        choice = self.rng.choice(pool)
        if choice == self.next_attack and self.attacks_done >= 2:
            choice = self.rng.choice([a for a in pool if a != choice])
        self.attacks_done = self.attacks_done + 1 if choice == self.next_attack else 1
        self.next_attack = choice
        if choice == "volley":
            self.go("aim", 0.6 if self.phase == 1 else 0.45)
            return
        self.start = (self.x, self.y)
        self.target = (self.x, TOP if choice == "swoop" else SLAM_HEIGHT)
        self.rise_time = 0.45
        self.go("rise", self.rise_time)

    def begin_swoop(self):
        """Build the Bezier from this perch to the other one."""
        xa = self.x
        self.perch = 1 - self.perch
        xb = self.perches[self.perch][0]
        d = 1 if xb > xa else -1
        self.path = ((xa, TOP), (xa + d * 180, LOW), (xb - d * 180, LOW), (xb, TOP))
        self.swoop_time = 1.5 if self.phase == 1 else 1.1
        self.go("swoop", self.swoop_time)

    def fire_volley(self, ctx, px, py):
        """A fan of feathers aimed at Tunjo."""
        count, spread = (3, 14) if self.phase == 1 else (5, 11)
        speed = 300 if self.phase == 1 else 360
        x, y = self.x + self.facing * 28, self.y - 6
        base = atan2(py - y, px - x)
        for k in range(count):
            a = base + radians(spread * (k - (count - 1) / 2))
            ctx.projectiles.spawn("feather", x, y, cos(a) * speed, sin(a) * speed)
        ctx.cues.append("volley")

    # -- drawing -------------------------------------------------------------------

    def shadow_point(self, grid):
        """(x, floor_y, strength 0..1) for the swoop/slam shadow, or None."""
        if self.state not in ("swoop", "track", "slam", "rise"):
            return None
        floor = floor_below(grid, self.x, self.y + self.H / 2)
        height = floor - (self.y + self.H / 2)
        return self.x, floor, max(0.0, 1 - height / 360)

    def draw(self, surface, offset, alpha, sprites):
        """Perched or flying pose, phase variant, flash on hit."""
        if self.state == "freed" and self.timer <= 0:
            return
        x, y, w, h = self.render_rect(alpha)
        flying = self.state in ("rise", "swoop", "track", "slam", "return", "freed") or (
            self.state == "land" and self.timer > 0.15)
        variant = "_free" if self.state == "freed" else ("_p2" if self.phase == 2 else "")
        name = ("fly" if flying else "perch") + variant
        sprites[self.sprite_key].draw(surface, name, self.time, self.facing,
                                      (x + w / 2, y + h), offset, flash=self.flash > 0)
