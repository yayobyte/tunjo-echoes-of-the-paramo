"""
RoomView: everything visual about the current room, built at load time.

It asks the AssetCache for each piece, so shared assets (rock texture,
a biome's painted ground pieces, fog texture, glow sprites) are built once
per run, and the room's own art
(terrain, parallax, decor, fog bands) lives in the "room" scope that is
unloaded on the next room change.

Draw order (back to front), split around the entities:
    draw_back:  sky + painted parallax (the fog's color wash is baked
                into them) -> back fog -> glows (additive) ->
                waterfalls -> terrain -> swaying decor -> still water
    (entities are drawn by the scene here)
    draw_front: front fog band
    draw_foreground: painted layers in front of the characters (after the
                sprite-sheet characters are flushed, so they pass in front
                of Tunjo too)
Altars draw their own glow (room_entities.py), because a boss altar stays
dark until the boss is beaten. Object markers (where each Tiled object
sits) are only drawn while the F3 overlay is open.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import zlib

import pygame

from src.core.config import WORLD_SCALE
from src.fx.fog import Fog, make_fog_texture
from src.fx.glow import draw_glow, make_glow
from src.fx.water import WaterLayer
from src.world.background import ParallaxBackground
from src.world.biomes import get_biome
from src.world.decor import place_decor
from src.world.terrain import load_terrain_art, make_rock_texture, render_terrain

GOLD_GLOW = (232, 176, 80)
MARKER_COLORS = {"enemy": (220, 80, 80), "gold": (240, 200, 80), "altar": (240, 220, 160),
                 "ability_pickup": (120, 220, 255), "breakable_wall": (200, 140, 255),
                 "sealed_wall": (170, 180, 190), "hint": (214, 220, 206),
                 "gate": (180, 180, 220), "player_spawn": (120, 255, 140),
                 "water": (90, 160, 180), "waterfall": (150, 200, 220),
                 "updraft": (200, 230, 240)}


def parse_color(value, default):
    """'#rrggbb' -> (r, g, b); anything else -> default."""
    if isinstance(value, str) and value.startswith("#") and len(value) in (7, 9):
        value = value[-6:]
        return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))
    return default


class RoomView:
    """Cached art of one room and how to draw it."""

    def __init__(self, data, assets):
        """Build (or fetch from cache) every visual layer of the room."""
        self.data = data
        self.biome = biome = get_biome(data.props.get("biome", "paramo"))
        seed = zlib.crc32(data.room_id.encode())
        grid = data.grid
        room_w, room_h = grid.pixel_size
        fog_level = float(data.props.get("fog_level", 0.2))

        rock_texture = assets.get("rock_texture", make_rock_texture, "global")
        fog_texture = assets.get(("fog_texture", biome.fog),
                                 lambda: make_fog_texture(biome.fog, seed=11), "global")
        terrain_art = assets.get(("terrain_art", biome.name),
                                 lambda: load_terrain_art(biome.name), "global")
        self.terrain = assets.get("terrain", lambda: render_terrain(grid, biome, seed, rock_texture,
                                                                    terrain_art))
        self.fog = assets.get("fog", lambda: Fog(fog_texture, biome.fog, fog_level))
        self.background = assets.get("background", lambda: self.fog.washed(
            ParallaxBackground(biome, room_h, seed, {
                "spacing": data.props.get("fore_spacing"),
                "at": data.props.get("fore_at"),
                "chance": data.props.get("fore_chance")})))
        self.water = assets.get("water", lambda: WaterLayer(data.objects, seed))
        self.decor = assets.get("decor", lambda: place_decor(grid, biome, seed))

        self.glows = []
        for obj in data.objects:
            if obj.type == "glow":
                radius = int(obj.props.get("radius", 120))
                color = parse_color(obj.props.get("color"), GOLD_GLOW)
            elif obj.type == "gate":
                radius, color = 120, (120, 120, 150)
            else:
                continue
            sprite = assets.get(("glow", radius, color),
                                lambda r=radius, c=color: make_glow(r, c, 0.8), "global")
            self.glows.append((sprite, obj.center))

        self.markers = assets.get("markers", self._build_markers)

    def _build_markers(self):
        """Labelled boxes for gameplay objects (debug view only)."""
        font = pygame.font.Font(None, 30)
        k = WORLD_SCALE
        markers = []
        for obj in self.data.objects:
            color = MARKER_COLORS.get(obj.type)
            if color is None:
                continue
            label = obj.props.get("kind") or obj.name or obj.type
            text = font.render(label, True, color)
            w, h = max(int(obj.width), 10), max(int(obj.height), 10)
            x, y = obj.x - (w / 2 if obj.width == 0 else 0), obj.y - (h if obj.height == 0 else 0)
            label_h = text.get_height()
            box = pygame.Surface((max(w * k, text.get_width()), h * k + label_h), pygame.SRCALPHA)
            box.fill((*color, 60), (0, label_h, w * k, h * k))
            box.fill(color, (0, label_h, w * k, 2))
            box.blit(text, (0, 0))
            markers.append((box.convert_alpha(), (x, y - label_h / k)))
        return markers

    def draw_back(self, surface, offset, time):
        """Everything behind the entities."""
        self.background.draw(surface, offset)
        self.fog.draw(surface, offset, time, front=False)
        for sprite, center in self.glows:
            draw_glow(surface, sprite, center, offset)
        self.water.draw_falls(surface, offset, time)
        k = WORLD_SCALE
        surface.blit(self.terrain, (0, 0),
                     pygame.Rect((round(offset[0] * k), round(offset[1] * k)), surface.get_size()))
        self.decor.draw(surface, offset, time)
        self.water.draw_pools(surface, offset, time)

    def draw_front(self, surface, offset, time):
        """Everything in front of the entities."""
        self.fog.draw(surface, offset, time, front=True)

    def draw_foreground(self, surface, offset):
        """Painted layers in front of everything in the world."""
        self.background.draw_front(surface, offset)

    def draw_markers(self, surface, offset):
        """Debug: show where gameplay objects are placed."""
        ox, oy = offset
        for box, (x, y) in self.markers:
            surface.blit(box, (round((x - ox) * WORLD_SCALE), round((y - oy) * WORLD_SCALE)))
