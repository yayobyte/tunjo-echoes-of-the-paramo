"""
The three regular enemies (GDD 5.2) and their shared base class.

    Moss Beetle (crawler)  patrols; turns at walls, ledges and spikes. 2 HP.
    Fog Moth (flyer)       hovers; when Tunjo is near it glows (telegraph),
                           then dives in a straight line and flies back. 2 HP.
    Lagoon Toad (spitter)  sits; every SPIT_PERIOD s it puffs up (telegraph)
                           and lobs a glob on a parabola at Tunjo. 3 HP.

Every enemy deals contact damage, flashes white when hit, is knocked back
(except the heavy toad), and drops gold nuggets when defeated.

Drawing: each kind names its AnimationSet (`sprite_key`, a folder under
assets/sprites/) and says which animation to show and its clock
(animation()). The frames come from a packed sheet or the code-drawn
placeholder in sprites.py. Sounds the room should play go to ctx.cues.

The toad's aim solves the projectile motion for a chosen flight time T:
    x(T) = x0 + vx T             ->  vx = dx / T
    y(T) = y0 + vy T + g T^2 / 2 ->  vy = (dy - g T^2 / 2) / T
T grows with the distance, so far shots arc higher instead of flying flat.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from dataclasses import dataclass
from math import hypot, sin

from src.core.config import TILE
from src.physics.body import Body
from src.physics.tiles import ONEWAY, SOLID, SPIKE

GRAVITY = 2000.0
FLASH_TIME = 0.1
SPIT_GRAVITY = 900.0     # must match projectiles.KINDS["spit"]


@dataclass
class Context:
    """What an enemy may look at or act on during its update."""

    grid: object
    player: object
    projectiles: object
    particles: object
    sprites: dict
    events: list          # (name, data) for the room (e.g. boss defeated)
    cues: list            # sound / feel cue names (src/world/feedback.py)


class Enemy:
    """Shared state: health, hit flash, knockback, death."""

    max_hp = 2
    gold = 3
    sprite_key = ""

    def __init__(self, key, x, y):
        """key identifies the enemy in the save data; (x, y) is its Tiled point."""
        self.key = key
        self.hp = self.max_hp
        self.flash = 0.0
        self.dead = False
        self.facing = -1
        self.home = (x, y)

    # Subclasses provide rect(), render_rect(alpha) and update(dt, ctx).

    def contact_rect(self):
        """Where touching the enemy hurts Tunjo (None = harmless now)."""
        return None if self.dead else self.rect()

    def hit(self, damage, from_x, ctx):
        """Take a slash. Returns True if the enemy died from it."""
        if self.dead:
            return False
        self.hp -= damage
        self.flash = FLASH_TIME
        self.knockback(1 if self.rect()[0] + self.rect()[2] / 2 > from_x else -1)
        if self.hp <= 0:
            self.dead = True
            x, y, w, h = self.rect()
            for _ in range(10):
                ctx.particles.spawn("ash", x + w / 2, y + h / 2)
            return True
        return False

    def knockback(self, direction):
        """Pushed away from the hit; subclasses decide how."""

    def tick_flash(self, dt):
        """Count down the white hit flash."""
        self.flash = max(0.0, self.flash - dt)

    def draw(self, surface, offset, alpha, sprites):
        """The current animation frame, its anchor at the bottom-center of
        the interpolated rect; white while flashing."""
        x, y, w, h = self.render_rect(alpha)
        name, t = self.animation()
        sprites[self.sprite_key].draw(surface, name, t, self.facing, (x + w / 2, y + h),
                                      offset, flash=self.flash > 0)


class Crawler(Enemy):
    """Moss Beetle: walks back and forth on its platform."""

    max_hp = 2
    gold = 3
    sprite_key = "moss_beetle"
    SPEED = 45.0
    W, H = 28, 18

    def __init__(self, key, x, y):
        """Stand on the floor at point (x, y)."""
        super().__init__(key, x, y)
        self.body = Body(x - self.W / 2, y - self.H, self.W, self.H)
        self.knock_timer = 0.0
        self.walk_time = 0.0

    def rect(self):
        """Hitbox."""
        b = self.body
        return b.x, b.y, b.width, b.height

    def render_rect(self, alpha):
        """Rect interpolated between the last two steps."""
        b = self.body
        return (b.prev_x + (b.x - b.prev_x) * alpha, b.prev_y + (b.y - b.prev_y) * alpha,
                b.width, b.height)

    def knockback(self, direction):
        """Short shove away from the slash."""
        self.body.vx = 180 * direction
        self.knock_timer = 0.15

    def update(self, dt, ctx):
        """Patrol: turn at walls, at the edge of the floor and before spikes."""
        self.tick_flash(dt)
        body, grid = self.body, ctx.grid
        if self.knock_timer > 0:
            self.knock_timer -= dt
        else:
            body.vx = self.facing * self.SPEED
            self.walk_time += dt
        body.vy = min(body.vy + GRAVITY * dt, 900)
        body.move(grid, dt)
        if self.knock_timer > 0:
            return
        if body.hit_wall:
            self.facing = -body.hit_wall
        elif body.on_ground:
            # Probe one pixel beyond the front foot: floor below, spikes ahead.
            front = body.x + body.width + 1 if self.facing > 0 else body.x - 1
            tx = int(front // TILE)
            below = grid.get(tx, int((body.bottom + 1) // TILE))
            ahead = grid.get(tx, int((body.bottom - 1) // TILE))
            if below not in (SOLID, ONEWAY) or ahead == SPIKE:
                self.facing = -self.facing

    def animation(self):
        """The walk cycle, clocked by the time spent walking."""
        return "walk", self.walk_time


class Flyer(Enemy):
    """Fog Moth: hover, telegraph, dive, recover."""

    max_hp = 2
    gold = 3
    sprite_key = "fog_moth"
    W, H = 26, 20
    NOTICE = 200.0        # px: starts the telegraph when Tunjo is this close
    TELEGRAPH = 0.5
    DIVE_SPEED = 330.0
    DIVE_TIME = 0.8
    RETURN_SPEED = 110.0
    REST = 1.2            # s before it can dive again

    def __init__(self, key, x, y):
        """Hover around the point (x, y)."""
        super().__init__(key, x, y)
        self.x, self.y = float(x), float(y)
        self.prev_x, self.prev_y = self.x, self.y
        self.state = "hover"
        self.timer = 0.0
        self.time = 0.0
        self.vx = self.vy = 0.0

    def rect(self):
        """Hitbox centered on (x, y)."""
        return self.x - self.W / 2, self.y - self.H / 2, self.W, self.H

    def render_rect(self, alpha):
        """Interpolated rect."""
        x = self.prev_x + (self.x - self.prev_x) * alpha
        y = self.prev_y + (self.y - self.prev_y) * alpha
        return x - self.W / 2, y - self.H / 2, self.W, self.H

    def knockback(self, direction):
        """Bounced away; it then flies home."""
        self.vx, self.vy = 200 * direction, -60
        self.state, self.timer = "stunned", 0.2

    @property
    def telegraphing(self):
        """True while it glows before a dive (the scene draws the glow)."""
        return self.state == "telegraph"

    def update(self, dt, ctx):
        """Run the hover / telegraph / dive / return cycle."""
        self.tick_flash(dt)
        self.prev_x, self.prev_y = self.x, self.y
        self.time += dt
        self.timer -= dt
        px, py = ctx.player.body.center
        hx, hy = self.home

        if self.state == "hover":
            # Lazy figure: two sines at different rates around home.
            self.x = hx + sin(self.time * 0.7) * 20
            self.y = hy + sin(self.time * 2.0) * 8
            self.facing = 1 if px > self.x else -1
            if self.timer <= 0 and hypot(px - self.x, py - self.y) < self.NOTICE:
                self.state, self.timer = "telegraph", self.TELEGRAPH
        elif self.state == "telegraph":
            self.x += sin(self.time * 60) * 0.6            # shiver
            if self.timer <= 0:
                d = max(1.0, hypot(px - self.x, py - self.y))
                self.vx = (px - self.x) / d * self.DIVE_SPEED
                self.vy = (py - self.y) / d * self.DIVE_SPEED
                self.state, self.timer = "dive", self.DIVE_TIME
        elif self.state in ("dive", "stunned"):
            self.x += self.vx * dt
            self.y += self.vy * dt
            hit_rock = ctx.grid.get(int(self.x // TILE), int(self.y // TILE)) == SOLID
            if hit_rock:
                self.x, self.y = self.prev_x, self.prev_y
            if self.timer <= 0 or hit_rock:
                self.state = "return"
        elif self.state == "return":
            dx, dy = hx - self.x, hy - self.y
            d = hypot(dx, dy)
            step = self.RETURN_SPEED * dt
            if d <= step:
                self.x, self.y = hx, hy
                self.state, self.timer, self.time = "hover", self.REST, 0.0
            else:
                self.x += dx / d * step
                self.y += dy / d * step
                self.facing = 1 if dx > 0 else -1

    def animation(self):
        """Wing flap; the "dive" animation while diving."""
        return ("dive" if self.state == "dive" else "fly"), self.time


class Toad(Enemy):
    """Lagoon Toad: sits still and lobs spit at Tunjo."""

    max_hp = 3
    gold = 5
    sprite_key = "lagoon_toad"
    W, H = 32, 24
    RANGE_X, RANGE_Y = 300.0, 170.0     # inside the 640x360 view: never spits from off screen
    SPIT_PERIOD = 2.5
    TELEGRAPH = 0.4

    def __init__(self, key, x, y):
        """Sit on the floor at (x, y)."""
        super().__init__(key, x, y)
        self.body = Body(x - self.W / 2, y - self.H, self.W, self.H)
        self.timer = self.SPIT_PERIOD
        self.time = 0.0

    def rect(self):
        """Hitbox."""
        b = self.body
        return b.x, b.y, b.width, b.height

    def render_rect(self, alpha):
        """Interpolated rect (it only moves when falling)."""
        b = self.body
        return (b.prev_x + (b.x - b.prev_x) * alpha, b.prev_y + (b.y - b.prev_y) * alpha,
                b.width, b.height)

    def update(self, dt, ctx):
        """Face Tunjo; count down, puff up, spit."""
        self.tick_flash(dt)
        self.time += dt
        body = self.body
        body.vx = 0.0
        body.vy = min(body.vy + GRAVITY * dt, 900)
        body.move(ctx.grid, dt)
        px, py = ctx.player.body.center
        cx, cy = body.center
        self.facing = 1 if px > cx else -1
        in_range = abs(px - cx) < self.RANGE_X and abs(py - cy) < self.RANGE_Y
        self.timer -= dt if in_range else 0.0
        if self.timer <= 0:
            self.spit(ctx, cx + self.facing * 12, body.y + 6, px, py)
            self.timer = self.SPIT_PERIOD

    def spit(self, ctx, x, y, tx, ty):
        """Solve the parabola that lands on (tx, ty) after T seconds."""
        dx, dy = tx - x, ty - y
        flight = min(1.4, max(0.7, abs(dx) / 260))
        vx = dx / flight
        vy = (dy - 0.5 * SPIT_GRAVITY * flight * flight) / flight
        ctx.projectiles.spawn("spit", x, y, vx, vy)
        ctx.cues.append("spit")

    def animation(self):
        """Puffed up just before spitting (the telegraph), else sitting."""
        if self.timer < self.TELEGRAPH:
            return "puff", self.TELEGRAPH - self.timer
        return "sit", self.time


ENEMY_KINDS = {"crawler": Crawler, "flyer": Flyer, "toad": Toad}
