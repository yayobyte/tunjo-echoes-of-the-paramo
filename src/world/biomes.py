"""
Biome presets: palette and decoration rules per kind of place.

A room names its biome in Tiled (the room property "biome"). Everything
that draws the room (sky, parallax, terrain, decor, particles, fog) reads
its colors and densities from here, so a new biome is just a new entry.

Scenery (src/world/scenery.py): wax palms in the far valleys of the lagoon
and the cliffs, streams on the páramo's peaks, and an optional painted
far layer per biome (far_art, made by tools/prep_background.py).

Palette rule (GDD §6.1): cold blues, greens and ochres; gold is reserved
for Tunjo, gold dust, altars and relics.

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Biome:
    """Colors and decoration settings of one biome."""

    name: str
    sky_top: tuple
    sky_bottom: tuple
    layers: tuple                 # parallax silhouette colors, far -> near
    layer_style: str              # "mountains" | "cave" | "cliffs"
    rock: tuple
    moss: tuple
    moss_dark: tuple
    grass: tuple
    plank: tuple
    spike: tuple
    fog: tuple
    frailejones: float            # chance per eligible ground spot
    vines: float                  # chance per eligible ceiling tile
    particles: tuple              # ambient particle kinds
    particle_count: int
    palms: float = 0.0            # wax palms per 100 px on the second-farthest layer
    streams: int = 0              # thin streams down the mid layer's peaks
    far_art: str = ""             # assets/backgrounds/<name>.png replaces the farthest
                                  # ridge (a missing file keeps the noise ridge)


BIOMES = {
    "lagoon": Biome(
        "lagoon", (24, 40, 66), (120, 140, 150),
        ((92, 112, 132), (70, 90, 108), (50, 68, 82)), "mountains",
        rock=(72, 66, 58), moss=(92, 112, 84), moss_dark=(62, 80, 60),
        grass=(128, 146, 104), plank=(118, 96, 70), spike=(190, 184, 170),
        fog=(200, 210, 214), frailejones=0.25, vines=0.0,
        particles=("glint", "spore"), particle_count=60,
        palms=1.4, far_art="lagoon_far"),
    "paramo": Biome(
        "paramo", (20, 32, 58), (96, 126, 136),
        ((84, 104, 124), (64, 86, 100), (46, 66, 74), (34, 50, 54)), "mountains",
        rock=(56, 66, 70), moss=(88, 116, 86), moss_dark=(58, 82, 62),
        grass=(132, 152, 102), plank=(118, 96, 70), spike=(190, 184, 170),
        fog=(196, 206, 210), frailejones=0.35, vines=0.15,
        particles=("spore", "mist"), particle_count=70,
        streams=2, far_art="paramo_far"),
    "cave": Biome(
        "cave", (10, 14, 22), (30, 40, 52),
        ((34, 42, 54), (26, 32, 42), (18, 24, 32)), "cave",
        rock=(44, 50, 60), moss=(58, 84, 78), moss_dark=(38, 58, 56),
        grass=(70, 104, 94), plank=(100, 82, 62), spike=(170, 172, 168),
        fog=(120, 134, 140), frailejones=0.0, vines=0.45,
        particles=("mist", "spore"), particle_count=55,
        far_art="cave_far"),
    "cliff": Biome(
        "cliff", (30, 48, 80), (150, 166, 176),
        ((122, 138, 152), (96, 112, 126), (70, 84, 96)), "cliffs",
        rock=(78, 76, 72), moss=(96, 116, 88), moss_dark=(66, 84, 64),
        grass=(138, 152, 110), plank=(120, 98, 72), spike=(196, 190, 176),
        fog=(214, 220, 224), frailejones=0.1, vines=0.25,
        particles=("feather", "mist"), particle_count=50,
        palms=1.0, far_art="cliff_far"),
    "temple": Biome(
        "temple", (26, 28, 40), (92, 96, 104),
        ((80, 84, 96), (62, 66, 76), (44, 48, 56)), "mountains",
        rock=(70, 70, 74), moss=(90, 96, 92), moss_dark=(62, 66, 64),
        grass=(110, 116, 108), plank=(104, 90, 74), spike=(180, 176, 168),
        fog=(170, 172, 178), frailejones=0.0, vines=0.2,
        particles=("mist", "ash"), particle_count=80,
        far_art="temple_far"),
}


def get_biome(name):
    """Biome preset by name; unknown names fall back to the páramo."""
    return BIOMES.get(name, BIOMES["paramo"])
