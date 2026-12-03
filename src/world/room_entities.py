"""
RoomEntities: the creatures and objects of the current room, and the rules
of how they touch Tunjo.

Built from the Tiled "objects" layer when a room loads, filtered by the
run's Progress (taken gold, broken walls, beaten bosses and enemies killed
since the last rest stay gone).

Each physics step, after Tunjo has moved:
  1. enemies, projectiles, drops and walls update;
  2. the slash hits enemies, walls, projectiles and spikes. A down-slash
     that hits anything (spikes included) is a pogo: Tunjo bounces;
  3. Tunjo takes contact damage from enemies, projectiles and spikes.
     Spikes also send Tunjo back to the last safe ground;
  4. pickups, altars (Up) and the temple gate.
What the scene must react to comes back as (name, data) events:
"message", "rest", "spikes", "boss_defeated", "finished".

Breakable walls are carved out of the grid BEFORE the room's terrain is
rendered (carve_walls), so the terrain has a hole where each wall is. The
wall then draws itself, and its tiles are made solid again until it breaks.
Sealed walls (`sealed_wall`, with `opens_after` = a boss kind) are carved
the same way: until that boss is beaten they stand there and can't be
broken (a slash only shakes them and says so once); afterwards the room
loads without them, so the passage is open.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from src.core.animation import load_animations
from src.core.config import TILE, WORLD_SCALE
from src.entities.combat import body_rect, make_slash_sprites, overlaps, touches_spikes
from src.entities.condor import StoneCondor
from src.entities.enemies import ENEMY_KINDS, Context
from src.entities.items import (AbilityPickup, Altar, BreakableWall, GoldDrop, GoldPile,
                                TempleGate)
from src.entities.sprites import (make_altar, make_beetle, make_condor, make_gate, make_items,
                                  make_moth, make_projectiles, make_shadow,
                                  make_toad, make_wall)
from src.fx.glow import draw_glow, make_glow
from src.physics.tiles import SPIKE
from src.ui.glyphs import rich_text
from src.ui.widgets import blit_center
from src.world.terrain import make_rock_texture

# Message cards for the items: (title, line, icon). The Condor Feather has
# no card: it opens the new-ability screen (src/ui/ability_screen.py).
MESSAGES = {
    "golden_heart": ("Golden Heart", "Maximum health +1", "heart"),
}
SAFE_MARGIN = TILE        # no spikes this close = safe ground to return to
CRUMBLE_RANGE = (260, 170)  # px from a freed seal at which it starts to give way (on screen)
CRUMBLE_TIME = 1.1        # seconds of tremors before it breaks


def carve_walls(room):
    """Empty the tiles of every breakable or sealed wall, before the terrain
    renders."""
    for obj in room.objects_of("breakable_wall") + room.objects_of("sealed_wall"):
        BreakableWall("", obj.x, obj.y, obj.width, obj.height, 1).set_solid(room.grid, False)


def load_sprites(assets):
    """Every entity sprite, built once for the whole run.

    The creatures are AnimationSets: the packed sheet in
    assets/sprites/<name>/ if there is one, else the code placeholder."""
    get = assets.get

    def creature(name, placeholder):
        """The creature's AnimationSet, cached for the whole run."""
        return get(("anim", name), lambda: load_animations(name, placeholder), "global")
    return {
        "moss_beetle": creature("moss_beetle", make_beetle),
        "fog_moth": creature("fog_moth", make_moth),
        "lagoon_toad": creature("lagoon_toad", make_toad),
        "stone_condor": creature("stone_condor", make_condor),
        "condor_shadow": get("sprite_condor_shadow", lambda: make_shadow(80), "global"),
        "projectiles": get("sprite_projectiles", make_projectiles, "global"),
        "items": get("sprite_items", make_items, "global"),
        "altar": get("sprite_altar", make_altar, "global"),
        "slash": get("sprite_slash", make_slash_sprites, "global"),
        "telegraph": get("glow_telegraph", lambda: make_glow(34, (220, 210, 190), 0.9),
                         "global"),
        "altar_glow": get("glow_altar", lambda: make_glow(70, (232, 176, 80), 0.8), "global"),
        "item_glow": get("glow_item", lambda: make_glow(40, (232, 186, 74), 0.7), "global"),
    }


class RoomEntities:
    """Everything alive or collectable in one room."""

    def __init__(self, room, progress, assets, particles, projectiles):
        """Create the room's entities from its Tiled objects.

        The particle and projectile pools belong to the scene (one per run);
        the projectile pool is emptied here because a new room starts clean.
        """
        self.room = room
        self.grid = room.grid
        self.progress = progress
        self.particles = particles
        self.sprites = load_sprites(assets)
        self.projectiles = projectiles
        projectiles.clear()
        self.events = []
        self.cues = []
        self.enemies, self.gold, self.drops = [], [], []
        self.pickups, self.altars, self.walls = [], [], []
        self.boss = None
        self.gate = None
        self.time = 0.0
        self.near_altar = None
        rid = room.room_id

        for index, obj in enumerate(room.objects):
            key = f"{rid}:{obj.name or index}"
            kind = obj.props.get("kind")
            after = obj.props.get("appears_after")
            if obj.type == "enemy":
                if kind == "stone_condor":
                    if "stone_condor" not in progress.bosses:
                        self.boss = StoneCondor("stone_condor", obj.x, obj.y, self.grid)
                        self.enemies.append(self.boss)
                elif key not in progress.killed and kind in ENEMY_KINDS:
                    self.enemies.append(ENEMY_KINDS[kind](key, obj.x, obj.y))
            elif obj.type == "gold" and key not in progress.collected:
                self.gold.append(GoldPile(key, obj.x, obj.y, int(obj.props.get("amount", 5))))
            elif obj.type == "ability_pickup" and kind not in progress.items | progress.abilities:
                self.pickups.append(AbilityPickup(key, kind, obj.x, obj.y, after))
            elif obj.type == "altar":
                self.altars.append(Altar(obj.name, rid, obj.x, obj.y, after))
            elif obj.type == "breakable_wall" and key not in progress.broken:
                wall = BreakableWall(key, obj.x, obj.y, obj.width, obj.height,
                                     int(obj.props.get("hits", 3)))
                wall.set_solid(self.grid, True)
                self.walls.append(wall)
            elif obj.type == "sealed_wall" and key not in progress.broken:
                # Sealed until its boss is beaten; after that it still stands
                # until Tunjo sees it give way (the seal-breaking moment).
                opens = obj.props.get("opens_after")
                freed = opens in progress.bosses
                wall = BreakableWall(key, obj.x, obj.y, obj.width, obj.height, 1,
                                     sealed_by=None if freed else opens, crumbles=freed)
                wall.set_solid(self.grid, True)
                self.walls.append(wall)
            elif obj.type == "gate":
                self.gate = TempleGate(obj.x, obj.y, obj.width, obj.height)
                self.gate_sprite = assets.get("sprite_gate",
                                              lambda o=obj: make_gate(int(o.width), int(o.height)))

        rock = assets.get("rock_texture", make_rock_texture, "global")
        self.wall_sprites = {
            w.key: assets.get(("wall", w.width, w.height, w.hits, w.is_seal),
                              lambda w=w: make_wall(int(w.width), int(w.height), w.hits, rock,
                                                    sealed=w.is_seal))
            for w in self.walls}
        self.context = Context(self.grid, None, self.projectiles, particles,
                               self.sprites, self.events, self.cues)

    # -- queries -------------------------------------------------------------------

    @property
    def doors_locked(self):
        """Doors don't work while a boss fight is on."""
        return self.boss is not None and self.boss.engaged

    def altar(self, name):
        """The altar with this name, or None."""
        return next((a for a in self.altars if a.name == name), None)

    def counts(self):
        """Entity counts for the debug overlay."""
        alive = sum(1 for e in self.enemies if not e.dead)
        return alive, len(self.gold) + len(self.drops) + len(self.pickups)

    # -- update --------------------------------------------------------------------

    def update(self, dt, player, inp):
        """One physics step of the room (see the module docstring)."""
        self.time += dt
        self.events.clear()
        self.cues.clear()
        self.context.player = player
        for enemy in self.enemies:
            enemy.update(dt, self.context)
        self.projectiles.update(dt, self.grid)
        for drop in self.drops:
            drop.update(dt, self.grid)
        for wall in self.walls:
            wall.update(dt)
        for wall in [w for w in self.walls if w.crumbles]:
            self._crumble(wall, dt, player)

        if not player.dead:
            if player.slash.active:
                self._resolve_slash(player)
            self._resolve_damage(player)
            self._resolve_pickups(player)
            self._resolve_altars(player, inp)
            if player.body.on_ground and not self._near_spikes(player.body):
                player.safe_spot = (player.body.x, player.body.y)

        # Forget what is gone for good. The boss stays until it has flown off.
        self.enemies = [e for e in self.enemies
                        if not e.dead or (e is self.boss and not self._boss_gone())]
        self.drops = [d for d in self.drops if not d.taken]
        return self.events

    def _crumble(self, wall, dt, player):
        """A freed seal in view: it trembles (CRUMBLE_TIME), then breaks."""
        cx, cy = wall.x + wall.width / 2, wall.y + wall.height / 2
        px, py = player.body.center
        if abs(px - cx) > CRUMBLE_RANGE[0] or abs(py - cy) > CRUMBLE_RANGE[1]:
            return
        before = wall.crumble_time
        wall.crumble_time += dt
        if int(before / 0.28) != int(wall.crumble_time / 0.28):     # a tremor
            wall.shake = wall.SHAKE_TIME
            self.cues.append("wall_hit")
            for _ in range(4):
                self.particles.spawn("ash", cx, wall.y + wall.height * 0.3)
        if wall.crumble_time >= CRUMBLE_TIME:
            self._break_seal(wall)

    def _break_seal(self, wall):
        """The Fog Seal gives way: fog, ash and gold, a strong shake, a reward."""
        wall.broken = True
        wall.set_solid(self.grid, False)
        self.progress.broken.add(wall.key)
        self.walls.remove(wall)
        cx, cy = wall.x + wall.width / 2, wall.y + wall.height / 2
        for kind, count in (("mist", 30), ("ash", 30), ("glint", 24)):
            for _ in range(count):
                self.particles.spawn(kind, cx, cy)
        self.cues.append("seal_break")
        self.events.append(("message", ("The Fog Seal is broken", "The way up is open",
                                         "seal", "reward")))

    def _boss_gone(self):
        """True once the freed condor has left the screen."""
        return self.boss.state == "freed" and self.boss.timer <= 0

    def _resolve_slash(self, player):
        """What the active slash hits this step."""
        slash = player.slash
        box = slash.hitbox(player.body)
        pogo = False
        cx = player.body.center[0]
        for enemy in self.enemies:
            if enemy in slash.hit or enemy.dead or not overlaps(box, enemy.rect()):
                continue
            slash.hit.add(enemy)
            boss, hp_before = enemy is self.boss, enemy.hp
            if enemy.hit(1, cx, self.context):
                self._enemy_defeated(enemy)
                self.cues.append("boss_defeated" if boss else "enemy_die")
            elif enemy.hp < hp_before:              # a dormant statue takes no damage
                self.cues.append("boss_hit" if boss else "enemy_hit")
            pogo = True
        for wall in self.walls:
            if wall in slash.hit or not overlaps(box, wall.rect()):
                continue
            slash.hit.add(wall)
            for _ in range(5):
                self.particles.spawn("ash", wall.x + wall.width / 2, box[1] + box[3] / 2)
            if wall.sealed_by:
                wall.hit(self.grid)                  # it only shakes
                self.cues.append("wall_hit")
            elif wall.crumbles:
                self._break_seal(wall)
            elif wall.hit(self.grid):
                self.progress.broken.add(wall.key)
                for _ in range(24):
                    self.particles.spawn("ash", wall.x + wall.width / 2, wall.y + wall.height / 2)
                self.walls.remove(wall)
                self.events.append(("message", ("The wall crumbles", "", None, "toast")))
                self.cues.append("wall_break")
            else:
                self.cues.append("wall_hit")
            pogo = True
        for p in list(self.projectiles.active):
            if p.kind != "shockwave" and overlaps(box, p.rect()):
                self.projectiles.kill(p)
                self.cues.append("parry")
                pogo = True
        if slash.direction == "down":
            if not pogo and "spikes" not in slash.hit and touches_spikes(self.grid, box, 0):
                slash.hit.add("spikes")
                pogo = True
            if pogo:
                player.pogo()
                slash.cancel()          # one bounce per swing
        elif pogo and slash.direction == "side" and "recoil" not in slash.hit:
            slash.hit.add("recoil")
            player.recoil()

    def _enemy_defeated(self, enemy):
        """Count the kill and drop its gold."""
        if enemy is not self.boss:
            self.progress.killed.add(enemy.key)
        x, y, w, h = enemy.rect()
        for _ in range(enemy.gold):
            self.drops.append(GoldDrop(x + w / 2, y + h / 2))

    def _resolve_damage(self, player):
        """Contact with enemies, projectiles and spikes."""
        body = body_rect(player.body)
        for enemy in self.enemies:
            rect = enemy.contact_rect()
            if rect and overlaps(body, rect):
                player.hurt(rect[0] + rect[2] / 2)
        for p in list(self.projectiles.active):
            if overlaps(body, p.rect()) and player.hurt(p.x):
                if p.kind != "shockwave":
                    self.projectiles.kill(p)
        if touches_spikes(self.grid, body):
            if player.hurt(player.body.center[0]):
                self.events.append(("spikes", None))

    def _near_spikes(self, body):
        """True if spikes are within SAFE_MARGIN of the body."""
        for _, _, kind in self.grid.tiles_in_rect(body.x - SAFE_MARGIN, body.y,
                                                  body.width + 2 * SAFE_MARGIN,
                                                  body.height + 2):
            if kind == SPIKE:
                return True
        return False

    def _resolve_pickups(self, player):
        """Gold piles, enemy drops, abilities and the temple gate."""
        body = body_rect(player.body)
        progress = self.progress
        for pile in self.gold:
            if overlaps(body, pile.rect()):
                pile.taken = True
                progress.gold += pile.amount
                progress.collected.add(pile.key)
                self.cues.append("gold")
                for _ in range(6):
                    self.particles.spawn("glint", pile.x, pile.y - 6)
        self.gold = [g for g in self.gold if not g.taken]
        for drop in self.drops:
            if drop.ready() and overlaps(body, drop.rect()):
                drop.taken = True
                progress.gold += 1
                self.cues.append("gold")
        for item in self.pickups:
            if item.visible(progress.bosses) and overlaps(body, item.rect()):
                item.taken = True
                if item.kind == "double_jump":
                    progress.abilities.add("double_jump")
                else:
                    progress.items.add(item.kind)
                    progress.max_hp += 1
                    player.refill(progress.max_hp, progress.max_gourds)
                self.cues.append("pickup")
                for _ in range(14):
                    self.particles.spawn("glint", item.x, item.y - 28)
                if item.kind == "double_jump":           # a full screen that teaches it
                    self.events.append(("ability", item.kind))
                else:
                    self.events.append(("message", MESSAGES.get(item.kind, (item.kind, "", None))))
        self.pickups = [p for p in self.pickups if not p.taken]
        if self.gate and not progress.finished and overlaps(body, self.gate.rect()):
            progress.finished = True
            self.events.append(("finished", None))

    def _resolve_altars(self, player, inp):
        """Up beside a lit altar: rest."""
        self.near_altar = None
        for altar in self.altars:
            if altar.active(self.progress.bosses) and altar.in_reach(player.body):
                self.near_altar = altar
                if inp.up_pressed and player.body.on_ground:
                    self.events.append(("rest", altar))

    # -- draw ----------------------------------------------------------------------

    def draw_back(self, surface, offset):
        """Props behind the creatures: gate, altars, walls, shadow."""
        sprites, bosses = self.sprites, self.progress.bosses
        if self.gate:
            self.gate.draw(surface, offset, self.gate_sprite)
        for altar in self.altars:
            lit = altar.active(bosses)
            if lit:
                draw_glow(surface, sprites["altar_glow"], (altar.x, altar.y - 40), offset)
            altar.draw(surface, offset, sprites["altar"], lit)
        for wall in self.walls:
            wall.draw(surface, offset, self.wall_sprites[wall.key], self.time)
        if self.boss:
            shadow = self.boss.shadow_point(self.grid)
            if shadow and shadow[2] > 0.05:
                x, floor, _ = shadow
                s = sprites["condor_shadow"]
                surface.blit(s, (round((x - offset[0]) * WORLD_SCALE - s.get_width() / 2),
                                 round((floor - offset[1]) * WORLD_SCALE - s.get_height() / 2)))

    def draw_front(self, surface, offset, alpha):
        """Pickups, enemies, projectiles and prompts."""
        sprites, bosses = self.sprites, self.progress.bosses
        for item in self.pickups:
            if item.visible(bosses):
                draw_glow(surface, sprites["item_glow"], item.center(self.time), offset)
                item.draw(surface, offset, sprites["items"], self.time)
        for pile in self.gold:
            pile.draw(surface, offset, sprites["items"], self.time)
        for drop in self.drops:
            drop.draw(surface, offset, sprites["items"], self.time)
        for enemy in self.enemies:
            if getattr(enemy, "telegraphing", False):
                x, y, w, h = enemy.render_rect(alpha)
                draw_glow(surface, sprites["telegraph"], (x + w / 2, y + h / 2), offset)
            enemy.draw(surface, offset, alpha, sprites)
        self.projectiles.draw(surface, offset, sprites["projectiles"], alpha)

    def draw_ui(self, ui, offset, world_to_ui, inp=None):
        """Text over the world (full resolution): the altar's rest prompt, with
        the Up button drawn as a glyph for the device in use (keyboard key or
        controller button, src/ui/glyphs.py).

        offset is the camera offset; room point - offset is the point on the
        world view, and world_to_ui turns it into UI design units (960x540),
        which the UiLayer scales to the full-res layer.
        """
        if self.near_altar:
            a = self.near_altar
            blit_center(ui, rich_text("{up}  Rest", 20, (240, 226, 180), inp),
                        (a.x - offset[0]) * world_to_ui, (a.y - 76 - offset[1]) * world_to_ui)
