"""
Turn a painted or generated image into one piece of a biome's ground art.

    python3 tools/prep_terrain.py paramo/fill  --kind fill  --size 480
    python3 tools/prep_terrain.py paramo/top   --kind top   --height 90 --alpha-clip 40,200
    python3 tools/prep_terrain.py paramo/plank --kind plank --height 30 --alpha-clip 40,200
    python3 tools/prep_terrain.py paramo/spikes --kind spikes --height 66 --alpha-clip 40,200
    python3 tools/prep_terrain.py items/coin   --kind sprite --height 24 --alpha-clip 40,200

Input: art_src/terrain/<biome>/<name>.png (or .jpg / .jpeg / .webp).
Output: assets/terrain/<biome>/<name>.png, and the piece's entry in that
folder's terrain.json (read by src/world/terrain.py; a biome without one
keeps the code-drawn ground).

Kinds:
- fill: the inside of the ground, tiled over every solid tile in both
  directions. --size x --size screen px when done (scaled a little larger
  first, by 1 / (1 - seam), since the seams cut that off); made seamless on
  both axes: the last n columns are cross-faded into the first ones and cut
  off, then the same for rows,
      out[x] = lerp(in[x + W - n], in[x], x / n)   for x < n
  (the formula of tools/prep_background.py, step 3), so the right edge
  continues the left one and the bottom continues the top.
- top: the ground's top edge (grass, moss, the soil lip), tiled along
  every exposed top. After --alpha-clip, cropped to its opaque rows and
  scaled to --height; seamless horizontally only. Its surface line (the
  first row where at least LINE_COVER of the columns are opaque) is saved
  as "top_line": that row is laid on the tile top, so the grass above it
  rises over the walkable line and the soil below it covers the fill.
- plank: a one-way platform's beam, the same way as top ("plank_line").
  Before the seam, --trim of each end is cut off (a generated beam has cut
  ends); the untrimmed left end is kept as "plank_cap" (CAP_FRACTION of
  the height, its inner side faded out), drawn at both ends of a run (the
  right one mirrored); "plank_cap_solid" is how much of it fully replaces
  the beam.

- spikes: a row of thorns, the same way as top but with no line: its
  bottom row is the base, laid on the spike tile's bottom ("spikes").
- side: a RIGHT side face of the ground (moss and roots on its edge, the
  rock fading out to its left), tiled down every exposed vertical face
  (mirrored for left faces). Halo removed, cropped, scaled to --width,
  seamless vertically; its edge column (the last one where LINE_COVER of
  the rows are opaque) is saved as "side_edge".
- fore: a foreground object for the painted parallax
  (art_src/backgrounds/<biome>/<name> -> assets/backgrounds/<biome>/<name>.png):
  cropped, scaled to --height, put in soft focus (scaled down by --blur and
  back up), darkened (* --shade) and made translucent (* --opacity), like
  something very near the lens. Listed in the biome's layers.json as a
  "props" layer (src/world/painted.py).
- sprite: an item or prop (items/<name>: art_src/items/<name> ->
  assets/items/<name>.png, no terrain.json): cropped to its opaque box,
  halo removed (--alpha-clip, at 4x the final size), scaled to --height
  screen px. --pair items/<other> [...] crops and scales more images of the
  same size with the same box (the union of all), so the states of one
  prop line up (the altar unlit and lit, a wall's damage stages).

Optional --match K (0..1): moves each channel's mean and spread K of the
way toward the ground of the biome's painted near layer
(assets/backgrounds/<biome>/near.png, its bottom third), so the piece sits
in the painting's palette, per channel (see match()):
    m' = lerp(m, m_ref, K),  s' = lerp(s, s_ref, K),  c' = m' + (c - m) * s' / s

Standard library and pygame only (pygame-ce is the game's dependency).

Tools / AI assistance: written with Claude Code (Claude Opus 5.5, Anthropic).
"""

import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import pygame  # noqa: E402

from prep_background import mix  # noqa: E402

SRC = ROOT / "art_src" / "terrain"
OUT = ROOT / "assets" / "terrain"
LINE_COVER = 0.6          # fraction of opaque columns that marks the surface line
CAP_FRACTION = 1.6        # plank end cap width, in plank heights
CAP_FADE = 0.4            # fraction of the cap faded out on its inner side


def fail(message):
    """Clear error, exit code 1."""
    sys.exit(f"[prep_terrain] ERROR: {message}")


def find_source(name, base=SRC):
    """<base>/<name>.<png|jpg|jpeg|webp> (base: art_src/terrain, or art_src
    for an item)."""
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        path = base / f"{name}{ext}"
        if path.is_file():
            return path
    fail(f"no {base.relative_to(ROOT)}/{name}.png (or .jpg/.jpeg/.webp)")


def alpha_clip(image, lo, hi):
    """alpha' = clamp((alpha - lo) / (hi - lo)) * 255: removes a faint halo."""
    ramp = [round(max(0.0, min(1.0, (a - lo) / max(1.0, hi - lo))) * 255) for a in range(256)]
    w, h = image.get_size()
    for y in range(h):
        for x in range(w):
            r, g, b, a = image.get_at((x, y))
            if ramp[a] != a:
                image.set_at((x, y), (r, g, b, ramp[a]))


def seam_x(image, fraction):
    """Make the image tile horizontally (cross-fade, then cut n columns)."""
    w, h = image.get_size()
    n = max(1, round(w * fraction))
    out = pygame.Surface((w - n, h), pygame.SRCALPHA)
    out.blit(image, (0, 0), (0, 0, w - n, h))
    for x in range(n):
        t = x / n
        for y in range(h):
            out.set_at((x, y), mix(image.get_at((x + w - n, y)), image.get_at((x, y)), t))
    return out


def seam_y(image, fraction):
    """The same as seam_x, for rows."""
    turned = pygame.transform.rotate(image, 90)
    return pygame.transform.rotate(seam_x(turned, fraction), -90)


def opaque_rows(image):
    """(first, last) rows that hold any pixel with alpha >= 128."""
    w, h = image.get_size()
    rows = [y for y in range(h) if any(image.get_at((x, y))[3] >= 128 for x in range(0, w, 2))]
    if not rows:
        fail("the image is fully transparent after --alpha-clip")
    return rows[0], rows[-1]


def side_edge(image):
    """The last column (from the left) where LINE_COVER of the rows are
    opaque: the face's edge in a right side strip; the fringe beyond it
    hangs outside the rock."""
    w, h = image.get_size()
    edge = 0
    for x in range(w):
        if sum(image.get_at((x, y))[3] >= 128 for y in range(0, h, 2)) >= LINE_COVER * h / 2:
            edge = x
    return edge


def surface_line(image):
    """The first row where LINE_COVER of the columns are opaque."""
    w, h = image.get_size()
    for y in range(h):
        if sum(image.get_at((x, y))[3] >= 128 for x in range(w)) >= LINE_COVER * w:
            return y
    return 0


def stats(pixels):
    """Per-channel mean and standard deviation of (r, g, b) samples."""
    n = max(1, len(pixels))
    mean = [sum(p[i] for p in pixels) / n for i in range(3)]
    std = [max(1.0, (sum((p[i] - mean[i]) ** 2 for p in pixels) / n) ** 0.5) for i in range(3)]
    return mean, std


def match(image, biome, k):
    """Move the image's colour statistics k of the way toward the ground of
    the biome's painted near layer:
        s' = lerp(s, s_ref, k), m' = lerp(m, m_ref, k)
        c' = m' + (c - m) * s' / s       per channel, opaque pixels only."""
    near = OUT.parent / "backgrounds" / biome / "near.png"
    if not near.is_file():
        fail(f"--match needs {near.relative_to(ROOT)}")
    ref = pygame.image.load(str(near))
    rw, rh = ref.get_size()
    ref_px = [ref.get_at((x, y)) for y in range(rh * 2 // 3, rh, 4) for x in range(0, rw, 4)]
    m_ref, s_ref = stats([p for p in ref_px if p[3] >= 200])
    w, h = image.get_size()
    px = [image.get_at((x, y)) for y in range(0, h, 2) for x in range(0, w, 2)]
    m, s = stats([p for p in px if p[3] >= 200])
    m2 = [a + (b - a) * k for a, b in zip(m, m_ref)]
    s2 = [a + (b - a) * k for a, b in zip(s, s_ref)]
    for y in range(h):
        for x in range(w):
            p = image.get_at((x, y))
            if p[3]:
                c = [max(0, min(255, round(m2[i] + (p[i] - m[i]) * s2[i] / s[i]))) for i in range(3)]
                image.set_at((x, y), (*c, p[3]))


def save(image, biome, name, entry):
    """Write the PNG and update the biome's terrain.json."""
    folder = OUT / biome
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.png"
    pygame.image.save(image, str(path))
    manifest = folder / "terrain.json"
    data = json.loads(manifest.read_text(encoding="utf-8")) if manifest.is_file() else {}
    data.update(entry)
    manifest.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"[prep_terrain] -> {path.relative_to(ROOT)}  {image.get_width()}x{image.get_height()}, "
          f"{path.stat().st_size / 1000:.0f} KB; terrain.json: {entry}")


def main():
    """Process one image into one ground piece."""
    parser = argparse.ArgumentParser(description="Make a ground texture or strip from an image.")
    parser.add_argument("name", help="<biome>/<piece> without extension (e.g. paramo/fill)")
    parser.add_argument("--kind", choices=("fill", "top", "plank", "spikes", "sprite", "side",
                                           "fore"),
                        required=True)
    parser.add_argument("--size", type=int, default=480, help="fill: side in screen px")
    parser.add_argument("--height", type=int, default=90, help="top/plank: height in screen px")
    parser.add_argument("--seam", type=float, default=0.12, help="cross-faded fraction")
    parser.add_argument("--alpha-clip", default="", help="A,B: alpha < A -> 0, > B -> 255")
    parser.add_argument("--trim", type=float, default=0.03, help="plank: cut from each end")
    parser.add_argument("--match", type=float, default=0.0, help="0..1 toward the near layer")
    parser.add_argument("--width", type=int, default=84, help="side: width in screen px")
    parser.add_argument("--shade", type=float, default=0.6, help="fore: darken (multiply)")
    parser.add_argument("--blur", type=float, default=3.0, help="fore: soft focus, in screen px")
    parser.add_argument("--opacity", type=float, default=0.85, help="fore: alpha multiplier")
    parser.add_argument("--pair", nargs="*", default=[], help="sprite: other items/<name> "
                        "cropped and scaled the same way (an altar unlit and lit, a wall's "
                        "damage stages)")
    args = parser.parse_args()
    if "/" not in args.name:
        fail("name must be <biome>/<piece>")
    biome, piece = args.name.split("/", 1)

    pygame.init()
    pygame.display.set_mode((1, 1))
    base = {"sprite": ROOT / "art_src", "fore": ROOT / "art_src" / "backgrounds"}
    source = find_source(args.name, base.get(args.kind, SRC))
    image = pygame.image.load(str(source)).convert_alpha()

    if args.kind == "sprite":                                # an item, not ground
        images = {piece: image}
        for other in args.pair:                              # same box, same scale
            images[other.split("/", 1)[-1]] = pygame.image.load(
                str(find_source(other, ROOT / "art_src"))).convert_alpha()
        box = None
        for im in images.values():
            if im.get_size() != image.get_size():
                fail("--pair images must have the same size")
            b = im.get_bounding_rect(min_alpha=128)
            box = b if box is None else box.union(b)
        work = min(1.0, args.height * 4 / box.height)        # clip at 4x the final size
        size = (round(box.width * work), round(box.height * work))
        final = (max(1, round(box.width * args.height / box.height)), args.height)
        for name, im in images.items():
            im = pygame.transform.smoothscale(im.subsurface(box).copy(), size)
            if args.alpha_clip:
                lo, hi = (float(v) for v in args.alpha_clip.split(","))
                alpha_clip(im, lo, hi)
            im = pygame.transform.smoothscale(im, final)
            out = ROOT / "assets" / "items" / f"{name}.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            pygame.image.save(im, str(out))
            print(f"[prep_terrain] -> {out.relative_to(ROOT)}  {final[0]}x{final[1]}")
        return

    if args.kind == "fill":
        pre = round(args.size / (1 - args.seam))             # the seams cut the extra off
        image = pygame.transform.smoothscale(image, (pre, pre))
        if args.match:
            match(image, biome, args.match)
        image = seam_y(seam_x(image, args.seam), args.seam)
        image = image.convert()                              # opaque
        save(image, biome, piece, {"fill": f"{piece}.png"})
        return

    if args.kind == "side":                                  # a vertical strip
        w0, h0 = image.get_size()
        image = pygame.transform.smoothscale(image, (w0 // 2, h0 // 2))
        if args.alpha_clip:
            lo, hi = (float(v) for v in args.alpha_clip.split(","))
            alpha_clip(image, lo, hi)
        box = image.get_bounding_rect(min_alpha=24)
        image = image.subsurface(box).copy()
        w1, h1 = image.get_size()
        image = pygame.transform.smoothscale(image, (args.width, round(h1 * args.width / w1)))
        edge = side_edge(image)
        image = seam_y(image, args.seam)
        save(image, biome, piece, {"side": f"{piece}.png", "side_edge": edge})
        return

    if args.kind == "fore":                                  # a foreground object
        box = image.get_bounding_rect(min_alpha=64)
        image = image.subsurface(box).copy()
        work = min(1.0, args.height * 2 / box.height)
        image = pygame.transform.smoothscale(
            image, (round(box.width * work), round(box.height * work)))
        if args.alpha_clip:
            lo, hi = (float(v) for v in args.alpha_clip.split(","))
            alpha_clip(image, lo, hi)
        final = (max(1, round(box.width * args.height / box.height)), args.height)
        if args.blur > 0:                                    # soft focus: down, then up
            small = (max(1, round(final[0] / args.blur)), max(1, round(final[1] / args.blur)))
            image = pygame.transform.smoothscale(image, small)
        image = pygame.transform.smoothscale(image, final)
        shade = round(255 * args.shade)
        image.fill((shade, shade, shade, round(255 * args.opacity)),
                   special_flags=pygame.BLEND_RGBA_MULT)
        out = ROOT / "assets" / "backgrounds" / biome / f"{piece}.png"
        pygame.image.save(image, str(out))
        print(f"[prep_terrain] -> {out.relative_to(ROOT)}  {final[0]}x{final[1]}")
        return

    # top / plank: a horizontal strip.
    w0, h0 = image.get_size()
    scale = 0.5                                              # work at half size first
    image = pygame.transform.smoothscale(image, (round(w0 * scale), round(h0 * scale)))
    if args.alpha_clip:
        lo, hi = (float(v) for v in args.alpha_clip.split(","))
        alpha_clip(image, lo, hi)
    first, last = opaque_rows(image)
    image = image.subsurface((0, first, image.get_width(), last - first + 1)).copy()
    w1, h1 = image.get_size()
    image = pygame.transform.smoothscale(image, (round(w1 * args.height / h1), args.height))
    if args.match:
        match(image, biome, args.match)
    line = surface_line(image) if args.kind != "spikes" else None
    entry = {}
    if args.kind == "plank":
        w, h = image.get_size()
        cap_w = round(h * CAP_FRACTION)
        cut = round(w * args.trim)
        cap = image.subsurface((0, 0, cut + cap_w, h)).copy()
        fade = max(1, round(cap.get_width() * CAP_FADE))
        for x in range(cap.get_width() - fade, cap.get_width()):
            t = (cap.get_width() - x) / fade                     # 1 -> 0 toward the inside
            for y in range(h):
                r, g, b, a = cap.get_at((x, y))
                cap.set_at((x, y), (r, g, b, round(a * t)))
        save(cap, biome, f"{piece}_cap", {"plank_cap": f"{piece}_cap.png",
                                          "plank_cap_solid": cap.get_width() - fade})
        image = image.subsurface((cut, 0, w - 2 * cut, h)).copy()
    image = seam_x(image, args.seam)
    entry[args.kind] = f"{piece}.png"
    if line is not None:
        entry[f"{args.kind}_line"] = line
    save(image, biome, piece, entry)


if __name__ == "__main__":
    main()
