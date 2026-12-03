"""
Tunjo, the player character: movement physics and state machine.

Movement model (all values in pixels and seconds):

- Running: velocity *approaches* the target speed with a constant
  acceleration, instead of jumping to it:
      vx <- vx + clamp(target - vx, -a*dt, +a*dt)
  Ground acceleration is high (snappy starts and stops); air acceleration
  is lower, so a jump's arc can still be steered without feeling floaty.

- Jump: we choose the jump HEIGHT h and derive the launch speed from
  energy conservation:  v0 = sqrt(2 * g * h).
  Designers think in tiles ("4 tiles high"), not in px/s.

- Variable jump height: releasing Jump while still rising multiplies vy by
  JUMP_CUT once, so a tap gives a short hop and a hold a full jump.

- Gravity shaping: falling uses g * FALL_MULT (a faster, weightier fall),
  and near the apex, while Jump is held, g * APEX_MULT (a short hang time
  that makes landings easier to aim).

- Coyote time: the jump still works for COYOTE seconds after walking off a
  ledge. Jump buffer: a press up to BUFFER seconds before landing fires on
  landing. Both forgive human timing.

- Double jump: one extra air jump, only when the Condor Feather ability is
  unlocked. It recharges on landing.

- Rising wind (src/world/updraft.py): while Tunjo is inside an updraft,
  `wind` = (rise, drift), set by the play scene before each step. Holding
  Jump, vy approaches -rise with WIND_ACCEL (he rides the wind up);
  otherwise gravity works as usual up to `drift`, and a faster fall is
  braked toward it with the same acceleration (a slow, steerable glide):
      vy <- vy + clamp(target - vy, -WIND_ACCEL dt, +WIND_ACCEL dt)
  Inside the wind this replaces gravity instead of adding to it.

- Arrival drift: rising into a room through an open hole in its floor, the
  play scene gives Tunjo a sideways speed and sets `drift_timer`; while it
  runs and no direction is held, the air decel is skipped, so he carries
  onto a ledge instead of falling straight back down the hole.

Combat and health (Phase 3):

- Attack starts a Slash (combat.py): sideways, up (Up held) or down (Down
  held in the air). Attack presses are buffered for ATTACK_BUFFER seconds,
  so a press just before the cooldown ends still swings.
- Pogo: a down-slash that hits something bounces Tunjo up with
  v = sqrt(2 g h_pogo) and gives back the double jump.
- Hurt: lose a mask, get knocked away from the source (vx, vy impulse),
  lose control for HURT_LOCK s, and stay invulnerable for INVULN s
  (Tunjo blinks).
- Heal: hold Heal on the ground for HEAL_TIME s: one gourd becomes 2 masks.
  Moving is not possible while channeling; taking damage cancels it and
  keeps the gourd. Heal must be released before the next one starts.

States: idle, run, jump (rising), fall, heal, hurt, dead. `events`
reports one-shot moments ("jump", "double_jump", "land", "attack", "pogo",
"hurt", "heal"): the play scene turns them into sounds, dust, shake and
hit-stop (src/world/feedback.py).

Drawing (Phase 5): an AnimationSet (src/core/animation.py), from the packed
sheet or the code-drawn placeholder (tunjo_art.py). animation() picks the
name: "attack_<direction>" while a slash is visible, else the state, with
the time spent in it. Two touches of game feel:
- Squash and stretch: a jump stretches Tunjo (taller, thinner) and a
  landing squashes him in proportion to the landing speed. `squash` then
  decays back to 0 exponentially: squash <- squash * e^(-k dt).
- Hit flash: a white silhouette for FLASH_TIME s when hurt, before the
  invulnerability blink.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from dataclasses import dataclass, replace
from math import exp, sqrt

from src.core.animation import SQUASH_LEVELS
from src.core.config import TILE, WORLD_SCALE
from src.entities.combat import Slash
from src.physics.body import Body

ATTACK_BUFFER = 0.10     # s an early Attack press is remembered
POGO_HEIGHT = 3.2 * TILE
INVULN = 1.0             # s of invulnerability after a hit (GDD 4.2)
HURT_LOCK = 0.2          # s without control after a hit
KNOCK_VX, KNOCK_VY = 260.0, -360.0
HEAL_TIME = 0.8          # s holding Heal to use a gourd (GDD 4.2)
HEAL_AMOUNT = 2
FLASH_TIME = 0.08        # s of white hit flash
SQUASH_DECAY = 13.0      # 1/s: how fast squash and stretch settle
LAND_SQUASH_SPEED = 800  # px/s of landing speed that gives the full squash
WIND_ACCEL = 2600.0      # px/s^2: how fast an updraft brings vy to its target


@dataclass(frozen=True)
class MoveTuning:
    """Movement constants. All are initial values, to be tuned by playtest."""

    run_speed: float = 230.0
    ground_accel: float = 2600.0
    ground_decel: float = 3400.0
    air_accel: float = 1700.0
    air_decel: float = 1100.0
    gravity: float = 2000.0
    fall_mult: float = 1.35
    apex_mult: float = 0.6
    apex_threshold: float = 70.0     # |vy| below this counts as "at the apex"
    max_fall: float = 900.0
    jump_height: float = 4.2 * TILE  # ~100 px: clears a 4-tile ledge
    double_jump_height: float = 3.0 * TILE
    jump_cut: float = 0.45
    coyote: float = 0.10
    buffer: float = 0.12
    drop_through_time: float = 0.25

    @property
    def jump_speed(self):
        """Launch speed for jump_height: v0 = sqrt(2 g h)."""
        return sqrt(2 * self.gravity * self.jump_height)

    @property
    def double_jump_speed(self):
        """Launch speed for double_jump_height."""
        return sqrt(2 * self.gravity * self.double_jump_height)


def approach(value, target, max_delta):
    """Move value toward target by at most max_delta."""
    if value < target:
        return min(value + max_delta, target)
    return max(value - max_delta, target)


class Player:
    """The player: a Body, input-driven movement and a small state machine."""

    WIDTH, HEIGHT = 18, 40       # collision box in pixels (~0.75 x 1.7 tiles)

    def __init__(self, spawn, tuning=None):
        """Create Tunjo with its feet at spawn = (x, y) in room pixels."""
        self.tuning = tuning or MoveTuning()
        self.spawn = spawn
        self.body = Body(0, 0, self.WIDTH, self.HEIGHT)
        self.abilities = set()       # "double_jump" is added by the Condor Feather
        self.facing = 1
        self.state = "idle"
        self.events = []
        self.coyote_timer = 0.0
        self.buffer_timer = 0.0
        self.drop_timer = 0.0
        self.drift_timer = 0.0       # s left of the arrival drift (see the docstring)
        self.wind = None             # (rise, drift) inside an updraft, set by the scene
        self.air_jumps = 0
        self.can_cut = False
        self.max_hp = self.hp = 5
        self.max_gourds = self.gourds = 2
        self.invuln = 0.0
        self.hurt_timer = 0.0
        self.heal_timer = 0.0
        self.heal_released = True
        self.attack_buffer = 0.0
        self.dead = False
        self.safe_spot = None        # last safe ground (x, y): spikes send Tunjo here
        self.slash = Slash()
        self.state_time = 0.0        # s in the current state (animation clock)
        self.squash = 0.0            # +1 stretched .. -1 squashed
        self.flash = 0.0
        self.land_speed = 0.0        # vy just before the last landing
        self.respawn()

    def respawn(self):
        """Put Tunjo back at the spawn point, standing still."""
        x, feet_y = self.spawn
        self.body.teleport(x - self.WIDTH / 2, feet_y - self.HEIGHT)
        self.state, self.state_time = "idle", 0.0
        self.squash = self.flash = 0.0
        self.slash.cancel()
        self.hurt_timer = self.heal_timer = 0.0
        self.drift_timer = 0.0
        self.wind = None

    def refill(self, max_hp, max_gourds):
        """Full health and gourds (altars, respawn, the Golden Heart)."""
        self.max_hp, self.max_gourds = max_hp, max_gourds
        self.hp, self.gourds = max_hp, max_gourds
        self.dead = False

    # -- combat ----------------------------------------------------------------

    def hurt(self, source_x, damage=1):
        """Take damage from something at source_x. False if invulnerable."""
        if self.invuln > 0 or self.dead:
            return False
        self.hp = max(0, self.hp - damage)
        self.invuln = INVULN
        self.flash = FLASH_TIME
        self.hurt_timer = HURT_LOCK
        self.heal_timer = 0.0                     # healing is cancelled, gourd kept
        self.slash.cancel()
        away = 1 if self.body.center[0] >= source_x else -1
        self.body.vx = away * KNOCK_VX
        self.body.vy = KNOCK_VY
        self.can_cut = False
        self.events.append("hurt")
        if self.hp == 0:
            self.dead = True
            self.state, self.state_time = "dead", 0.0
        return True

    def pogo(self):
        """Bounce off what the down-slash hit."""
        self.body.vy = -sqrt(2 * self.tuning.gravity * POGO_HEIGHT)
        self.air_jumps = 1 if "double_jump" in self.abilities else 0
        self.can_cut = False
        self.events.append("pogo")

    def recoil(self):
        """Small push back after a sideways hit, so Tunjo doesn't walk into it."""
        self.body.vx = -self.facing * 140

    @property
    def healing(self):
        """True while channeling a heal."""
        return self.heal_timer > 0

    # -- simulation ----------------------------------------------------------

    def step(self, dt, inp, grid):
        """Advance one fixed physics step with the given StepInput."""
        t = self.tuning
        body = self.body
        self.events = []
        self.invuln = max(0.0, self.invuln - dt)
        self.hurt_timer = max(0.0, self.hurt_timer - dt)
        self.flash = max(0.0, self.flash - dt)
        self.squash *= exp(-SQUASH_DECAY * dt)
        self.state_time += dt
        self.slash.update(dt)
        if self.dead:                     # no control: just fall and settle
            body.vx = approach(body.vx, 0.0, t.ground_decel * dt)
            body.vy = min(body.vy + t.gravity * dt, t.max_fall)
            body.move(grid, dt)
            return
        inp = self._heal(dt, inp)
        self._attack(dt, inp)

        # Timers. The buffer remembers a press; coyote remembers the ground.
        self.buffer_timer = t.buffer if inp.jump_pressed else self.buffer_timer - dt
        if body.on_ground:
            self.coyote_timer = t.coyote
            self.air_jumps = 1 if "double_jump" in self.abilities else 0
        else:
            self.coyote_timer -= dt
        self.drop_timer = max(0.0, self.drop_timer - dt)
        self.drift_timer = max(0.0, self.drift_timer - dt)

        # Horizontal: approach the target speed (no control while hurt).
        if self.hurt_timer <= 0:
            target = inp.move_x * t.run_speed
            if body.on_ground:
                rate = t.ground_accel if inp.move_x else t.ground_decel
            else:
                rate = t.air_accel if inp.move_x else t.air_decel
            if not (self.drift_timer > 0 and not inp.move_x):   # drifting: keep vx
                body.vx = approach(body.vx, target, rate * dt)
            if inp.move_x > 0 and not self.slash.visible:
                self.facing = 1
            elif inp.move_x < 0 and not self.slash.visible:
                self.facing = -1

        # Jumping (buffered), dropping through one-way platforms, double jump.
        if self.buffer_timer > 0:
            if inp.down and body.on_ground and body.standing_on_oneway_only(grid):
                self.drop_timer = t.drop_through_time
                self.buffer_timer = 0.0
            elif self.coyote_timer > 0:
                self._launch(t.jump_speed, "jump")
                self.coyote_timer = 0.0
            elif self.air_jumps > 0:
                self._launch(t.double_jump_speed, "double_jump")
                self.air_jumps -= 1

        # Variable jump height: cut the rise once when Jump is released.
        if self.can_cut and body.vy < 0 and not inp.jump_held:
            body.vy *= t.jump_cut
            self.can_cut = False

        # Gravity, shaped for a weighty fall and a short hang at the apex.
        g = t.gravity
        if body.vy > 0:
            g *= t.fall_mult
        elif abs(body.vy) < t.apex_threshold and inp.jump_held:
            g *= t.apex_mult
        if self.wind is None:
            body.vy = min(body.vy + g * dt, t.max_fall)
        else:                                     # rising wind: it replaces gravity
            rise, drift = self.wind
            if inp.jump_held:                     # ride it up
                body.vy = approach(body.vy, -rise, WIND_ACCEL * dt)
            elif body.vy > drift:                 # came in fast: brake to the glide
                body.vy = approach(body.vy, drift, WIND_ACCEL * dt)
            else:                                 # gravity, up to the glide speed
                body.vy = min(body.vy + g * dt, drift)

        was_on_ground, falling_speed = body.on_ground, body.vy
        body.move(grid, dt, drop_through=self.drop_timer > 0)
        if body.on_ground and not was_on_ground:
            self.events.append("land")
            self.can_cut = False
            self.land_speed = falling_speed
            self.squash = -min(1.0, falling_speed / LAND_SQUASH_SPEED)

        self._update_state()

    def _heal(self, dt, inp):
        """Channel a heal; returns the input with movement and jump removed
        while channeling."""
        if not inp.heal_held:
            self.heal_released = True
            self.heal_timer = 0.0
            return inp
        can_heal = (self.body.on_ground and self.gourds > 0 and self.hp < self.max_hp
                    and self.heal_released and self.hurt_timer <= 0)
        if not can_heal:
            self.heal_timer = 0.0
            return inp
        self.heal_timer += dt
        if self.heal_timer >= HEAL_TIME:
            self.hp = min(self.max_hp, self.hp + HEAL_AMOUNT)
            self.gourds -= 1
            self.heal_timer = 0.0
            self.heal_released = False
            self.events.append("heal")
        return replace(inp, move_x=0.0, jump_pressed=False, attack_pressed=False)

    def _attack(self, dt, inp):
        """Start a slash if Attack was pressed (buffered) and it's ready."""
        self.attack_buffer = ATTACK_BUFFER if inp.attack_pressed else self.attack_buffer - dt
        if self.attack_buffer <= 0 or not self.slash.ready or self.hurt_timer > 0:
            return
        if inp.up:
            direction = "up"
        elif inp.down and not self.body.on_ground:
            direction = "down"
        else:
            direction = "side"
        self.slash.start(direction, self.facing)
        self.attack_buffer = 0.0
        self.events.append("attack")

    def _launch(self, speed, event):
        """Start a jump with the given upward speed."""
        self.body.vy = -speed
        self.buffer_timer = 0.0
        self.can_cut = True
        self.squash = 1.0 if event == "jump" else 0.7
        self.events.append(event)

    def _update_state(self):
        """Pick the state from contact and velocity."""
        body = self.body
        if self.hurt_timer > 0:
            state = "hurt"
        elif self.healing:
            state = "heal"
        elif body.on_ground:
            state = "run" if abs(body.vx) > 5 else "idle"
        else:
            state = "jump" if body.vy < 0 else "fall"
        if state != self.state:
            self.state, self.state_time = state, 0.0

    # -- drawing -------------------------------------------------------------

    def animation(self):
        """(animation name, seconds since it started) to draw now."""
        if self.slash.visible:
            return f"attack_{self.slash.direction}", self.slash.timer
        return self.state, self.state_time

    def render_position(self, alpha):
        """Top-left of the collision box, interpolated between the last two
        steps."""
        body = self.body
        return (body.prev_x + (body.x - body.prev_x) * alpha,
                body.prev_y + (body.y - body.prev_y) * alpha)

    def draw(self, surface, camera_offset, alpha, anims, slash_sprites):
        """The animation frame at the feet (white while flashing, blinking
        while invulnerable, squashed or stretched), then the slash arc."""
        x, y = self.render_position(alpha)
        ox, oy = camera_offset
        # Blink while invulnerable, but not once dead: the death animation shows whole.
        blink = (not self.dead and self.flash <= 0 and self.invuln > 0
                 and int(self.invuln * 16) % 2 == 0)
        if not blink:
            name, t = self.animation()
            anims.draw(surface, name, t, self.facing, (x + self.WIDTH / 2, y + self.HEIGHT),
                       camera_offset, flash=self.flash > 0,
                       squash=round(self.squash * SQUASH_LEVELS))
        if self.slash.visible:
            frames = slash_sprites[(self.slash.direction, self.slash.facing)]
            arc = frames[self.slash.frame()]
            cx = x + self.WIDTH / 2
            cy = y + self.HEIGHT / 2
            surface.blit(arc, (round((cx - ox) * WORLD_SCALE - arc.get_width() / 2),
                               round((cy - oy) * WORLD_SCALE - arc.get_height() / 2)))
