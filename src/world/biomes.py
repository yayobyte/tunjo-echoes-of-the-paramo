"""
Biome presets: palette and decoration rules per kind of place.

A room names its biome in Tiled (the room property "biome"). Everything
that draws the room (sky, terrain, vines, particles, fog) reads its colors
and densities from here; the painted parallax layers are in
assets/backgrounds/<name>/ (layers.json, src/world/painted.py), found by
the biome's name. A new biome is a new entry plus its paintings.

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
    layer_style: str              # "cave" for terrain under a ceiling; else open sky
    rock: tuple
    moss: tuple
    moss_dark: tuple
    grass: tuple
    plank: tuple
    spike: tuple
    fog: tuple
    vines: float                  # chance per eligible ceiling tile
    particles: tuple              # ambient particle kinds
    particle_count: int


BIOMES = {
    "lagoon": Biome(
        "lagoon", (24, 40, 66), (120, 140, 150),
        "mountains",
        rock=(72, 66, 58), moss=(92, 112, 84), moss_dark=(62, 80, 60),
        grass=(128, 146, 104), plank=(118, 96, 70), spike=(190, 184, 170),
        fog=(200, 210, 214), vines=0.0,
        particles=("glint", "spore"), particle_count=60),
    "paramo": Biome(
        "paramo", (20, 32, 58), (96, 126, 136),
        "mountains",
        rock=(56, 66, 70), moss=(88, 116, 86), moss_dark=(58, 82, 62),
        grass=(132, 152, 102), plank=(118, 96, 70), spike=(190, 184, 170),
        fog=(196, 206, 210), vines=0.15,
        particles=("spore", "mist"), particle_count=70),
    "cave": Biome(
        "cave", (10, 14, 22), (30, 40, 52),
        "cave",
        rock=(44, 50, 60), moss=(58, 84, 78), moss_dark=(38, 58, 56),
        grass=(70, 104, 94), plank=(100, 82, 62), spike=(170, 172, 168),
        fog=(120, 134, 140), vines=0.45,
        particles=("mist", "spore"), particle_count=55),
    "cliff": Biome(
        "cliff", (30, 48, 80), (150, 166, 176),
        "cliffs",
        rock=(78, 76, 72), moss=(96, 116, 88), moss_dark=(66, 84, 64),
        grass=(138, 152, 110), plank=(120, 98, 72), spike=(196, 190, 176),
        fog=(214, 220, 224), vines=0.25,
        particles=("feather", "mist"), particle_count=50),
    "temple": Biome(
        "temple", (26, 28, 40), (92, 96, 104),
        "mountains",
        rock=(70, 70, 74), moss=(90, 96, 92), moss_dark=(62, 66, 64),
        grass=(110, 116, 108), plank=(104, 90, 74), spike=(180, 176, 168),
        fog=(170, 172, 178), vines=0.2,
        particles=("mist", "ash"), particle_count=80),
}


def get_biome(name):
    """Biome preset by name; unknown names fall back to the páramo."""
    return BIOMES.get(name, BIOMES["paramo"])
