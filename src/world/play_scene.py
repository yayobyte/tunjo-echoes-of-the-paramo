"""
Play scene: Tunjo exploring, fighting and progressing through the rooms.

Room transitions:
- A door is a rectangle on a room edge (Tiled object type "door"). When
  Tunjo overlaps it while moving toward that edge, the screen fades to
  black, the target room loads (the previous room's art is unloaded), and
  Tunjo appears at the target door. Then the screen fades back in. The
  world is frozen during the fade, which also hides the load time.
- Where Tunjo appears depends on the side of the target door:
    left/right: standing just inside it, facing into the room, keeping
                the horizontal speed;
    down:       came up from below: launched upward from the bottom edge
                with v = sqrt(2 g h), enough to rise above the floor; a
                one-way plank over the hole catches him, and an open hole
                (no plank) drifts him sideways onto a ledge
                (drift_to_ledge);
    up:         came down from above: falling in just under the opening.
- Doors are locked while a boss fight is on.

Health, death and progress (Phase 3):
- RoomEntities runs the room's enemies, items and props, and reports
  events (rest, spikes, boss defeated, messages, finished).
- Spikes and falling out of the room cost a mask and put Tunjo back on the
  last safe ground.
- At 0 masks Tunjo falls; after DEATH_TIME the screen fades and Tunjo
  wakes at the last altar rested at (or the start of the world) with full
  health and gourds. Deaths are counted for the score; enemies return.
- Resting at an altar refills health and gourds, sets the respawn point
  and writes the save slot.

Screens (Phase 4): Pause opens the pause menu and Map the map screen; both
freeze this scene (it gets no fixed_update while they are shown, so the run
timer stops). Touching the temple gate shows a banner, then fades into the
results screen; the save slot is deleted because the run is over.

Guidance: each room's Tiled "hint" areas (src/world/hints.py) show a faint
glyph and a line when Tunjo is inside them; `learned` records the actions
used this session, so the control hints vanish once used. Messages are
cards, toasts or rewards (src/ui/cards.py), shown through the HUD.

Rising wind: each room's Tiled "updraft" areas (src/world/updraft.py). Before
every physics step Tunjo gets the wind of the updraft he's in (Player.wind);
entering one reports a "gust" cue. The streaks are drawn behind the
characters, the gust particles come from the shared pool.

Camera: the world view is 640x360 (src/core/config.py). During a boss
fight the camera aims between Tunjo and the boss (boss_framing) with no
look-ahead, so the arena's attacks stay on screen.

Feel and sound (Phase 5): after each physics step, the cues reported by
Tunjo, the room and this scene are looked up in src/world/feedback.py and
turned into a sound, screen shake and hit-stop. Hit-stop freezes the whole
world (Tunjo, enemies, particles) for its duration. Dust puffs come from
Tunjo's feet on jumps, landings and while running. The room's Tiled
`music` property picks the music track (src/audio/mixer.py crossfades).

Dev keys, active while the F3 overlay is visible:
    F4 toggle double jump     F5 respawn     F6 reload the room (after
    editing it in Tiled)      PageUp/PageDown cycle rooms

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import random
import time as clock
from math import floor, sqrt

import pygame

from src.core.animation import flush_hires, load_animations
from src.core.camera import Camera
from src.core.config import TILE, VIEW_H, VIEW_W, WORLD_TO_UI
from src.core.progress import Progress
from src.core.scene import Scene
from src.entities.player import Player
from src.entities.projectiles import ProjectilePool
from src.physics.tiles import EMPTY
from src.entities.tunjo_art import make_tunjo
from src.fx.glow import draw_glow, make_glow
from src.fx.particles import ParticlePool
from src.fx.shake import ScreenShake
from src.ui.hud import Hud
from src.world.biomes import get_biome
from src.world.feedback import CUES
from src.world.hints import HintLayer
from src.world.updraft import UpdraftLayer
from src.world.room_entities import RoomEntities, carve_walls
from src.world.room_view import RoomView
from src.world.world import door_side

FADE_TIME = 0.18                    # seconds to fade out (and again to fade in)
ARRIVAL_INSET = 1.2 * TILE          # how far inside a side door Tunjo appears
RISE_MARGIN = 2.5 * TILE            # extra height when arriving from below
LEDGE_MARGIN = 6                    # px past a hole's edge when drifting onto a ledge
DEATH_TIME = 1.2                    # seconds between falling and the fade
FINISH_TIME = 3.0                   # seconds of the gate banner before the results
ALTAR_OFFSET = 40                   # px beside the altar where Tunjo wakes
RUN_DUST_EVERY = 0.16               # s between dust puffs while running fast
RUN_DUST_SPEED = 150                # px/s: slower than this raises no dust
STEP_SPEED = 60                     # px/s: slower than this makes no footsteps
# Tunjo's run sheet (16 frames) holds two strides: its feet are widest apart
# (a contact) at frames 2.5, 6, 10 and 14, measured from the sprite.
STEPS_PER_RUN_CYCLE = 4
STEP_PHASE = 2.5 / 16               # where the first contact falls in the cycle
BOSS_PULL = 0.5                     # boss camera: how far it leans from Tunjo toward the boss
BOSS_MARGIN = (110, 70)             # boss camera: Tunjo stays this far inside the view (x, y)


def boss_framing(player, boss):
    """Where the camera aims during a boss fight, per axis: part of the way
    from Tunjo toward the boss, so both are usually on screen, but never so
    far that Tunjo comes within BOSS_MARGIN of the view's edge."""
    aim = []
    for p, b, view, margin in zip(player, boss, (VIEW_W, VIEW_H), BOSS_MARGIN):
        reach = view / 2 - margin
        aim.append(min(max(p + (b - p) * BOSS_PULL, p - reach), p + reach))
    return aim


class PlayScene(Scene):
    """Gameplay: the current room, Tunjo, entities, camera, HUD, transitions."""

    def __init__(self, app, start_room=None, start_door=None, progress=None):
        """Start a new run (optionally in a dev room) or continue a saved one.

        progress: a loaded save; the run then starts at its last altar.
        """
        self.app = app
        self.debug = app.debug
        self.assets = assets = app.assets
        self.world = app.world
        self.progress = progress or Progress()
        self.player = Player((0, 0))
        self.player.abilities = self.progress.abilities      # one shared set
        self.player.refill(self.progress.max_hp, self.progress.max_gourds)
        self.camera = Camera(VIEW_W, VIEW_H)
        self.particles = ParticlePool()
        self.projectiles = ProjectilePool()
        self.hud = Hud()
        self.shake = ScreenShake()
        self.hitstop = 0.0
        self.run_dust = 0.0
        self.step_beat = -1             # last footstep beat of the run animation
        self.cues = []
        self.player_anims = assets.get(("anim", "tunjo"),
                                       lambda: load_animations("tunjo", make_tunjo), "global")
        self.player_glow = assets.get("player_glow",
                                      lambda: make_glow(46, (232, 186, 74), 0.35), "global")
        self.time = 0.0
        self.fade = 1.0                 # 0 = clear, 1 = black: the run fades in
        self.transition = None          # what to load once the fade-out ends
        self.death_timer = 0.0
        self.finish_timer = None
        self.load_ms = 0.0
        self.learned = set()            # actions used this session (hints "used:<action>")
        self.hints = None
        self.updrafts = None
        self.room = self.view = self.entities = None
        if progress and progress.last_altar:
            self.enter_room(progress.last_altar[0], altar_name=progress.last_altar[1])
        else:
            self.enter_room(start_room or self.world.start_room, start_door)

    # -- rooms ---------------------------------------------------------------

    def enter_room(self, room_id, door_name=None, carried_vx=0.0, altar_name=None):
        """Load a room and place Tunjo at a door, an altar or the room's spawn."""
        started = clock.perf_counter()
        self.assets.unload("room")                # free the previous room's art
        self.room = self.world.load(room_id)
        self.progress.visited.add(room_id)
        carve_walls(self.room)                    # terrain is drawn without them
        self.view = RoomView(self.room, self.assets)
        self.entities = RoomEntities(self.room, self.progress, self.assets, self.particles,
                                     self.projectiles)
        biome = get_biome(self.room.props.get("biome"))
        self.particles.configure(biome.particles, biome.particle_count)
        altar = self.entities.altar(altar_name) if altar_name else None
        if altar:
            self.player.spawn = (altar.x + ALTAR_OFFSET, altar.y)
            self.player.respawn()
        elif door_name:
            self.arrive(self.room.door(door_name), carried_vx)
        else:
            spawns = self.room.objects_of("player_spawn")
            if spawns:
                self.player.spawn = (spawns[0].x, spawns[0].y)
            else:
                self.arrive(self.room.objects_of("door")[0], 0.0)
            self.player.respawn()
        self.player.safe_spot = None
        self.camera.set_room(*self.room.grid.pixel_size)
        self.camera.snap_to(*self.player.body.center)
        self.hints = HintLayer(self.room, self.progress)
        self.updrafts = UpdraftLayer(self.room, self.particles)
        self.load_ms = (clock.perf_counter() - started) * 1000

    def arrive(self, door, carried_vx):
        """Place Tunjo at a door of the newly loaded room."""
        player, body = self.player, self.player.body
        player.drop_timer = 0.0      # a drop-through must not carry into the new room
        player.can_cut = False       # nor a jump's cut: releasing Jump after a door
                                     # would cut the launch up out of a floor hole
        side = door_side(door, self.room.grid)
        feet_y = door.y + door.height
        if side in ("left", "right"):
            if side == "left":
                x, player.facing = door.x + door.width + ARRIVAL_INSET, 1
            else:
                x, player.facing = door.x - ARRIVAL_INSET - body.width, -1
            body.teleport(x, feet_y - body.height)
            body.vx = carried_vx
            player.spawn = (x + body.width / 2, feet_y)
        elif side == "down":
            room_h = self.room.grid.pixel_size[1]
            x = door.x + door.width / 2 - body.width / 2
            body.teleport(x, room_h - body.height - 1)
            rise = room_h - door.y + RISE_MARGIN
            body.vy = -sqrt(2 * player.tuning.gravity * rise)
            player.spawn = (x + body.width / 2, door.y - TILE)
            if self.hole_is_open(door):
                self.drift_to_ledge(door, carried_vx, rise)
        else:  # "up": dropped in from above
            x = door.x + door.width / 2 - body.width / 2
            body.teleport(x, door.y + door.height + 2)
            body.vy = 60.0
            player.spawn = (x + body.width / 2, door.y + door.height + body.height + 4)

    def hole_is_open(self, door):
        """True if nothing covers a floor door: no plank or ground in the
        two tile rows above it (Tunjo would fall straight back down)."""
        return all(kind == EMPTY for _, _, kind in
                   self.room.grid.tiles_in_rect(door.x, door.y - 2 * TILE,
                                                door.width, 2 * TILE))

    def drift_to_ledge(self, door, carried_vx, rise):
        """Rising through an open hole: carry Tunjo sideways onto a ledge.

        The ledge is on the side he was moving toward (else facing), or the
        other side if that one has no ground. The speed covers half the hole
        plus his width (and a margin) in the time of the rise and the fall
        back to the floor: t = sqrt(2 rise / g) + sqrt(2 drop / (g fall_mult)).
        """
        player, body, grid = self.player, self.player.body, self.room.grid
        t = player.tuning
        floor_y = door.y - TILE                       # feet on the ground beside the hole
        reach = door.width / 2 + body.width / 2 + LEDGE_MARGIN
        side = (1 if carried_vx > 0 else -1) if carried_vx else player.facing
        cx = door.x + door.width / 2
        if grid.get(int((cx + side * reach) // TILE), int(floor_y // TILE)) == EMPTY:
            side = -side                              # no ground there: the other side
        drop = max(1.0, floor_y - (grid.pixel_size[1] - 1 - rise))
        time = sqrt(2 * rise / t.gravity) + sqrt(2 * drop / (t.gravity * t.fall_mult))
        body.vx = side * min(t.run_speed, reach / time)
        player.facing = side
        player.drift_timer = time + 0.1
        player.spawn = (cx + side * reach, floor_y)

    def door_touched(self):
        """The door Tunjo is entering this step, or None."""
        body = self.player.body
        for door in self.room.objects_of("door"):
            if not (body.x < door.x + door.width and body.x + body.width > door.x
                    and body.y < door.y + door.height and body.y + body.height > door.y):
                continue
            side = door_side(door, self.room.grid)
            moving_toward = {"left": body.vx <= 0, "right": body.vx >= 0,
                             "up": body.vy < 0, "down": body.vy > 0}[side]
            if moving_toward:
                return door
        return None

    # -- life and death --------------------------------------------------------

    @property
    def music(self):
        """The current room's track (its Tiled `music` property)."""
        return self.room.props.get("music") if self.room else None

    def rest(self, altar):
        """Rest at an altar: heal, refill gourds, set the respawn point."""
        self.cues.append("rest")
        self.progress.rest(self.room.room_id, altar.name)
        self.player.refill(self.progress.max_hp, self.progress.max_gourds)
        self.player.spawn = (altar.x + ALTAR_OFFSET, altar.y)
        for _ in range(12):
            self.particles.spawn("glint", altar.x, altar.y - 30)
        error = self.app.saves.save(self.progress)
        if error:
            self.hud.show("Not saved", str(error), "altar")
        else:
            self.hud.show("Game saved", icon="altar", kind="toast")

    def back_to_safe_ground(self):
        """After spikes or a fall: back to the last safe spot (or the spawn)."""
        if self.player.dead:
            return
        if self.player.safe_spot:
            self.player.body.teleport(*self.player.safe_spot)
        else:
            self.player.respawn()
        self.camera.snap_to(*self.player.body.center)

    def wake_at_altar(self):
        """After death: count it, refill, and load the last altar's room."""
        progress = self.progress
        progress.deaths += 1
        progress.killed.clear()                 # enemies return, as after a rest
        self.player.refill(progress.max_hp, progress.max_gourds)
        self.player.invuln = 0.0
        if progress.last_altar:
            room_id, altar_name = progress.last_altar
            self.enter_room(room_id, altar_name=altar_name)
        else:
            self.enter_room(self.world.start_room)
        self.death_timer = 0.0

    def handle_events(self, events):
        """React to what happened in the room this step."""
        for name, data in events:
            if name == "message":
                title, line, icon, *kind = data
                self.hud.show(title, line, icon, *(kind or ["card"]), inp=self.app.input)
            elif name == "ability":                # the Condor Feather: learn the move
                from src.ui.ability_screen import AbilityScene
                self.next_scene = AbilityScene(self.app, self)
            elif name == "rest":
                self.rest(data)
            elif name == "spikes":
                self.back_to_safe_ground()
            elif name == "boss_defeated":
                self.progress.bosses.add(data)
                self.hud.show("The Stone Condor is free",
                              "Far away, the Fog Seal in the Frailejón Slopes breaks",
                              "feather", "reward")
            elif name == "finished":
                self.hud.show("The Sunken Temple Gate", "The journey continues…", None, "reward")
                self.finish_timer = FINISH_TIME
                self.cues.append("finish")

    # -- feel and sound --------------------------------------------------------

    def react(self):
        """Apply this step's cues: sound, shake trauma, hit-stop."""
        audio = self.app.audio
        for name in self.cues:
            cue = CUES.get(name)
            if cue is None:
                continue
            if cue.sound and audio:
                audio.play(cue.sound)
            self.shake.add(cue.shake)
            self.hitstop = max(self.hitstop, cue.hitstop)
        self.cues.clear()

    def kick_dust(self, dt):
        """Dust from Tunjo's feet: jumps, landings (more when harder), runs."""
        player, body = self.player, self.player.body
        feet = (body.center[0], body.bottom - 2)
        for event in player.events:
            if event == "jump":
                count = 4
            elif event == "land":
                count = 2 + int(min(6, player.land_speed / 140))
            elif event == "double_jump":
                for _ in range(6):
                    self.particles.spawn("glint", feet[0], feet[1] - 6)
                continue
            else:
                continue
            for _ in range(count):
                self.particles.spawn("dust", *feet)
        self.run_dust -= dt
        if body.on_ground and abs(body.vx) > RUN_DUST_SPEED and self.run_dust <= 0:
            self.run_dust = RUN_DUST_EVERY
            self.particles.spawn("dust", feet[0] - player.facing * 6, feet[1])
        # Footsteps on the run animation's foot contacts, so the sound follows
        # the legs; left and right variants alternate.
        name, t = player.animation()
        if name == "run" and body.on_ground and abs(body.vx) > STEP_SPEED:
            cycle = self.player_anims.duration("run")
            beat = floor((t / cycle - STEP_PHASE) * STEPS_PER_RUN_CYCLE)
            if beat != self.step_beat:
                self.step_beat = beat
                self.cues.append("step" if beat % 2 == 0 else "step_alt")
        else:
            self.step_beat = -1

    # -- scene interface -----------------------------------------------------

    def frame_update(self, inp, frame_dt):
        """Pause and Map open their screens (not during fades or death)."""
        if self.transition or self.fade > 0 or self.player.dead or self.finish_timer:
            return
        if "pause" in inp.frame_pressed:
            from src.ui.menus import PauseScene
            self.next_scene = PauseScene(self.app, self)
        elif "map" in inp.frame_pressed:
            from src.ui.map_screen import MapScene
            self.next_scene = MapScene(self.app, self)

    def handle_event(self, event, inp):
        """Dev keys (only with the overlay open)."""
        if event.type != pygame.KEYDOWN or not self.debug.visible:
            return
        if event.key == pygame.K_F4:
            self.player.abilities ^= {"double_jump"}     # in place: shared with progress
            on = "double_jump" in self.player.abilities
            self.hud.show(f"Dev: double jump {'ON' if on else 'OFF'}", kind="toast")
        elif event.key == pygame.K_F5:
            self.player.respawn()
            self.camera.snap_to(*self.player.body.center)
        elif event.key == pygame.K_F6:
            self.enter_room(self.room.room_id)
        elif event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            ids = list(self.world.rooms)
            step = 1 if event.key == pygame.K_PAGEDOWN else -1
            self.enter_room(ids[(ids.index(self.room.room_id) + step) % len(ids)])

    def fixed_update(self, step_input, dt):
        """One physics step: fades, Tunjo, the room, doors, camera, particles."""
        self.time += dt
        self.hud.update(dt)
        if self.transition:                       # fading out: world frozen
            self.fade = min(1.0, self.fade + dt / FADE_TIME)
            if self.fade >= 1.0:
                kind, *args = self.transition
                self.transition = None
                if kind == "door":
                    self.enter_room(*args)
                elif kind == "results":
                    self.show_results()
                else:
                    self.wake_at_altar()
            return
        if self.fade > 0:                         # fading in: world frozen too
            self.fade = max(0.0, self.fade - dt / FADE_TIME)
            return
        self.shake.update(dt)
        if self.hitstop > 0:                      # a hit landed: the world holds still
            self.hitstop -= dt
            return

        player = self.player
        if not self.progress.finished:
            self.progress.time += dt
        was_dead = player.dead
        player.wind = self.updrafts.wind_at(player.body)
        if self.updrafts.entered(player.wind) and not player.dead:
            self.cues.append("gust")
        player.step(dt, step_input, self.room.grid)
        self.kick_dust(dt)
        self.handle_events(self.entities.update(dt, player, step_input))
        for action, used in (("jump", step_input.jump_pressed),
                             ("attack", step_input.attack_pressed),
                             ("heal", step_input.heal_held)):
            if used:
                self.learned.add(action)
        self.hints.update(dt, player, self.learned)

        if player.body.y > self.room.grid.pixel_size[1] + 2 * TILE:   # fell out
            player.hurt(player.body.center[0])
            self.back_to_safe_ground()
        # Tunjo's events last: the room may have hurt him or made him pogo.
        self.cues.extend(self.entities.cues)
        self.cues.extend(player.events)
        if player.dead and not was_dead:
            self.cues.append("death")

        if self.finish_timer is not None:
            self.finish_timer -= dt
            if self.finish_timer <= 0:
                self.transition = ("results",)
        if player.dead:
            self.death_timer += dt
            if self.death_timer >= DEATH_TIME:
                self.transition = ("respawn",)
        elif not self.entities.doors_locked:
            door = self.door_touched()
            if door:
                self.transition = ("door", door.props["target_room"],
                                   door.props["target_door"], player.body.vx)
                self.cues.append("door")
        cx, cy = player.body.center
        facing = player.facing
        boss = self.entities.boss
        if boss is not None and boss.engaged:        # frame the fight, no look-ahead
            (cx, cy), facing = boss_framing((cx, cy), (boss.x, boss.y)), 0
        self.camera.update(dt, cx, cy, facing)
        view = (self.camera.cx - VIEW_W / 2, self.camera.cy - VIEW_H / 2, VIEW_W, VIEW_H)
        for fx, fy in self.view.water.mist_sources:      # mist rising at waterfall feet
            if abs(fx - self.camera.cx) < VIEW_W and random.random() < dt * 5:
                self.particles.spawn("mist", fx + random.uniform(-14, 14), fy)
        self.updrafts.update(dt, view)
        self.particles.update(dt, view)
        self.react()

    def show_results(self):
        """The run is over: delete the save slot and show the results."""
        from src.ui.results import ResultsScene
        error = self.app.saves.delete()
        if error:
            self.app.notices.append(error)
        self.next_scene = ResultsScene(self.app, self.progress)

    def draw(self, surface, alpha):
        """World layer (640x360): room back layers, props, creatures, Tunjo,
        particles, front fog. Screen shake moves the whole world layer."""
        offset = self.shaken_offset(alpha)
        self.view.draw_back(surface, offset, self.time)
        self.updrafts.draw(surface, offset)
        if self.debug.visible:
            self.view.draw_markers(surface, offset)
        self.entities.draw_back(surface, offset)
        self.hints.draw_world(surface, offset)
        self.entities.draw_front(surface, offset, alpha)
        px, py = self.player.render_position(alpha)
        center = (px + self.player.WIDTH / 2, py + self.player.HEIGHT / 2)
        draw_glow(surface, self.player_glow, center, offset)
        if self.player.healing:                   # the gourd's light gathering
            draw_glow(surface, self.player_glow, center, offset)
        self.player.draw(surface, offset, alpha, self.player_anims,
                         self.entities.sprites["slash"])
        self.particles.draw(surface, offset)
        self.view.draw_front(surface, offset, self.time)
        flush_hires(surface)                      # sheet characters, then what passes in front
        self.view.draw_foreground(surface, offset)

    def shaken_offset(self, alpha):
        """The camera offset plus the shake (if enabled in Options), kept
        inside the room so the shake never shows past its edges."""
        ox, oy = self.camera.offset(alpha)
        dx, dy = self.shake.offset(self.app.settings.screen_shake)
        if not (dx or dy):
            return ox, oy
        room_w, room_h = self.room.grid.pixel_size
        if room_w > VIEW_W:
            dx = min(max(ox + dx, 0), room_w - VIEW_W) - ox
        if room_h > VIEW_H:
            dy = min(max(oy + dy, 0), room_h - VIEW_H) - oy
        return ox + dx, oy + dy

    def draw_ui(self, ui, alpha):
        """UI layer (full resolution): prompts, HUD, then the fade over all."""
        self.entities.draw_ui(ui, self.shaken_offset(alpha), WORLD_TO_UI, self.app.input)
        self.hints.draw_ui(ui, self.shaken_offset(alpha), WORLD_TO_UI, self.app.input,
                           quiet=self.hud.cards.reward_showing)
        self.hud.draw(ui, self.player, self.progress, self.entities.boss)
        if self.fade > 0:
            # Multiply the whole frame (both layers are already on the window)
            # by (1 - fade): 0 = untouched, 1 = black.
            shade = round(255 * (1 - self.fade))
            ui.fill((shade, shade, shade), special_flags=pygame.BLEND_RGB_MULT)

    def animation_sets(self):
        """Tunjo's and the creatures' AnimationSets (sheet or placeholder)."""
        sprites = self.entities.sprites
        return [self.player_anims] + [sprites[k] for k in
                                      ("moss_beetle", "fog_moth", "lagoon_toad", "stone_condor")]

    def sprites_line(self):
        """Which creatures use a packed sheet and which the placeholder."""
        sets = self.animation_sets()
        sheets = [a.describe() for a in sets if a.source == "sheet"]
        placeholders = [a.name for a in sets if a.source != "sheet"]
        return (f"sprites: sheets {', '.join(sheets) or '-'}  |  "
                f"placeholders {', '.join(placeholders) or '-'}")

    def debug_lines(self):
        """Room, player, combat, memory and pool state for the overlay."""
        p, b, prog = self.player, self.player.body, self.progress
        stats = self.assets.stats()
        active, capacity = self.particles.usage()
        shots, shot_cap = self.entities.projectiles.usage()
        enemies, items = self.entities.counts()
        boss = self.entities.boss
        boss_text = f" boss={boss.state} hp={boss.hp}" if boss else ""
        return [
            f"room={self.room.room_id} biome={self.view.biome.name} "
            f"fog={self.room.props.get('fog_level')} load={self.load_ms:.0f} ms",
            f"state={p.state} facing={p.facing:+d} ground={b.on_ground} "
            f"pos=({b.x:.0f},{b.y:.0f}) vel=({b.vx:+.0f},{b.vy:+.0f})",
            f"hp={p.hp}/{p.max_hp} gourds={p.gourds}/{p.max_gourds} invuln={p.invuln:.2f} "
            f"air_jumps={p.air_jumps} abilities={sorted(p.abilities) or '-'}",
            f"gold={prog.gold} deaths={prog.deaths} time={prog.time:.0f}s "
            f"score={prog.score()} altar={prog.last_altar}",
            f"entities: enemies {enemies} items {items}{boss_text}  "
            f"projectiles {shots}/{shot_cap}  particles {active}/{capacity}",
            f"cache: global {stats['global'][0]} ({stats['global'][1]:.1f} MB), "
            f"room {stats['room'][0]} ({stats['room'][1]:.1f} MB)  "
            f"plants {len(self.view.decor.plants)}",
            self.sprites_line(),
            f"feel: shake={self.shake.trauma:.2f} hitstop={max(0.0, self.hitstop) * 1000:.0f} ms "
            f"squash={p.squash:+.2f} anim={p.animation()[0]}",
            "F4 double jump  F5 respawn  F6 reload room  PgUp/PgDn rooms",
        ]
