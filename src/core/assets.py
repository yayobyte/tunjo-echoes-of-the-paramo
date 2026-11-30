"""
Asset cache with explicit scopes, for memory management.

Two scopes:
- "global": built once and kept for the whole run (noise textures, glow
  sprites, particle sprites, the player sprite);
- "room": art that belongs to the current room (terrain, parallax layers,
  decor frames). The whole scope is dropped when the player changes room,
  so only one room's art is in memory at a time.

get(key, factory, scope) builds an asset on first use, then returns the
cached object. stats() reports counts and the approximate memory used by
Surfaces (width x height x bytes per pixel), shown in the F3 overlay.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import pygame


def surface_bytes(obj):
    """Approximate bytes held by a Surface, or by Surfaces nested in lists/dicts."""
    if isinstance(obj, pygame.Surface):
        width, height = obj.get_size()
        return width * height * obj.get_bytesize()
    if isinstance(obj, dict):
        return sum(surface_bytes(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return sum(surface_bytes(v) for v in obj)
    return sum(surface_bytes(v) for v in getattr(obj, "__dict__", {}).values()
               if isinstance(v, (pygame.Surface, list, tuple, dict)))


class AssetCache:
    """Build-once storage, grouped in scopes that can be unloaded."""

    def __init__(self):
        """Start with empty global and room scopes."""
        self.scopes = {"global": {}, "room": {}}

    def get(self, key, factory, scope="room"):
        """Return the cached asset for key, building it with factory() if absent."""
        store = self.scopes[scope]
        if key not in store:
            store[key] = factory()
        return store[key]

    def unload(self, scope):
        """Drop every asset of a scope (room change). Python frees the memory."""
        self.scopes[scope] = {}

    def stats(self):
        """{scope: (asset count, MB of Surfaces)}."""
        return {name: (len(store), sum(surface_bytes(a) for a in store.values()) / 1e6)
                for name, store in self.scopes.items()}
