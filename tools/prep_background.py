"""
Turn a painted or generated image into one painted parallax layer.

    python3 tools/prep_background.py lagoon/far
    python3 tools/prep_background.py lagoon/front
    python3 tools/prep_background.py lagoon/near --append near_b --seam-mode fade
    python3 tools/prep_background.py paramo/mid --key-sky 40 --fade-top 0.25,0.5
    python3 tools/prep_background.py cliff/near --alpha-clip 150,235

Input: art_src/backgrounds/<biome>/<layer>.png (or .jpg / .jpeg / .webp).
Output: assets/backgrounds/<biome>/<layer>.png. The biome's layers.json in
that folder lists its layers, their speeds and heights
(src/world/painted.py); a biome without one keeps the code-drawn ridges.

Steps:
1. Scale to the screen: the image's height becomes --height (default
   VIEW_H * WORLD_SCALE, 1080 px: the world is drawn at full 1080p),
   keeping its aspect ratio (smooth scale).
2. Transparent sky, two ways (both optional, they multiply):
   - --key-sky T: alpha from each pixel's distance to the sky color (the
     average of the top row): distance 0 -> transparent, >= T -> opaque.
     Done BEFORE the seam, so sky and ridge are told apart on the
     original pixels;
   - --fade-top A,B: transparent above A (a fraction of the height),
     opaque below B, a linear ramp between (applied after the seam).
   The game's own sky gradient then shows through.
   - --alpha-clip A,B: remaps the image's own alpha (0..255), before the
     key and the seam: below A -> 0, above B -> 255, linear between,
         alpha' = clamp((alpha - A) / (B - A), 0, 1) * 255
     A generator sometimes leaves a faint, coloured halo (alpha ~10-150)
     around a transparent layer's shapes; this removes it and keeps the
     shapes' soft edges.
1b. Optional, --append B [C ...]: more panels of the same layer (e.g. a
   continuation generated from the first), scaled to the same height and
   joined to its right, each overlapping the previous by --join (a
   fraction of the panel width) with a linear cross-fade of color and
   alpha. A wider strip repeats less often on screen.
3. Make it tile horizontally: the last `seam` columns (--seam, a fraction
   of the width) are cross-faded into the first ones and then cut off,
       out[x] = lerp(in[x + W - n], in[x], x / n)   for x < n
   so the right edge continues the left edge (colors weighted by alpha,
   premultiplied, as in --append). A silhouette (keyed with
   --key-sky, or an image that comes with a transparent sky: its top row
   is transparent) gets its skyline morphed instead: per seam column, the
   ridge's top in both ends (ha, hb) is interpolated, h = lerp(ha, hb, t),
   and both columns are shifted to start at h before their colors are
   cross-faded. A plain cross-fade of two different skylines would show a
   double, half-transparent ghost.
4. Optional, --palette: quantize to the biome's palette (the biome's sky,
   fog and layer colors, with the midpoints between neighbours added),
   each pixel taking the nearest color (squared RGB distance); --dither
   adds a 4x4 ordered (Bayer) dither before the lookup. Made for the
   earlier pixel-art look; at 1080p it posterizes a painting, so it's off
   by default and the painting keeps its own colors.
5. Saved as PNG with alpha.

Standard library and pygame only (pygame-ce is the game's dependency).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from src.core.config import VIEW_H, WORLD_SCALE  # noqa: E402
from src.world.biomes import BIOMES  # noqa: E402

SRC = ROOT / "art_src" / "backgrounds"
OUT = ROOT / "assets" / "backgrounds"
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def fail(message):
    """Clear error, exit code 1."""
    sys.exit(f"[prep_background] ERROR: {message}")


def luminance(c):
    """Perceived brightness of an RGB color."""
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def biome_palette(biome):
    """The biome's colors plus the midpoints between neighbours."""
    base = sorted({biome.sky_top, biome.sky_bottom, biome.fog, *biome.layers}, key=luminance)
    palette = []
    for a, b in zip(base, base[1:]):
        palette += [a, tuple((x + y) // 2 for x, y in zip(a, b))]
    return palette + [base[-1]]


def nearest(color, palette, cache):
    """The palette color closest to `color` (squared RGB distance), cached."""
    hit = cache.get(color)
    if hit is None:
        hit = min(palette, key=lambda p: (p[0] - color[0]) ** 2 + (p[1] - color[1]) ** 2
                  + (p[2] - color[2]) ** 2)
        cache[color] = hit
    return hit


def mix(a, b, t):
    """Cross-fade two RGBA pixels with premultiplied alpha: a transparent
    pixel's color (often a generator's leftover halo) adds nothing."""
    alpha = a[3] + (b[3] - a[3]) * t
    if alpha <= 0:
        return (0, 0, 0, 0)
    wa, wb = a[3] * (1 - t), b[3] * t
    return (*(round((p * wa + q * wb) / (wa + wb)) for p, q in zip(a[:3], b[:3])),
            round(alpha))


def skyline(image, x):
    """The first row of column x that is mostly opaque (the ridge's top)."""
    for y in range(image.get_height()):
        if image.get_at((x, y))[3] >= 128:
            return y
    return image.get_height()


def find_source(name):
    """art_src/backgrounds/<name>.<png|jpg|jpeg|webp>."""
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        path = SRC / f"{name}{ext}"
        if path.is_file():
            return path
    fail(f"no art_src/backgrounds/{name}.png (or .jpg/.jpeg/.webp)")


def main():
    """Process one image into a far layer."""
    parser = argparse.ArgumentParser(description="Make a far parallax layer from an image.")
    parser.add_argument("name", help="<biome>/<layer> without extension (e.g. lagoon/far)")
    parser.add_argument("--biome", choices=sorted(BIOMES),
                        help="the palette for --palette (default: the folder name)")
    parser.add_argument("--height", type=int, default=VIEW_H * WORLD_SCALE)
    parser.add_argument("--seam", type=float, default=0.12, help="cross-faded width fraction")
    parser.add_argument("--append", nargs="+", default=[],
                        help="more panels joined to the right (layer names in the same folder)")
    parser.add_argument("--join", type=float, default=0.06,
                        help="overlap of each appended panel, a fraction of its width")
    parser.add_argument("--seam-mode", choices=("auto", "morph", "fade"), default="auto",
                        help="morph the skyline (hard silhouettes) or cross-fade (soft edges)")
    parser.add_argument("--key-sky", type=float, default=0.0, help="RGB distance for opaque")
    parser.add_argument("--fade-top", default="", help="A,B fractions of the height")
    parser.add_argument("--alpha-clip", default="", help="A,B: alpha < A -> 0, > B -> 255")
    parser.add_argument("--palette", action="store_true", help="quantize to the biome's palette")
    parser.add_argument("--dither", action="store_true", help="4x4 ordered dither (with --palette)")
    parser.add_argument("--strength", type=float, default=12.0, help="dither amplitude")
    args = parser.parse_args()

    pygame.init()
    pygame.display.set_mode((1, 1))
    source = find_source(args.name)
    image = pygame.image.load(str(source)).convert_alpha()
    w0, h0 = image.get_size()
    width = round(w0 * args.height / h0)
    image = pygame.transform.smoothscale(image, (width, args.height))
    height = args.height
    folder = args.name.rsplit("/", 1)[0] + "/" if "/" in args.name else ""
    for extra in args.append:                            # 1b. more panels
        panel = pygame.image.load(str(find_source(folder + extra))).convert_alpha()
        pw = round(panel.get_width() * height / panel.get_height())
        panel = pygame.transform.smoothscale(panel, (pw, height))
        ov = max(1, round(pw * args.join))
        joined = pygame.Surface((width + pw - ov, height), pygame.SRCALPHA)
        joined.blit(image, (0, 0))
        joined.blit(panel, (width, 0), (ov, 0, pw - ov, height))
        for x in range(ov):
            t = (x + 0.5) / ov
            for y in range(height):
                a = image.get_at((width - ov + x, y))
                b = panel.get_at((x, y))
                joined.set_at((width - ov + x, y), mix(a, b, t))
        image, width = joined, joined.get_width()

    if args.alpha_clip:                                  # 2. remove a faint halo
        lo, hi = (float(v) for v in args.alpha_clip.split(","))
        ramp = [round(max(0.0, min(1.0, (a - lo) / max(1.0, hi - lo))) * 255)
                for a in range(256)]
        for y in range(height):
            for x in range(width):
                r, g, bl, alpha = image.get_at((x, y))
                if ramp[alpha] != alpha:
                    image.set_at((x, y), (r, g, bl, ramp[alpha]))

    if args.key_sky > 0:                                 # 2. key the sky out
        top = [image.get_at((x, 0)) for x in range(width)]
        sky = tuple(sum(c[i] for c in top) / width for i in range(3))
        for y in range(height):
            for x in range(width):
                r, g, bl, alpha = image.get_at((x, y))
                dist = ((r - sky[0]) ** 2 + (g - sky[1]) ** 2 + (bl - sky[2]) ** 2) ** 0.5
                image.set_at((x, y), (r, g, bl, round(alpha * min(1.0, dist / args.key_sky))))

    n = max(1, round(width * args.seam))                 # 3. horizontal seam
    out_w = width - n
    tiled = pygame.Surface((out_w, height), pygame.SRCALPHA)
    tiled.blit(image, (0, 0), (0, 0, out_w, height))
    top_alpha = sum(image.get_at((x, 0))[3] for x in range(width)) / width
    if args.seam_mode == "auto":                         # keyed, or generated with no sky
        silhouette = args.key_sky > 0 or top_alpha < 32
    else:
        silhouette = args.seam_mode == "morph"
    for x in range(n):
        t = x / n
        if silhouette:                                   # morph the skyline
            ha, hb = skyline(image, x + out_w), skyline(image, x)
            h = round(ha + (hb - ha) * t)
            for y in range(height):
                if y < h:
                    tiled.set_at((x, y), (0, 0, 0, 0))
                    continue
                a = image.get_at((x + out_w, min(height - 1, y - h + ha)))
                b = image.get_at((x, min(height - 1, y - h + hb)))
                rgb = [round(p + (q - p) * t) for p, q in zip(a[:3], b[:3])]
                tiled.set_at((x, y), (*rgb, 255))
            continue
        for y in range(height):
            tiled.set_at((x, y), mix(image.get_at((x + out_w, y)), image.get_at((x, y)), t))

    fade = [float(v) for v in args.fade_top.split(",")] if args.fade_top else None

    biome = args.biome or args.name.split("/")[0]
    if args.palette and biome not in BIOMES:
        fail(f"--palette needs a biome: --biome {{{','.join(sorted(BIOMES))}}}")
    palette = biome_palette(BIOMES[biome]) if args.palette else []   # 4. palette
    cache = {}
    result = pygame.Surface((out_w, height), pygame.SRCALPHA)
    for y in range(height):
        ramp = 1.0
        if fade:
            a, b = fade[0] * height, fade[1] * height
            ramp = 0.0 if y < a else 1.0 if y >= b else (y - a) / max(1.0, b - a)
        for x in range(out_w):
            r, g, bl, alpha = tiled.get_at((x, y))
            alpha = round(alpha * ramp)
            if alpha < 8:
                continue
            if not args.palette:
                result.set_at((x, y), (r, g, bl, alpha))
                continue
            if args.dither:
                d = (BAYER[y % 4][x % 4] / 16 - 0.5) * args.strength
                r, g, bl = (max(0, min(255, round(v + d))) for v in (r, g, bl))
            result.set_at((x, y), (*nearest((r, g, bl), palette, cache), alpha))

    out = OUT / f"{args.name}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(result, str(out))
    colors = f"{len(palette)} colors" if args.palette else "own colors"
    print(f"[prep_background] {source.name} -> {out.relative_to(ROOT)}  {out_w}x{height}, "
          f"{colors}, {out.stat().st_size / 1000:.0f} KB")


if __name__ == "__main__":
    main()
