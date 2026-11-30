"""
The world graph: which rooms exist, where they sit on the map, and how
doors connect them.

niveles/world.json lists the rooms, their file and their position on the
map screen (Phase 4). Doors live in each room file (Tiled objects with
target_room + target_door). validate() checks at start-up that every door
points to an existing door that points back, so a typo in Tiled is caught
immediately instead of mid-game.

validate() also keeps a small summary of every room for the map screen
(map_info): its size in pixels, its doors and its altars, so the map can be
drawn without loading the rooms again.

Door sides: a door touching the left/right edge is a side door; one on the
top/bottom edge is a vertical door. The side decides where the player
appears in the target room (see play_scene.arrive).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import json

from src.core.config import TILE
from src.world.tiled import RoomFormatError, load_room


def door_side(door, grid):
    """'left' | 'right' | 'up' | 'down': the room edge the door touches."""
    width, height = grid.pixel_size
    if door.x <= TILE / 2:
        return "left"
    if door.x + door.width >= width - TILE / 2:
        return "right"
    if door.y <= TILE / 2:
        return "up"
    if door.y + door.height >= height - TILE / 2:
        return "down"
    raise RoomFormatError(f"door '{door.name}' does not touch a room edge")


class World:
    """Room catalog loaded from world.json."""

    def __init__(self, folder):
        """Read world.json from the levels folder."""
        self.folder = folder
        with open(folder / "world.json", encoding="utf-8") as file:
            data = json.load(file)
        self.start_room = data["start_room"]
        self.rooms = {room["id"]: room for room in data["rooms"]}
        self.map_info = {}

    def load(self, room_id):
        """Load one room's data from its Tiled file."""
        if room_id not in self.rooms:
            raise RoomFormatError(f"unknown room '{room_id}'")
        return load_room(self.folder / self.rooms[room_id]["file"])

    def validate(self):
        """Check every door's target exists and links back. Returns problems."""
        problems = []
        loaded = {room_id: self.load(room_id) for room_id in self.rooms}
        for room_id, room in loaded.items():
            self.map_info[room_id] = {
                "size": room.grid.pixel_size,
                "title": room.props.get("title", room_id),
                "doors": [(d.center, d.props.get("target_room"), d.props.get("target_door"),
                           d.name) for d in room.objects_of("door")],
                "altars": [(a.name, a.x, a.y) for a in room.objects_of("altar")],
                "seals": [(s.name, s.x + s.width / 2, s.y + s.height / 2)
                          for s in room.objects_of("sealed_wall")],
            }
        for room_id, room in loaded.items():
            for door in room.objects_of("door"):
                target_room = door.props.get("target_room")
                target_door = door.props.get("target_door")
                try:
                    door_side(door, room.grid)
                    back = loaded[target_room].door(target_door)
                except (KeyError, RoomFormatError) as error:
                    problems.append(f"{room_id}.{door.name}: {error}")
                    continue
                if (back.props.get("target_room"), back.props.get("target_door")) \
                        != (room_id, door.name):
                    problems.append(f"{room_id}.{door.name} -> {target_room}.{target_door} "
                                    "does not link back")
        return problems
