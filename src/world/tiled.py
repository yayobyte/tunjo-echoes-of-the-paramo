"""
Loader for rooms made in the Tiled editor (JSON export: .tmj + .tsj).

The contract of a room file (niveles/*.tmj):
- tile size 24 x 24, orthogonal, not infinite;
- tile layer "collision": uses the helper tileset collision.tsj, whose
  tiles carry the property kind = solid | oneway | spike;
- object layer "objects": rectangles and points whose type (Tiled
  "class") is one of player_spawn, door, altar, ability_pickup, gold,
  enemy, breakable_wall, sealed_wall, glow, gate, camera_bounds, hint,
  water, waterfall, updraft (rising wind, src/world/updraft.py). Doors need the
  properties target_room and target_door, and their name is the door id;
- map properties: biome, music, fog_level, parallax_preset, and optionally
  fore_spacing / fore_chance (the room's own foreground-object spacing and
  chance) or fore_at (foreground objects placed by hand,
  "image.png@x, ..."), src/world/painted.py.

Only the collision layer is read as tiles: all room art is generated in
code from it (terrain.py).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

from src.core.config import TILE
from src.physics.tiles import EMPTY, ONEWAY, SOLID, SPIKE, TileGrid

KINDS = {"solid": SOLID, "oneway": ONEWAY, "spike": SPIKE}


class RoomFormatError(ValueError):
    """A room file does not follow the contract above."""


@dataclass
class MapObject:
    """One object of the "objects" layer, in room pixels."""

    name: str
    type: str
    x: float
    y: float
    width: float
    height: float
    props: dict = field(default_factory=dict)

    @property
    def rect(self):
        """(x, y, w, h) tuple."""
        return self.x, self.y, self.width, self.height

    @property
    def center(self):
        """Center point."""
        return self.x + self.width / 2, self.y + self.height / 2


@dataclass
class RoomData:
    """Everything the game needs from one room file."""

    room_id: str
    grid: TileGrid
    props: dict
    objects: list

    def objects_of(self, kind):
        """All objects of a given type."""
        return [o for o in self.objects if o.type == kind]

    def door(self, name):
        """The door object with this name."""
        for obj in self.objects_of("door"):
            if obj.name == name:
                return obj
        raise RoomFormatError(f"room '{self.room_id}' has no door '{name}'")


def _properties(raw):
    """Tiled stores properties as [{name, type, value}]; turn them into a dict."""
    return {p["name"]: p["value"] for p in raw or []}


def _tileset_kinds(tileset_path):
    """Map each local tile id of an external tileset to a collision kind."""
    with open(tileset_path, encoding="utf-8") as file:
        tileset = json.load(file)
    kinds = {}
    for tile in tileset.get("tiles", []):
        kind = _properties(tile.get("properties")).get("kind")
        if kind not in KINDS:
            raise RoomFormatError(f"{tileset_path.name}: tile {tile['id']} has no valid 'kind'")
        kinds[tile["id"]] = KINDS[kind]
    return kinds


def load_room(path):
    """Read a .tmj file and return its RoomData."""
    path = Path(path)
    with open(path, encoding="utf-8") as file:
        data = json.load(file)
    if data.get("tilewidth") != TILE or data.get("tileheight") != TILE:
        raise RoomFormatError(f"{path.name}: tiles must be {TILE}x{TILE}")
    if data.get("infinite"):
        raise RoomFormatError(f"{path.name}: infinite maps are not supported")

    # gid -> kind, from every tileset the map references.
    gid_kinds = {}
    for ref in data.get("tilesets", []):
        kinds = _tileset_kinds(path.parent / ref["source"])
        for local_id, kind in kinds.items():
            gid_kinds[ref["firstgid"] + local_id] = kind

    width, height = data["width"], data["height"]
    grid = TileGrid(width, height)
    objects = []
    for layer in data.get("layers", []):
        if layer["type"] == "tilelayer" and layer["name"] == "collision":
            cells = layer["data"]
            for i, gid in enumerate(cells):
                gid &= 0x1FFFFFFF            # clear Tiled's flip/rotation bits
                grid.cells[i // width][i % width] = gid_kinds.get(gid, EMPTY)
        elif layer["type"] == "objectgroup" and layer["name"] == "objects":
            for obj in layer.get("objects", []):
                objects.append(MapObject(
                    name=obj.get("name", ""),
                    type=obj.get("type") or obj.get("class", ""),
                    x=obj["x"], y=obj["y"],
                    width=obj.get("width", 0), height=obj.get("height", 0),
                    props=_properties(obj.get("properties"))))

    return RoomData(path.stem, grid, _properties(data.get("properties")), objects)
